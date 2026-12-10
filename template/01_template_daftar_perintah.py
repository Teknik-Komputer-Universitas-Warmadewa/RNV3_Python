"""
01 - Template dasar: menjalankan daftar perintah G-code
Pengganti program lama (serial + keyboard). Cukup ubah PORT dan DAFTAR_PERINTAH.
Berhenti: ketik  q  lalu Enter  (atau Ctrl+C).
"""
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rnv3 import RNV3

PORT = None          # "COM5" untuk robot; None = simulasi
ULANG = True         # True = sekuens diulang terus sampai stop

# DAFTAR PERINTAH YANG AKAN DIEKSEKUSI OLEH ROBOT, UBAH SESUAI KEBUTUHAN
DAFTAR_PERINTAH = [
    "G0 Z0 F90",
    "G0 X100 F90",
    "G0 X0",
    "G0 Z130",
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
    robot.simpan_log("log_template_01.csv")
    robot.tutup()
