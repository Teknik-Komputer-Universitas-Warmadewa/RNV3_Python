"""
03 - Analisis kinematika RNV3 (Robotika) - tidak butuh robot
Tahapan:
  1. Tentukan titik-titik tugas (dari program gerak kelompok)
  2. Hitung IK tiap titik: theta, phi1, phi2, sudut siku
  3. Verifikasi FK(IK(p)) = p   (galat harus ~0)
  4. Hitung perubahan sudut dan jumlah step antar titik
  5. Cek determinan Jacobian (dekat singularitas?)
  6. Gambar konfigurasi lengan dan peta workspace
Hasil tabel disimpan ke CSV untuk laporan.
"""
import os, sys, csv
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import matplotlib
import matplotlib.pyplot as plt
import kinematika as km

# 1. Titik tugas (X, Y, Z) dalam mm -- GANTI dengan titik kelompok Anda
TITIK = [
    ("Home",       0, 195, 130),
    ("Atas A",     0, 195,   0),
    ("Ambil A",    0, 195, -76),
    ("Atas B",   -50, 195,   0),
    ("Letak B",  -50, 195, -98),
    ("Jauh",       0, 300,   0),
]

spd = km.steps_per_derajat()
print(f"Konversi: {spd:.2f} step/derajat (cek config.h)\n")
print(f"{'Titik':<9}{'X':>6}{'Y':>6}{'Z':>6} | {'theta':>7}{'phi1':>8}{'phi2':>8}{'siku':>8} | {'galat FK':>9} | {'det J':>9}")
baris_csv, sebelum = [], None
for nama, x, y, z in TITIK:
    s = km.ik(x, y, z)                                     # 2. IK
    xb, yb, zb = km.fk(s["theta"], s["phi1"], s["phi2"])   # 3. verifikasi FK
    galat = ((xb - x)**2 + (yb - y)**2 + (zb - z)**2) ** 0.5
    _, det = km.jacobian(s["phi1"], s["phi2"])             # 5. Jacobian
    print(f"{nama:<9}{x:>6}{y:>6}{z:>6} | {s['theta']:7.2f}{s['phi1']:8.2f}{s['phi2']:8.2f}"
          f"{s['elbow']:8.2f} | {galat:9.2e} | {det:9.0f}")
    langkah = {}
    if sebelum:                                            # 4. selisih sudut -> step
        for k in ("theta", "phi1", "phi2"):
            langkah[k] = round((s[k] - sebelum[k]) * spd)
    baris_csv.append([nama, x, y, z, round(s["theta"], 3), round(s["phi1"], 3),
                      round(s["phi2"], 3), round(s["elbow"], 3), f"{galat:.2e}", round(det),
                      langkah.get("theta", ""), langkah.get("phi1", ""), langkah.get("phi2", "")])
    sebelum = s

with open("hasil_03_kinematika.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["titik", "X", "Y", "Z", "theta", "phi1", "phi2", "siku", "galat_FK",
                "det_J", "step_base", "step_lower", "step_upper"])
    w.writerows(baris_csv)
print("\nTabel disimpan: hasil_03_kinematika.csv")

# 6. Gambar
fig, ax = plt.subplots(1, 2, figsize=(12, 5))
ws = km.peta_workspace()
ax[0].scatter([p[0] for p in ws], [p[1] for p in ws], s=2, alpha=0.3, label="dapat dijangkau")
for nama, x, y, z in TITIK:
    r = (x**2 + y**2) ** 0.5
    ax[0].plot(r, z, "r^")
    ax[0].annotate(nama, (r, z), fontsize=8)
ax[0].set(title="Workspace bidang lengan (r-Z)", xlabel="r (mm)", ylabel="Z (mm)", aspect="equal")
ax[0].grid(alpha=0.3)
s = km.ik(0, 195, -76)
km.gambar_lengan(s["theta"], s["phi1"], s["phi2"], ax=ax[1], judul="Konfigurasi saat Ambil A")
plt.tight_layout()
plt.savefig("hasil_03_kinematika.png", dpi=120)
print("Gambar disimpan: hasil_03_kinematika.png")
if matplotlib.get_backend().lower() != "agg":
    plt.show()
