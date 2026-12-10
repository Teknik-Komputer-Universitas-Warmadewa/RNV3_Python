"""
05 - Perencanaan lintasan (Robotika)
Lintasan garis lurus P0 -> P1 dengan profil waktu polinomial kubik:
    s(t) = 3 (t/T)^2 - 2 (t/T)^3          0 <= s <= 1
    p(t) = P0 + s(t) (P1 - P0)
    v(t) = (6 t/T^2 - 6 t^2/T^3) * L       v_maks = 1.5 L / T  (di t = T/2)
Lintasan dipecah menjadi N segmen; tiap segmen dikirim sebagai G0 dengan
F = panjang segmen / dt, sehingga robot mengikuti profil kecepatan tersebut.
Tahapan analisis:
  1. Tentukan P0, P1, T, N   2. Hitung titik dan kecepatan tiap segmen
  3. Hitung IK tiap titik (profil sudut sendi)   4. Plot   5. (opsional) kirim ke robot
"""
import os, sys, math
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
import kinematika as km
from rnv3 import RNV3

PORT = None
KIRIM_KE_ROBOT = False
P0 = np.array([-80.0, 200.0, 0.0])
P1 = np.array([80.0, 250.0, -60.0])
T = 6.0          # detik
N = 20           # jumlah segmen
F_MIN = 2.0      # mm/s, batas bawah F agar segmen awal/akhir tetap bergerak

L = float(np.linalg.norm(P1 - P0))
t = np.linspace(0, T, N + 1)
s = 3 * (t / T) ** 2 - 2 * (t / T) ** 3
P = P0 + np.outer(s, P1 - P0)
dt = T / N
seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
F = np.maximum(seg / dt, F_MIN)

print(f"Panjang lintasan L = {L:.2f} mm, T = {T} s")
print(f"v_maks teori = 1.5 L/T = {1.5 * L / T:.2f} mm/s, v_maks segmen = {F.max():.2f} mm/s")

sudut = [km.ik(*p) for p in P]
gcode = [f"G0 X{p[0]:.1f} Y{p[1]:.1f} Z{p[2]:.1f} F{f:.1f}" for p, f in zip(P[1:], F)]
print("\nG-code segmen:")
for g in gcode:
    print("  " + g)

fig, ax = plt.subplots(1, 3, figsize=(15, 4))
ax[0].plot(t, s, "o-"); ax[0].set(title="Profil s(t) kubik", xlabel="t (s)", ylabel="s")
tm = (t[:-1] + t[1:]) / 2
tt = np.linspace(0, T, 200)
ax[1].plot(tt, (6 * tt / T**2 - 6 * tt**2 / T**3) * L, label="v(t) teori")
ax[1].step(tm, F, where="mid", label="F segmen")
ax[1].set(title="Kecepatan", xlabel="t (s)", ylabel="mm/s"); ax[1].legend()
for k in ("theta", "phi1", "phi2"):
    ax[2].plot(t, [q[k] for q in sudut], label=k)
ax[2].set(title="Sudut sendi hasil IK", xlabel="t (s)", ylabel="derajat"); ax[2].legend()
for a in ax:
    a.grid(alpha=0.3)
plt.tight_layout(); plt.savefig("hasil_05_lintasan.png", dpi=120)
print("\nGambar disimpan: hasil_05_lintasan.png")

if KIRIM_KE_ROBOT:
    robot = RNV3(PORT)
    try:
        robot.home()
        robot.gerak(*P0, f=30)
        robot.aktifkan_stop_keyboard()
        robot.jalankan(gcode)
        print(f"Waktu total terukur: {sum(d for _, c, d, _ in robot.log[-N:]):.2f} s (rencana {T} s)")
    finally:
        robot.simpan_log("log_05_lintasan.csv")
        robot.tutup()
elif matplotlib.get_backend().lower() != "agg":
    plt.show()
