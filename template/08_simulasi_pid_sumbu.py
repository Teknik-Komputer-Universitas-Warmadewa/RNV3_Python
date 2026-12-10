"""
08 - Analisis dan simulasi PID satu sumbu (Teknik Kendali dan Otomasi) - tanpa robot
Model sumbu (pendekatan untuk latihan, parameter dapat diganti hasil eksperimen):
             K
  G(s) = -----------------------      K = 1, tau1 = 0.2 s (mekanik), tau2 = 0.05 s (driver)
          s (tau1 s + 1)(tau2 s + 1)
Tahapan analisis:
  1. Persamaan karakteristik loop tertutup dengan kendali P
  2. Routh-Hurwitz -> Kp kritis (Ku) dan frekuensi osilasi (wu), Pu = 2 pi / wu
  3. Tuning Ziegler-Nichols (metode osilasi) -> Kp, Ti, Td
  4. Simulasi respons step: P vs PI vs PID, hitung %OS, Tr, Ts, e_ss, pole dominan
Catatan: plant sudah memiliki integrator (1/s), sehingga e_ss step = 0 tanpa aksi I.
Aksi I justru menambah lag fasa -> PI hasil ZN hampir tidak stabil. Bandingkan!
"""
import os, sys, math
import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from scipy import signal

K, TAU1, TAU2 = 1.0, 0.2, 0.05

# 1-2. Kendali P: tau1*tau2 s^3 + (tau1+tau2) s^2 + s + K Kp = 0
a3, a2, a1 = TAU1 * TAU2, TAU1 + TAU2, 1.0
Ku = a2 * a1 / (a3 * K)            # baris s^1 Routh = 0  ->  a2*a1 - a3*K*Kp = 0
wu = math.sqrt(a1 / a3)            # dari persamaan bantu a2 s^2 + K Ku = 0
Pu = 2 * math.pi / wu
print(f"Persamaan karakteristik: {a3:g} s^3 + {a2:g} s^2 + {a1:g} s + {K:g} Kp = 0")
print(f"Routh: stabil jika 0 < Kp < Ku = {Ku:.2f};  wu = {wu:.2f} rad/s;  Pu = {Pu:.3f} s")

# 3. Ziegler-Nichols
zn = {
    "P":   (0.5 * Ku, None, None),
    "PI":  (0.45 * Ku, Pu / 1.2, None),
    "PID": (0.6 * Ku, Pu / 2, Pu / 8),
}
plant_num, plant_den = [K], np.polymul([1, 0], np.polymul([TAU1, 1], [TAU2, 1]))


def loop_tertutup(kp, ti, td):
    # C(s) = Kp (1 + 1/(Ti s) + Td s) = Kp (Ti Td s^2 + Ti s + 1) / (Ti s)
    if ti is None:
        cn, cd = [kp], [1]
    elif td is None:
        cn, cd = [kp * ti, kp], [ti, 0]
    else:
        cn, cd = [kp * ti * td, kp * ti, kp], [ti, 0]
    num = np.polymul(cn, plant_num)
    den = np.polyadd(np.polymul(cd, plant_den), num)
    return signal.TransferFunction(num, den)


def metrik(t, y):
    yss = y[-1]
    os_ = max(0.0, (y.max() - yss) / yss * 100)
    tr = t[np.argmax(y >= 0.9 * yss)] - t[np.argmax(y >= 0.1 * yss)]
    di_luar = np.where(np.abs(y - yss) > 0.02 * abs(yss))[0]
    ts = t[di_luar[-1]] if len(di_luar) else 0.0
    return os_, tr, ts, 1 - yss


t = np.linspace(0, 12, 12000)
print(f"\n{'Jenis':<5}{'Kp':>8}{'Ti':>8}{'Td':>8}{'%OS':>8}{'Tr(s)':>8}{'Ts(s)':>8}{'e_ss':>8}   pole dominan")
plt.figure(figsize=(8, 5))
for nama, (kp, ti, td) in zn.items():
    sys_cl = loop_tertutup(kp, ti, td)
    _, y = signal.step(sys_cl, T=t)
    os_, tr, ts, ess = metrik(t, y)
    pd = max(sys_cl.poles, key=lambda p: p.real)          # pole paling dekat sumbu imajiner
    print(f"{nama:<5}{kp:8.2f}{(ti or 0):8.3f}{(td or 0):8.4f}{os_:8.1f}{tr:8.3f}{ts:8.3f}{ess:8.3f}"
          f"   {pd.real:.3f} {pd.imag:+.3f}j")
    plt.plot(t, y, label=f"{nama} ZN (Kp={kp:.1f})")
plt.axhline(1, color="k", ls=":")
plt.xlabel("t (s)"); plt.ylabel("posisi ternormalisasi")
plt.title("Respons step sumbu RNV3 (model) dengan tuning Ziegler-Nichols")
plt.grid(alpha=0.3); plt.legend()
plt.tight_layout(); plt.savefig("hasil_08_pid.png", dpi=120)
print("\nGambar disimpan: hasil_08_pid.png")
if matplotlib.get_backend().lower() != "agg":
    plt.show()
