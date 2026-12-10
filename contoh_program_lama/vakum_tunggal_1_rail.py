"""
Vakum tunggal 1 + rail - versi Python tanpa library 'keyboard'
Dikonversi dari program lama. Daftar perintah (29 perintah) TIDAK diubah.
Berhenti: ketik  q  lalu Enter  (atau Ctrl+C) -> robot ke posisi aman lalu stepper OFF.
"""
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rnv3 import RNV3

PORT = "COM3"      # ganti sesuai port robot; None = mode simulasi
ULANG = True         # program lama mengulang sekuens terus-menerus

# DAFTAR PERINTAH YANG AKAN DIEKSEKUSI OLEH ROBOT, UBAH SESUAI KEBUTUHAN
DAFTAR_PERINTAH = [
    "G0 E355 F85",
    "G0 E100 F80",
    "M7",
    "G0 Z-80",
    "M1",
    "G0 Z0",
    "G0 X100 E70 F70",
    "G0 Z-80",
    "M2",
    "G4 S0.4",
    "M6",
    "G0 Z0",
    "G0 X0",
    "G0 Z130",

    "G0 X100 E70 F70",
    "G0 Z-80",
    "M7",
    "G0 Z-80",
    "M1",
    "G0 Z0",
    "G0 Z0",
    "G0 X0",
    "G0 Z130",
    "G0 E100 F50",
    "G0 Z-80",
    "M2",
    "G4 S0.4",
    "M6",
    "G0 Z0",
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
