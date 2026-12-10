"""
rnv3.py - Library Python untuk mengendalikan Robot ARM RNV3 lewat serial
=========================================================================
Mahasiswa TIDAK perlu memprogram Arduino. Firmware bawaan robot menerima
perintah G-code; library ini mengirim perintah, menunggu balasan "ok",
mencatat waktu tiap perintah, dan menyediakan stop aman.

Fitur:
  - mode ROBOT (port COM)  dan mode SIMULASI (tanpa robot, untuk latihan di rumah)
  - cek jangkauan sebelum perintah gerak dikirim
  - stop aman: ketik  q  lalu Enter  (atau Ctrl+C)  -> tanpa library 'keyboard'
  - log waktu tiap perintah -> CSV untuk analisis kendali

Install:  pip install pyserial numpy matplotlib scipy
"""

import csv
import math
import re
import sys
import threading
import time

import kinematika as km

try:
    import serial
    import serial.tools.list_ports
except ImportError:            # mode simulasi tetap bisa dipakai
    serial = None

BAUD = 115200
POSISI_AMAN = "G0 X0 Y140 Z31"       # posisi parkir sebelum motor dimatikan
F_DEFAULT_SIM = 30.0                  # mm/s, hanya untuk estimasi waktu di mode simulasi


def daftar_port():
    """Tampilkan port COM yang tersedia."""
    if serial is None:
        print("pyserial belum terpasang: pip install pyserial")
        return []
    ports = list(serial.tools.list_ports.comports())
    for p in ports:
        print(f"  {p.device:<10} {p.description}")
    if not ports:
        print("  (tidak ada port terdeteksi)")
    return ports


class RNV3:
    def __init__(self, port=None, simulasi=False, baud=BAUD, cetak=True,
                 batas_tunggu=120, cek_ik=True):
        """
        port         : 'COM5' (Windows) / '/dev/ttyUSB0' (Linux) / '/dev/cu.usbserial-xxx' (Mac)
        simulasi     : True = tanpa robot, posisi dihitung oleh Python
        batas_tunggu : detik maksimal menunggu 'ok' untuk satu perintah
        cek_ik       : True = tolak titik di luar jangkauan sebelum dikirim
        """
        self.simulasi = simulasi or port is None
        self.cetak = cetak
        self.batas_tunggu = batas_tunggu
        self.cek_ik = cek_ik
        self.log = []                     # (waktu_mulai, perintah, durasi_detik, balasan)
        self.stop_event = threading.Event()
        # status modal (dipakai juga oleh simulasi)
        self.pos = {"X": 0.0, "Y": 195.0, "Z": 130.0, "E": 0.0}
        self.F = F_DEFAULT_SIM
        self.relatif = False
        self.ser = None
        if not self.simulasi:
            if serial is None:
                raise RuntimeError("pyserial belum terpasang: pip install pyserial")
            self.ser = serial.Serial(port, baud, timeout=1)
            self._info(f"Terhubung ke {port} @ {baud} bps, menunggu robot siap...")
            time.sleep(2)                 # Mega reset saat port dibuka
            self.ser.reset_input_buffer()
        else:
            self._info("MODE SIMULASI: perintah tidak dikirim ke robot.")

    # ------------------------------------------------------------------
    def _info(self, teks):
        if self.cetak:
            print(teks)

    def _baca_baris(self):
        a = self.ser.readline()
        return a.decode("utf-8", errors="replace").strip() if a else ""

    # ------------------------------------------------------------------
    def kirim(self, perintah, tunggu=True):
        """Kirim satu perintah G-code. Kembalikan daftar baris balasan."""
        perintah = perintah.strip()
        if not perintah or perintah.startswith(";"):
            return []
        if self.cek_ik:
            self._cek_perintah_gerak(perintah)
        t0 = time.time()
        if self.simulasi:
            balasan = self._simulasikan(perintah)
            durasi = balasan.pop()        # durasi estimasi
        else:
            self.ser.write((perintah + "\r").encode("utf-8"))
            balasan = []
            if tunggu:
                while time.time() - t0 < self.batas_tunggu:
                    baris = self._baca_baris()
                    if not baris:
                        continue
                    balasan.append(baris)
                    if "ok" in baris.lower():
                        break
                else:
                    self._info(f"[PERINGATAN] '{perintah}': tidak ada 'ok' dalam {self.batas_tunggu} s")
            durasi = time.time() - t0
            self._update_posisi(perintah)
        self.log.append((t0, perintah, durasi, " | ".join(balasan)))
        self._info(f">> {perintah:<28} ({durasi:5.2f} s)  {' | '.join(balasan)}")
        return balasan

    def jalankan(self, daftar, ulang=False):
        """Jalankan daftar perintah. ulang=True -> berulang sampai stop."""
        while True:
            for cmd in daftar:
                if self.stop_event.is_set():
                    return False
                self.kirim(cmd)
            if not ulang:
                return True

    # ------------------- perintah tingkat tinggi -----------------------
    def home(self):
        self._info("Homing (G28)...")
        r = self.kirim("G28")
        self.pos.update({"X": 0.0, "Y": 195.0, "Z": 130.0, "E": 0.0})
        return r

    def gerak(self, x=None, y=None, z=None, e=None, f=None):
        """Gerak linear G0. Sumbu yang tidak diisi tidak berubah."""
        bagian = ["G0"]
        for nama, nilai in (("X", x), ("Y", y), ("Z", z), ("E", e), ("F", f)):
            if nilai is not None:
                bagian.append(f"{nama}{nilai:g}")
        return self.kirim(" ".join(bagian))

    def jeda(self, detik):
        return self.kirim(f"G4 S{detik:g}")

    def mode_absolut(self):
        return self.kirim("G90")

    def mode_relatif(self):
        return self.kirim("G91")

    def profil_kecepatan(self, s):
        """M205 S0 = datar, S2 = cosinus."""
        return self.kirim(f"M205 S{s}")

    def gripper_buka(self):
        return self.kirim("M3")

    def gripper_tutup(self):
        return self.kirim("M5")

    def vakum_hisap(self):
        """Sesuai Buku Panduan: pump ON (M6), valve OFF (M207)."""
        self.kirim("M6")
        return self.kirim("M207")

    def vakum_lepas(self, tunggu=0.5):
        """Pump OFF (M7), valve ON (M206), tunggu, valve OFF (M207) agar valve tidak panas."""
        self.kirim("M7")
        self.kirim("M206")
        self.jeda(tunggu)
        return self.kirim("M207")

    def lg(self, nomor, nyala):
        kode = {1: ("M1", "M2"), 2: ("M206", "M207"), 3: ("M6", "M7")}[nomor]
        return self.kirim(kode[0] if nyala else kode[1])

    def baca_posisi(self):
        """M114 -> dict {'X':..,'Y':..,'Z':..,'E':..} (posisi hitungan firmware)."""
        if self.simulasi:
            self.log.append((time.time(), "M114", 0.0, "sim"))
            return dict(self.pos)
        balasan = self.kirim("M114")
        teks = " ".join(balasan)
        hasil = {k: float(v) for k, v in re.findall(r"([XYZE])\s*:?\s*(-?\d+(?:\.\d+)?)", teks)}
        return hasil or None

    def baca_endstop(self):
        """M119 -> daftar baris status endstop/sensor (format mengikuti firmware)."""
        return self.kirim("M119")

    def motor_on(self):
        return self.kirim("M17")

    def motor_off(self):
        return self.kirim("M18")

    # ------------------------- keselamatan -----------------------------
    def aktifkan_stop_keyboard(self):
        """Thread pemantau: ketik  q  lalu Enter untuk berhenti (CMD, PowerShell, Git Bash)."""
        def pantau():
            while not self.stop_event.is_set():
                baris = sys.stdin.readline()
                if not baris:
                    break
                if baris.strip().lower() == "q":
                    print("\n>> STOP diterima: menyelesaikan gerakan yang sedang berjalan...\n")
                    self.stop_event.set()
        threading.Thread(target=pantau, daemon=True).start()
        self._info("Ketik  q  lalu Enter untuk berhenti.")

    def stop_aman(self, matikan_motor=True):
        self._info("\nRobot menuju posisi aman...")
        self.stop_event.clear()           # perintah penutup tetap dikirim
        self.kirim("G90")
        self.kirim(POSISI_AMAN)
        if matikan_motor:
            self._info("Stepper dimatikan dalam 5 detik...")
            time.sleep(0 if self.simulasi else 5)
            self.kirim("M18")

    def tutup(self):
        if self.ser:
            self.ser.close()
        self._info("Koneksi ditutup.")

    def simpan_log(self, nama_file):
        with open(nama_file, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["waktu_mulai", "perintah", "durasi_s", "balasan"])
            w.writerows(self.log)
        self._info(f"Log disimpan: {nama_file}")

    # --------------------- pemeriksaan & simulasi ----------------------
    @staticmethod
    def _ambil(perintah):
        return {k.upper(): float(v) for k, v in
                re.findall(r"([XYZEFS])\s*(-?\d+(?:\.\d+)?)", perintah.upper())}

    def _target(self, perintah):
        nilai = self._ambil(perintah)
        target = dict(self.pos)
        for k in "XYZE":
            if k in nilai:
                target[k] = target[k] + nilai[k] if self.relatif else nilai[k]
        return target, nilai

    def _cek_perintah_gerak(self, perintah):
        kode = perintah.upper().split()[0]
        if kode not in ("G0", "G1"):
            return
        target, _ = self._target(perintah)
        if not km.cek_jangkauan(target["X"], target["Y"], target["Z"], target["E"]):
            raise km.DiLuarJangkauan(
                f"Perintah '{perintah}' menuju X{target['X']:g} Y{target['Y']:g} "
                f"Z{target['Z']:g} E{target['E']:g} di luar jangkauan. Tidak dikirim.")

    def _update_posisi(self, perintah):
        kode = perintah.upper().split()[0]
        if kode == "G90":
            self.relatif = False
        elif kode == "G91":
            self.relatif = True
        elif kode == "G28":
            self.pos.update({"X": 0.0, "Y": 195.0, "Z": 130.0, "E": 0.0})
        elif kode in ("G0", "G1"):
            target, nilai = self._target(perintah)
            if "F" in nilai:
                self.F = nilai["F"]
            self.pos = target

    def _simulasikan(self, perintah):
        kode = perintah.upper().split()[0]
        durasi = 0.0
        if kode in ("G0", "G1"):
            awal = dict(self.pos)
            self._update_posisi(perintah)
            jarak = math.dist([awal[k] for k in "XYZ"], [self.pos[k] for k in "XYZ"])
            jarak = max(jarak, abs(self.pos["E"] - awal["E"]))
            durasi = jarak / self.F if self.F > 0 else 0.0
        elif kode == "G4":
            durasi = self._ambil(perintah).get("S", 0.0)
        elif kode == "G28":
            self._update_posisi(perintah)
            durasi = 5.0
        else:
            self._update_posisi(perintah)
        return ["ok (sim)", durasi]
