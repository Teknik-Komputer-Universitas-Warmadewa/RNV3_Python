"""
09 - Otomasi pick and place dengan state machine (Teknik Kendali dan Otomasi)
Benda diambil di titik A (rail E=E_A), dipindah dengan rail ke titik B (E=E_B),
dilepas, lalu diulang sampai JUMLAH benda. Urutan vakum sesuai Buku Panduan:
    hisap : M6 (pump ON)  + M207 (valve OFF)
    lepas : M7 (pump OFF) + M206 (valve ON) + G4 S0.5 + M207 (valve OFF)
Diagram state:
    SIAP -> TUNGGU_BENDA -> AMBIL -> PINDAH -> LETAK -> HITUNG -> (TUNGGU_BENDA | SELESAI)
Interlock: robot tidak bergerak ke A sebelum benda terdeteksi;
           stop (q + Enter) selalu menuju posisi aman.
"""
import os, sys, time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from rnv3 import RNV3

PORT = None
JUMLAH = 3
E_A, E_B = 50.0, 300.0            # posisi rail titik A dan B (mm, 0..355)
Y_KERJA = 195.0
Z_AMAN, Z_AMBIL, Z_LETAK = 0.0, -80.0, -80.0
F = 60
PAKAI_SENSOR = False              # True = tunggu SENSOR 1 lewat M119
TEKS_SENSOR_AKTIF = "S OFF"       # Buku Panduan: sensor aktif-LOW, saat ON terbaca "S OFF" (cek di lab)

robot = RNV3(PORT)


def benda_terdeteksi():
    if robot.simulasi:
        return True
    if PAKAI_SENSOR:
        return any(TEKS_SENSOR_AKTIF in b for b in robot.baca_endstop())
    return input("Letakkan benda di A lalu tekan Enter (ketik q untuk berhenti): ").strip().lower() != "q"


state, hitung, jejak = "SIAP", 0, []
try:
    robot.home()
    if PAKAI_SENSOR:                    # mode Enter memakai input(), jadi stop q hanya di mode sensor
        robot.aktifkan_stop_keyboard()
    while state != "SELESAI":
        jejak.append(state)
        if robot.stop_event.is_set():
            break
        if state == "SIAP":
            robot.gerak(x=0, y=Y_KERJA, z=Z_AMAN, e=E_A, f=F)
            state = "TUNGGU_BENDA"
        elif state == "TUNGGU_BENDA":
            if benda_terdeteksi():
                state = "AMBIL"
            elif not PAKAI_SENSOR:
                break                       # operator mengetik q
            else:
                time.sleep(0.2)
        elif state == "AMBIL":
            robot.gerak(e=E_A, f=F)
            robot.gerak(z=Z_AMBIL, f=F)
            robot.vakum_hisap()
            robot.jeda(0.5)                 # beri waktu vakum terbentuk
            robot.gerak(z=Z_AMAN, f=F)
            state = "PINDAH"
        elif state == "PINDAH":
            robot.gerak(e=E_B, f=F)
            state = "LETAK"
        elif state == "LETAK":
            robot.gerak(z=Z_LETAK, f=F)
            robot.vakum_lepas()
            robot.gerak(z=Z_AMAN, f=F)
            state = "HITUNG"
        elif state == "HITUNG":
            hitung += 1
            print(f"--- Benda ke-{hitung} dari {JUMLAH} selesai ---")
            state = "SELESAI" if hitung >= JUMLAH else "TUNGGU_BENDA"
            if state == "TUNGGU_BENDA":
                robot.gerak(e=E_A, f=F)
    robot.stop_aman()
except KeyboardInterrupt:
    robot.stop_aman()
finally:
    total = sum(d for _, _, d, _ in robot.log)
    print(f"Jejak state: {' -> '.join(jejak[:12])} ...")
    print(f"Benda dipindah: {hitung}, waktu total (log): {total:.1f} s")
    robot.simpan_log("log_09_otomasi.csv")
    robot.tutup()
