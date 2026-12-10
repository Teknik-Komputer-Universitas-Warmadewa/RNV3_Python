"""
Gerakan acak + rail - versi Python tanpa library 'keyboard'
Dikonversi dari program lama. Daftar perintah (12 perintah) TIDAK diubah.
Berhenti: ketik  q  lalu Enter  (atau Ctrl+C) -> robot ke posisi aman lalu stepper OFF.
"""
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rnv3 import RNV3

PORT = "COM11"      # ganti sesuai port robot; None = mode simulasi
ULANG = True         # program lama mengulang sekuens terus-menerus

# DAFTAR PERINTAH YANG AKAN DIEKSEKUSI OLEH ROBOT, UBAH SESUAI KEBUTUHAN
DAFTAR_PERINTAH = [
    "g0 z0 F200",
    "g0 X100 F200",
    "g0 E355 F100",
    "g0 Z-50 f50",
    "g0 X0 Z150 F200",
    "g0 Z0 F200",
    "g0 Z130 F200",
    "g0 X-140 F200",
    "g0 X0 Z0 F200",
    "g0 Y300 F200",
    "g0 x200 y195 F200",
    "g0 x0 y195 z130 e0  f100",
]

robot = RNV3(PORT)
try:
    robot.home()
    while input("\nKetik y lalu Enter untuk mulai: ").strip().lower() != "y":
        pass
    robot.aktifkan_stop_keyboard()
    robot.jalankan(DAFTAR_PERINTAH, ulang=ULANG)
    robot.stop_aman()
except KeyboardInterrupt:
    print("\nCtrl+C ditekan")
    robot.stop_aman()
finally:
    robot.tutup()
