"""
02 - Pick and place vakum: memindahkan tumpukan benda dari titik A ke titik B
Versi ringkas dari program lama "Vacum tunggal 2 + rail" (570 baris -> loop).

Analisis: setiap benda yang diambil membuat tumpukan A turun 1 tebal benda,
dan tumpukan B naik 1 tebal benda. Ketinggian ke-i dihitung, bukan diketik manual:
    z_A(i) = Z_A_ATAS - (i-1) * TEBAL
    z_B(i) = Z_B_DASAR + (i-1) * TEBAL
"""
import os, sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rnv3 import RNV3

PORT = None
JUMLAH = 23          # jumlah benda di tumpukan
TEBAL = 1.0          # mm, tebal satu benda
X_A, X_B = 0, -50    # posisi X tumpukan A dan B (Y tetap 195)
Z_A_ATAS = -76       # Z permukaan benda teratas di A
Z_B_DASAR = -98      # Z permukaan dasar di B (benda pertama)
Z_AMAN = 0           # Z saat berpindah


def ambil(z):
    return ["M7", f"G0 Z{z:g}", "M1"]          # sesuai program lama: M7, turun, M1 (ambil)


def letak(z):
    return [f"G0 Z{z:g}", "M2", "G4 S0.4", "M6", f"G0 Z{Z_AMAN}"]


def susun_sekuens():
    cmd = []
    # A -> B
    for i in range(1, JUMLAH + 1):
        za = Z_A_ATAS - (i - 1) * TEBAL
        zb = Z_B_DASAR + (i - 1) * TEBAL
        cmd += [f"G0 X{X_A}"] + ambil(za) + [f"G0 Z{Z_AMAN}", f"G0 X{X_B}"] + letak(zb)
    # B -> A (kembali)
    for i in range(JUMLAH, 0, -1):
        za = Z_A_ATAS - (i - 1) * TEBAL
        zb = Z_B_DASAR + (i - 1) * TEBAL
        cmd += [f"G0 X{X_B}"] + ambil(zb) + [f"G0 Z{Z_AMAN}", f"G0 X{X_A}"] + letak(za)
    return cmd


if __name__ == "__main__":
    sekuens = susun_sekuens()
    print(f"Jumlah perintah dibangkitkan: {len(sekuens)}")
    robot = RNV3(PORT)
    try:
        robot.home()
        robot.gerak(z=Z_AMAN, f=90)
        robot.aktifkan_stop_keyboard()
        robot.jalankan(sekuens, ulang=False)
        robot.stop_aman()
    except KeyboardInterrupt:
        robot.stop_aman()
    finally:
        robot.simpan_log("log_template_02.csv")
        robot.tutup()
