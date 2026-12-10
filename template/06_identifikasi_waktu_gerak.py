"""
06 - Identifikasi waktu gerak sumbu (Teknik Kendali dan Otomasi)
Pertanyaan: apakah robot benar bergerak dengan kecepatan F (mm/s)?
Model: t_gerak = a * (d / F) + t0
   a  = faktor skala (a = 1 berarti F tepat mm/s)
   t0 = waktu tetap per perintah (komunikasi serial + percepatan/perlambatan)
Tahapan:
  1. Gerakkan satu sumbu bolak-balik dengan beberapa jarak d dan kecepatan F
  2. Waktu kirim -> 'ok' dicatat otomatis oleh rnv3.py
  3. Regresi linear t terhadap d/F  -> a, t0, R^2
  4. Ulangi untuk profil M205 S0 (datar) dan S2 (cosinus), bandingkan
Catatan: di mode simulasi hasilnya ideal (a = 1, t0 = 0). Data sebenarnya dari robot.
"""
import os, sys, csv
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from rnv3 import RNV3

PORT = None
SUMBU = "Z"                    # sumbu uji: "X", "Z", atau "E" (rail)
POSISI_AWAL = 100.0            # Z awal (untuk X: 0, untuk E: 50)
JARAK = [20, 40, 80, 120]      # mm
KECEPATAN = [20, 40, 80]       # mm/s
PROFIL = [0, 2]                # M205 S0 dan S2
ULANGAN = 2

robot = RNV3(PORT)
data = []
try:
    robot.home()
    for prof in PROFIL:
        robot.profil_kecepatan(prof)
        for F in KECEPATAN:
            for d in JARAK:
                for _ in range(ULANGAN):
                    robot.kirim(f"G0 {SUMBU}{POSISI_AWAL} F{F}")
                    robot.kirim(f"G0 {SUMBU}{POSISI_AWAL - d} F{F}")
                    durasi = robot.log[-1][2]
                    data.append((prof, F, d, d / F, durasi))
    robot.kirim(f"G0 {SUMBU}{POSISI_AWAL} F40")
finally:
    robot.tutup()

with open("hasil_06_waktu_gerak.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["profil", "F_mm_s", "d_mm", "d_per_F_s", "t_ukur_s"])
    w.writerows(data)

arr = np.array(data)
fig, ax = plt.subplots(figsize=(7, 5))
for prof in PROFIL:
    sel = arr[arr[:, 0] == prof]
    x, y = sel[:, 3], sel[:, 4]
    a, t0 = np.polyfit(x, y, 1)
    yhat = a * x + t0
    r2 = 1 - np.sum((y - yhat) ** 2) / max(np.sum((y - y.mean()) ** 2), 1e-12)
    print(f"Profil M205 S{prof}:  t = {a:.3f} * (d/F) + {t0:.3f}   R^2 = {r2:.4f}")
    ax.plot(x, y, "o", label=f"data S{prof}")
    xx = np.linspace(0, x.max(), 50)
    ax.plot(xx, a * xx + t0, "--", label=f"fit S{prof}: a={a:.2f}, t0={t0:.2f}")
ax.set(xlabel="d / F (s)", ylabel="waktu terukur (s)", title=f"Identifikasi waktu gerak sumbu {SUMBU}")
ax.grid(alpha=0.3); ax.legend()
plt.tight_layout(); plt.savefig("hasil_06_waktu_gerak.png", dpi=120)
print("Data: hasil_06_waktu_gerak.csv, gambar: hasil_06_waktu_gerak.png")
if matplotlib.get_backend().lower() != "agg":
    plt.show()
