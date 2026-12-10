# Paket Python Robot ARM RNV3

Praktikum Teknik Kendali dan Otomasi dan Robotika, Teknik Komputer Universitas Warmadewa.
Mahasiswa tidak memprogram Arduino: semua kendali lewat Python dan perintah G-code serial.

## Instalasi

    pip install -r requirements.txt

## Isi folder

| File | Isi |
|---|---|
| rnv3.py | library koneksi serial, perintah gerak, vakum/gripper, stop aman, log waktu, mode simulasi |
| kinematika.py | parameter robot, IK, FK, Jacobian, workspace, konversi step |
| template/00_tes_koneksi.py | cek port, homing, M114, M119 |
| template/01_template_daftar_perintah.py | pengganti program lama (daftar G-code) |
| template/02_pick_place_vakum_tumpuk.py | tumpukan benda dihitung dengan loop |
| template/03_analisis_kinematika.py | Robotika: tabel IK/FK, step, Jacobian, workspace |
| template/04_verifikasi_ik_robot.py | Robotika: bandingkan perintah, M114, hasil ukur |
| template/05_perencanaan_lintasan.py | Robotika: lintasan lurus, profil kubik |
| template/06_identifikasi_waktu_gerak.py | Kendali: regresi waktu gerak, profil M205 |
| template/07_kendali_loop_diskret.py | Kendali: loop P/PI diskret, pole z = 1 - Kp |
| template/08_simulasi_pid_sumbu.py | Kendali: Routh, Ziegler-Nichols, respons step |
| template/09_otomasi_state_machine.py | Otomasi: pick and place vakum + rail, state machine |
| contoh_program_lama/ | 4 program lama, daftar perintah tetap, tanpa library keyboard |

## Cara pakai

- `PORT = None` untuk latihan tanpa robot (mode simulasi).
- `PORT = "COM5"` (Windows) atau `"/dev/ttyUSB0"` (Linux) untuk robot.
- Jalankan dari terminal: `python template/00_tes_koneksi.py`
- Berhenti saat robot bergerak: ketik `q` lalu Enter, atau Ctrl+C.
- Nilai bertanda ASUMSI di kinematika.py (gear, R_MIN, Z_MAX) dicocokkan dengan config.h robot lab.
