"""
00 - Tes koneksi Robot ARM RNV3
Langkah pertama setiap praktikum: cek port, homing, baca posisi dan endstop.
"""
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rnv3 import RNV3, daftar_port

PORT = None          # isi mis. "COM5" untuk robot sungguhan; None = mode simulasi

print("Port yang tersedia:")
daftar_port()

robot = RNV3(PORT)
try:
    robot.home()
    print("Posisi (M114):", robot.baca_posisi())
    print("Endstop (M119):", robot.baca_endstop())
    robot.gerak(z=100, f=30)          # gerak kecil untuk memastikan motor merespons
    robot.gerak(z=130, f=30)
finally:
    robot.tutup()
