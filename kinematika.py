"""
kinematika.py - Model kinematika Robot ARM RNV3 (Ruskomponen)
=============================================================
Dipakai oleh Robotika (FK/IK, workspace, konversi step) dan
Teknik Kendali dan Otomasi (batas gerak, waktu gerak).

Sistem koordinat (sesuai Buku Panduan RNV3):
  X  : ke samping (kiri -X, kanan +X)
  Y  : ke depan robot (radial)
  Z  : ke atas, Z0 = tinggi sumbu sendi bahu (lower shank)
  E  : posisi rail 0 ... 355 mm (prismatic, sejajar sumbu X robot)

Geometri (config.h + gambar dimensi):
  L1 = LOW_SHANK_LENGTH   = 140 mm  (lengan bawah)
  L2 = HIGH_SHANK_LENGTH  = 140 mm  (lengan atas)
  EE = END_EFFECTOR_OFFSET = 55 mm  (pergelangan -> titik tengah end effector, mendatar)
  DZ = 10 mm                         (titik end effector 10 mm di bawah sumbu pergelangan)

Karena mekanisme paralelogram, end effector selalu mendatar.
Sudut yang dipakai adalah sudut ABSOLUT terhadap bidang horizontal:
  phi1 = sudut lengan bawah  (90 deg = tegak)
  phi2 = sudut lengan atas   (0 deg  = mendatar)
Posisi awal (INITIAL_XYZ): phi1 = 90, phi2 = 0  ->  X0 Y195 Z130.
"""

import math

# ---------------- PARAMETER ROBOT ----------------
L1 = 140.0          # mm
L2 = 140.0          # mm
EE = 55.0           # mm
DZ = 10.0           # mm
RAIL_MAX = 355.0    # mm

# Batas operasi (config.h: Z_MAX, Z_MIN, R_MAX, R_MIN). Gerak di luar batas dihentikan firmware.
# Nilai di bawah adalah ASUMSI AMAN untuk latihan; cocokkan dengan config.h robot lab.
R_MIN = 80.0        # mm, mencegah end effector menabrak badan robot
R_MAX = L1 + L2 + EE  # 335 mm, batas geometri
Z_MIN = -131.7      # mm, permukaan dasar rail (Buku Panduan)
Z_MAX = 200.0       # mm

# Konversi step (cek nilai di config.h robot lab; nilai lengan = asumsi umum firmware)
STEPS_PER_REV = 200         # motor 1.8 deg/step
MICROSTEPS = 16             # A4988 1/16
MAIN_GEAR_TEETH = 90        # ASUMSI, cocokkan dengan config.h
MOTOR_GEAR_TEETH = 20       # ASUMSI, cocokkan dengan config.h
STEPS_PER_MM_RAIL = 80.0    # dari config.h (Buku Panduan)
# -------------------------------------------------


def steps_per_derajat():
    """Jumlah microstep per 1 derajat putaran sendi."""
    rasio = MAIN_GEAR_TEETH / MOTOR_GEAR_TEETH
    return STEPS_PER_REV * MICROSTEPS * rasio / 360.0


def steps_per_mm_rail(teeth_pulley=20, pitch_belt=2.0):
    """Rumus Buku Panduan: STEPS_PER_REV * MICROSTEPS / MOTOR_GEAR_TEETH / 2
    (setara: step per putaran / keliling pulley = 3200 / (20 x 2 mm))."""
    return STEPS_PER_REV * MICROSTEPS / (teeth_pulley * pitch_belt)


class DiLuarJangkauan(ValueError):
    pass


def ik(x, y, z):
    """Inverse kinematics.  Input: posisi end effector (mm).
    Output dict sudut dalam derajat:
      theta : rotasi base (0 = menghadap +Y)
      phi1  : sudut absolut lengan bawah
      phi2  : sudut absolut lengan atas
      elbow : sudut dalam siku antara kedua lengan
    """
    r = math.hypot(x, y)                 # jarak radial dari sumbu base
    theta = math.atan2(x, y)             # rotasi base
    rw = r - EE                          # radial pergelangan
    zw = z + DZ                          # tinggi pergelangan
    d = math.hypot(rw, zw)               # jarak bahu -> pergelangan
    if d > L1 + L2 or d < abs(L1 - L2) + 1e-9 or d == 0:
        raise DiLuarJangkauan(f"Titik ({x}, {y}, {z}) di luar jangkauan: d = {d:.1f} mm")
    alpha = math.atan2(zw, rw)                                   # sudut garis bahu-pergelangan
    beta = math.acos((L1**2 + d**2 - L2**2) / (2 * L1 * d))      # hukum cosinus
    gamma = math.acos((L1**2 + L2**2 - d**2) / (2 * L1 * L2))    # sudut dalam siku
    phi1 = alpha + beta
    phi2 = phi1 - (math.pi - gamma)
    return {
        "theta": math.degrees(theta),
        "phi1": math.degrees(phi1),
        "phi2": math.degrees(phi2),
        "elbow": math.degrees(gamma),
        "r": r, "rw": rw, "zw": zw, "d": d,
        "alpha": math.degrees(alpha), "beta": math.degrees(beta),
    }


def fk(theta, phi1, phi2):
    """Forward kinematics.  Input sudut derajat, output (x, y, z) mm."""
    t, p1, p2 = map(math.radians, (theta, phi1, phi2))
    rw = L1 * math.cos(p1) + L2 * math.cos(p2)
    zw = L1 * math.sin(p1) + L2 * math.sin(p2)
    r = rw + EE
    return (r * math.sin(t), r * math.cos(t), zw - DZ)


def jacobian(phi1, phi2):
    """Jacobian bidang lengan (rw, zw) terhadap (phi1, phi2) dalam mm/rad."""
    p1, p2 = math.radians(phi1), math.radians(phi2)
    J = [[-L1 * math.sin(p1), -L2 * math.sin(p2)],
         [ L1 * math.cos(p1),  L2 * math.cos(p2)]]
    det = L1 * L2 * math.sin(p2 - p1)   # = 0 saat lengan lurus (phi1 = phi2): singular
    return J, det


def cek_jangkauan(x, y, z, e=None):
    """True jika titik bisa dicapai: geometri lengan + batas operasi + batas rail."""
    if e is not None and not (0 <= e <= RAIL_MAX):
        return False
    r = math.hypot(x, y)
    if not (R_MIN <= r <= R_MAX and Z_MIN <= z <= Z_MAX):
        return False
    try:
        ik(x, y, z)
        return True
    except DiLuarJangkauan:
        return False


def posisi_dunia(x, y, z, e=0.0, arah_rail=+1):
    """Posisi end effector di koordinat meja (rail menggeser base sejajar sumbu X).
    arah_rail: +1 jika E bertambah ke arah +X robot, -1 jika sebaliknya (cek di lab)."""
    return (x + arah_rail * e, y, z)


def gambar_lengan(theta, phi1, phi2, ax=None, judul=None):
    """Plot tampak samping (bidang r-z) konfigurasi lengan."""
    import matplotlib.pyplot as plt
    p1, p2 = math.radians(phi1), math.radians(phi2)
    bahu = (0, 0)
    siku = (L1 * math.cos(p1), L1 * math.sin(p1))
    pergelangan = (siku[0] + L2 * math.cos(p2), siku[1] + L2 * math.sin(p2))
    ujung_atas = (pergelangan[0] + EE, pergelangan[1])
    ujung = (ujung_atas[0], ujung_atas[1] - DZ)
    if ax is None:
        _, ax = plt.subplots(figsize=(6, 5))
    xs = [bahu[0], siku[0], pergelangan[0], ujung_atas[0], ujung[0]]
    zs = [bahu[1], siku[1], pergelangan[1], ujung_atas[1], ujung[1]]
    ax.plot(xs[:3], zs[:3], "o-", lw=4, label="lengan bawah & atas")
    ax.plot(xs[2:], zs[2:], "s-", lw=2, label="end effector")
    ax.plot(ujung[0], ujung[1], "r*", ms=14, label=f"TCP r={ujung[0]:.1f}, z={ujung[1]:.1f}")
    ax.axhline(0, color="gray", lw=0.6)
    ax.axvline(0, color="gray", lw=0.6)
    ax.set_aspect("equal")
    ax.set_xlabel("r = jarak radial (mm)")
    ax.set_ylabel("Z (mm)")
    ax.set_title(judul or f"theta={theta:.1f}, phi1={phi1:.1f}, phi2={phi2:.1f} (deg)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower left")
    return ax


def peta_workspace(z_min=-140, z_max=200, r_max=340, langkah=4):
    """Kembalikan titik (r, z) yang dapat dijangkau pada bidang lengan."""
    titik = []
    for r in range(0, r_max + 1, langkah):
        for z in range(z_min, z_max + 1, langkah):
            if cek_jangkauan(0, r, z):
                titik.append((r, z))
    return titik


if __name__ == "__main__":
    # Uji cepat: posisi awal dan konsistensi FK(IK(p)) = p
    print("IK posisi awal (0,195,130):", {k: round(v, 3) for k, v in ik(0, 195, 130).items()})
    for p in [(0, 195, 130), (100, 150, -30), (-50, 195, -98), (0, 300, 0)]:
        s = ik(*p)
        q = fk(s["theta"], s["phi1"], s["phi2"])
        print(p, "->", tuple(round(v, 6) for v in q))
    print("steps/derajat sendi:", steps_per_derajat())
    print("steps/mm rail     :", steps_per_mm_rail())
