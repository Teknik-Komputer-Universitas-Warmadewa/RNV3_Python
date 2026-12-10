"""
Angkat benda tanpa rail - versi Python tanpa library 'keyboard'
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
    "G0 Z0",
    "G0 Z-30",
    "M1",
    "G0 Z0 F10",
    "G0 Y275 F10",
    "G0 z-10 F10",
    "M2",
    "M6",
    "G0 z0",
    "M7",
    "G0 Y195 Z130",
    "G4 S10",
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
