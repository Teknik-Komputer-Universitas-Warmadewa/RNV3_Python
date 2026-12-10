"""
07 - Kendali loop tertutup diskret pada sumbu Z (Teknik Kendali dan Otomasi)
Python bertindak sebagai pengendali, robot sebagai plant.
Tiap periode sampling k:
    e[k] = r - y[k]                         galat
    u[k] = Kp e[k] + Ki * sum(e)            perintah PI (mm), dibatasi +-U_MAX
    robot: G91 G0 Z{u[k]}                   gerak relatif sebesar u
    y[k+1] = y[k] + u[k] + w                w = gangguan per langkah (disuntikkan, mm)
Model plant: integrator diskret  G(z) = 1/(z - 1).
Untuk P saja (Ki = 0, w = 0):  y[k+1] = (1 - Kp) y[k] + Kp r
    pole  z = 1 - Kp  -> stabil jika 0 < Kp < 2
    Kp = 1 -> deadbeat (sampai dalam 1 langkah); 1 < Kp < 2 -> berosilasi
    galat tunak dengan gangguan w:  e_ss = -w / Kp   (hilang jika Ki > 0)
Catatan: RNV3 tidak punya encoder. y[k] diambil dari M114 (hitungan firmware);
gangguan w disuntikkan di perangkat lunak agar efek kendali terlihat.
Ganti fungsi ukur() jika kelompok memakai sensor/kamera.
"""
import os, sys, math
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from rnv3 import RNV3

PORT = None
JALANKAN_ROBOT = False          # True = loop dijalankan di robot dengan KP_ROBOT
Y0, R = 20.0, 0.0               # posisi awal dan setpoint Z (mm)
U_MAX = 40.0                    # saturasi perintah per langkah (mm)
W = -2.0                        # gangguan per langkah (mm), 0 = tanpa gangguan
LANGKAH = 15
KP_LIST = [0.3, 0.7, 1.0, 1.5, 1.9]
KP_ROBOT, KI_ROBOT = 0.7, 0.0


def simulasi(kp, ki=0.0, w=W, n=LANGKAH):
    y, s, ys = Y0, 0.0, [Y0]
    for _ in range(n):
        e = R - y
        s += e
        u = max(-U_MAX, min(U_MAX, kp * e + ki * s))
        y = y + u + w
        ys.append(y)
    return np.array(ys)


# ---- Analisis teori ----
print(f"Kp    pole z=1-Kp   stabil   langkah menuju 2%   e_ss (P, w={W})")
for kp in KP_LIST:
    p = 1 - kp
    n2 = "1 (deadbeat)" if abs(p) < 1e-9 else (f"{math.log(0.02) / math.log(abs(p)):.1f}" if abs(p) < 1 else "-")
    print(f"{kp:<5} {p:>8.2f}      {'ya' if abs(p) < 1 else 'TIDAK':<7}  {n2:>18}   {-W / kp:8.2f} mm")

fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
k = np.arange(LANGKAH + 1)
for kp in KP_LIST:
    ax[0].step(k, simulasi(kp, 0.0, 0.0), where="post", label=f"Kp={kp}")
ax[0].axhline(R, color="k", ls=":")
ax[0].set(title="Kendali P tanpa gangguan", xlabel="langkah k", ylabel="Z (mm)")
for kp, ki in [(0.7, 0.0), (0.7, 0.2), (0.7, 0.4)]:
    ax[1].step(k, simulasi(kp, ki), where="post", label=f"Kp={kp}, Ki={ki}")
ax[1].axhline(R, color="k", ls=":")
ax[1].set(title=f"P vs PI dengan gangguan w={W} mm/langkah", xlabel="langkah k", ylabel="Z (mm)")
for a in ax:
    a.grid(alpha=0.3); a.legend(fontsize=8)
plt.tight_layout(); plt.savefig("hasil_07_loop_diskret.png", dpi=120)
print("Gambar disimpan: hasil_07_loop_diskret.png")

# ---- Eksperimen di robot ----
if JALANKAN_ROBOT:
    assert 0 < KP_ROBOT < 1.95, "Batasi Kp < 1.95 di robot nyata"
    robot = RNV3(PORT)

    def ukur():
        return robot.baca_posisi()["Z"]

    try:
        robot.home()
        robot.gerak(x=0, y=195, z=Y0, f=30)
        robot.mode_relatif()
        robot.aktifkan_stop_keyboard()
        y, s, ys = ukur(), 0.0, []
        for _ in range(LANGKAH):
            if robot.stop_event.is_set():
                break
            ys.append(y)
            e = R - y
            s += e
            u = max(-U_MAX, min(U_MAX, KP_ROBOT * e + KI_ROBOT * s)) + W
            robot.kirim(f"G0 Z{u:.2f} F30")
            y = ukur()
        ys.append(y)
        robot.mode_absolut()
        robot.gerak(z=130, f=30)
        print("Respons robot:", [round(v, 2) for v in ys])
        print("Simulasi     :", [round(float(v), 2) for v in simulasi(KP_ROBOT, KI_ROBOT)][:len(ys)])
    finally:
        robot.mode_absolut()
        robot.simpan_log("log_07_loop.csv")
        robot.tutup()
elif matplotlib.get_backend().lower() != "agg":
    plt.show()
