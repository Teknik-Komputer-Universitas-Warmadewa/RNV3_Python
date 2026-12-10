"""
04 - Verifikasi model kinematika dengan robot (Robotika)
Tahapan:
  1. Kirim robot ke titik uji (G0)
  2. Baca posisi hitungan firmware (M114)
  3. Ukur posisi nyata ujung end effector dengan penggaris/kertas milimeter
  4. Hitung galat = posisi ukur - posisi perintah, dan sudut IK tiap titik
Hasil -> hasil_04_verifikasi.csv  (tabel untuk laporan)
"""
import os, sys, csv, math
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rnv3 import RNV3
import kinematika as km

PORT = None            # "COM5" untuk robot
UKUR_MANUAL = False    # True = program meminta hasil ukur penggaris di tiap titik
F = 40

TITIK_UJI = [(0, 195, 0), (0, 250, 0), (80, 200, -40), (-80, 200, -40), (0, 160, 60)]

robot = RNV3(PORT)
hasil = []
try:
    robot.home()
    for (x, y, z) in TITIK_UJI:
        robot.gerak(z=60, f=F)                      # naik dulu agar aman
        robot.gerak(x=x, y=y, f=F)
        robot.gerak(z=z, f=F)
        m114 = robot.baca_posisi() or {}
        s = km.ik(x, y, z)
        if UKUR_MANUAL:
            teks = input(f"Ukur posisi nyata untuk ({x},{y},{z}) -> ketik 'x y z': ")
            xu, yu, zu = map(float, teks.split())
        else:
            xu, yu, zu = x, y, z
        galat = math.dist((x, y, z), (xu, yu, zu))
        hasil.append([x, y, z, m114.get("X"), m114.get("Y"), m114.get("Z"),
                      xu, yu, zu, round(galat, 2),
                      round(s["theta"], 2), round(s["phi1"], 2), round(s["phi2"], 2)])
    robot.gerak(z=130, f=F)
finally:
    with open("hasil_04_verifikasi.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["X_cmd", "Y_cmd", "Z_cmd", "X_M114", "Y_M114", "Z_M114",
                    "X_ukur", "Y_ukur", "Z_ukur", "galat_mm", "theta", "phi1", "phi2"])
        w.writerows(hasil)
    print("Tabel disimpan: hasil_04_verifikasi.csv")
    robot.tutup()
