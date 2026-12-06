"""Pembuat sound effect Curiousity (disintesis dengan numpy, tanpa file luar).

Jalankan dari folder proyek:  py -3 tools/buat_sfx.py
Hasil: file .wav di assets/sfx/. Ubah parameter di sini lalu jalankan ulang
jika ingin suara yang berbeda. Butuh: numpy, scipy.
"""
import wave
from pathlib import Path

import numpy as np
from scipy import signal

SR = 44100
KELUAR = Path(__file__).resolve().parent.parent / "assets" / "sfx"
rng = np.random.default_rng(7)


# ---------- Bahan dasar ----------

def waktu(dur):
    return np.arange(int(SR * dur)) / SR


def amplop(t, atk=0.005, tahan=0.0, rel=None):
    # Naik cepat, tahan, lalu turun halus sampai akhir
    dur = t[-1] + 1 / SR
    rel = dur - atk - tahan if rel is None else rel
    a = np.clip(t / max(atk, 1e-4), 0, 1)
    r = np.clip(1 - (t - atk - tahan) / max(rel, 1e-4), 0, 1)
    return a * r ** 2


def sweep(t, f0, f1, bentuk="sin", eksp=True):
    # Nada dengan frekuensi meluncur dari f0 ke f1
    p = t / t[-1]
    f = f0 * (f1 / f0) ** p if eksp else f0 + (f1 - f0) * p
    fase = 2 * np.pi * np.cumsum(f) / SR
    if bentuk == "saw":
        return signal.sawtooth(fase)
    if bentuk == "sq":
        return signal.square(fase)
    return np.sin(fase)


def nada(t, f, bentuk="sin"):
    return sweep(t, f, f, bentuk)


def noise(t):
    return rng.uniform(-1, 1, len(t))


def lp(x, f, orde=2):
    return signal.sosfilt(signal.butter(orde, f, "low", fs=SR, output="sos"), x)


def hp(x, f, orde=2):
    return signal.sosfilt(signal.butter(orde, f, "high", fs=SR, output="sos"), x)


def bp(x, f0, f1, orde=2):
    return signal.sosfilt(signal.butter(orde, [f0, f1], "band", fs=SR, output="sos"), x)


def sapuan_noise(t, f0, f1, lebar=0.5):
    # Noise "whoosh": pita frekuensi bergerak dari f0 ke f1
    hasil = np.zeros(len(t))
    potong = 24
    for i in range(potong):
        a, b = i * len(t) // potong, (i + 1) * len(t) // potong
        fc = f0 * (f1 / f0) ** ((i + 0.5) / potong)
        blok = bp(noise(t), max(fc * (1 - lebar / 2), 40), min(fc * (1 + lebar / 2), SR / 2 - 100))
        hasil[a:b] = blok[a:b]
    return hasil


def susun(*potongan, panjang=None):
    # Gabungkan potongan (offset_detik, sinyal) menjadi satu
    panjang = panjang or max(int(SR * o) + len(s) for o, s in potongan)
    hasil = np.zeros(panjang)
    for o, s in potongan:
        a = int(SR * o)
        hasil[a:a + len(s)] += s[:panjang - a]
    return hasil


def simpan(nama, x, puncak=0.9):
    x = np.nan_to_num(x)
    m = np.max(np.abs(x))
    if m > 0:
        x = x / m * puncak
    # Fade sangat singkat di ujung agar tidak ada bunyi "klik"
    n = min(int(SR * 0.004), len(x))
    x[-n:] *= np.linspace(1, 0, n)
    data = (x * 32767).astype("<i2")

    KELUAR.mkdir(parents=True, exist_ok=True)
    with wave.open(str(KELUAR / f"{nama}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def not_(semiton_dari_a4):
    return 440 * 2 ** (semiton_dari_a4 / 12)


# ---------- Menu ----------

def menu_pindah():
    t = waktu(0.07)
    return nada(t, 880, "sq") * 0.35 * amplop(t, 0.002) + nada(t, 1760) * 0.15 * amplop(t, 0.002)


def menu_pilih():
    a, b = waktu(0.08), waktu(0.16)
    return susun(
        (0.0, nada(a, not_(3), "sq") * 0.3 * amplop(a, 0.002)),
        (0.07, (nada(b, not_(10), "sq") * 0.3 + nada(b, not_(22)) * 0.2) * amplop(b, 0.002)),
    )


def menu_kembali():
    t = waktu(0.12)
    return sweep(t, 700, 380, "sq") * 0.3 * amplop(t, 0.002)


# ---------- Level up ----------

def levelup():
    potongan = []
    for i, n in enumerate([0, 4, 7, 12, 16]):
        t = waktu(0.5 if i == 4 else 0.18)
        s = (nada(t, not_(n + 3)) + 0.4 * nada(t, not_(n + 15)) + 0.2 * nada(t, not_(n + 27)))
        potongan.append((i * 0.075, s * amplop(t, 0.004)))
    t = waktu(0.6)
    kilau = hp(noise(t), 6000) * amplop(t, 0.01) * 0.08
    potongan.append((0.25, kilau))
    return susun(*potongan)


def upgrade_pilih():
    t = waktu(0.35)
    ding = nada(t, 1568) + 0.5 * nada(t, 2349) + 0.25 * nada(t, 3136)
    thump = nada(waktu(0.1), 180) * amplop(waktu(0.1), 0.002) * 0.8
    return susun((0.0, ding * amplop(t, 0.002) * 0.6), (0.0, thump))


# ---------- Senjata ----------

def ayun_pedang():
    t = waktu(0.26)
    w = sapuan_noise(t, 900, 4200, 0.9)
    return w * np.sin(np.pi * np.clip(t / t[-1], 0, 1)) ** 0.8 * 0.9


def hit_pedang():
    t = waktu(0.18)
    logam = (nada(t, 2100) * 0.4 + nada(t, 3300) * 0.25 + nada(t, 4700) * 0.15) * amplop(t, 0.001, rel=0.17)
    tebas = hp(noise(t), 1500) * amplop(t, 0.001, rel=0.06)
    bobot = sweep(t, 220, 90) * amplop(t, 0.001, rel=0.08) * 0.8
    return logam * 0.7 + tebas * 0.8 + bobot


def lempar_boomerang():
    t = waktu(0.4)
    putar = 0.55 + 0.45 * np.sin(2 * np.pi * 22 * t)
    w = sapuan_noise(t, 700, 1800, 0.6) * putar
    return w * np.sin(np.pi * np.clip(t / t[-1], 0, 1)) ** 0.7


def hit_boomerang():
    t = waktu(0.14)
    thunk = sweep(t, 260, 90) * amplop(t, 0.001, rel=0.12)
    klak = lp(noise(t), 3000) * amplop(t, 0.001, rel=0.03)
    return thunk * 0.9 + klak * 0.6


def tembak():
    t = waktu(0.16)
    letus = lp(noise(t), 5000) * amplop(t, 0.001, rel=0.07)
    zap = sweep(t, 1400, 180, "sq") * amplop(t, 0.001, rel=0.12)
    return letus * 0.8 + zap * 0.35


def hit_peluru():
    t = waktu(0.07)
    return (hp(noise(t), 2500) * 0.6 + nada(t, 900, "sq") * 0.2) * amplop(t, 0.001, rel=0.06)


def skeleton_serang():
    a = waktu(0.05)
    klak = bp(noise(a), 1500, 4500) * amplop(a, 0.001, rel=0.04)
    return susun((0.0, klak), (0.055, klak * 0.7), (0.0, nada(waktu(0.09), 330) * 0.3 * amplop(waktu(0.09), 0.001)))


# ---------- Musuh biasa ----------

def musuh_mati():
    t = waktu(0.22)
    pop = sweep(t, 520, 70) * amplop(t, 0.001, rel=0.2)
    cipratan = lp(noise(t), 2200) * amplop(t, 0.001, rel=0.12)
    return pop * 0.8 + cipratan * 0.6


# ---------- Boss ----------

def boss_muncul():
    t = waktu(1.8)
    p = t / t[-1]
    dasar = sweep(t, 48, 72, "saw") * 0.6 + sweep(t, 72, 108, "saw") * 0.35 + nada(t, 36) * 0.5
    dasar = lp(dasar, 600)
    geram = lp(noise(t), 500) * (0.5 + 0.5 * np.sin(2 * np.pi * 14 * t)) * 0.8
    bentuk = np.clip(p * 6, 0, 1) * np.clip((1 - p) * 3, 0, 1)
    hantam_t = waktu(0.5)
    hantam = sweep(hantam_t, 130, 35) * amplop(hantam_t, 0.002, rel=0.45)
    return (dasar + geram) * bentuk + susun((0.0, hantam), panjang=len(t)) * 0.9


def boss_lidah():
    t = waktu(0.32)
    p = t / t[-1]
    cambuk = sapuan_noise(t, 500, 5500, 0.8) * np.clip(p * 4, 0, 1) * (1 - p) ** 0.5
    letak = waktu(0.08)
    tamparan = (lp(noise(letak), 2500) + sweep(letak, 300, 100) * 0.8) * amplop(letak, 0.001, rel=0.07)
    return susun((0.0, cambuk * 0.8), (0.17, tamparan * 0.9), panjang=len(t))


def boss_semburan():
    t = waktu(0.38)
    p = t / t[-1]
    mod = nada(t, 38) * (60 + 200 * (1 - p))
    f = 320 + 500 * p
    gelembung = np.sin(2 * np.pi * np.cumsum(f + mod) / SR)
    desis = hp(noise(t), 2500) * 0.35
    return (gelembung * 0.7 + desis) * amplop(t, 0.01, rel=0.36)


def boss_heal():
    t = waktu(1.0)
    p = t / t[-1]
    naik = sweep(t, 330, 1320, "sin", eksp=True)
    harmonik = sweep(t, 495, 1980)
    getar = 0.7 + 0.3 * np.sin(2 * np.pi * 9 * t)
    kilau = hp(noise(t), 7000) * 0.07 * p
    return ((naik + 0.5 * harmonik) * getar * 0.6 + kilau) * np.clip(p * 8, 0, 1) * np.clip((1 - p) * 4, 0, 1)


def boss_hurt():
    t = waktu(0.26)
    suara = lp(sweep(t, 190, 85, "saw"), 900) * amplop(t, 0.004, rel=0.24)
    serak = lp(noise(t), 700) * amplop(t, 0.004, rel=0.18) * 0.5
    return suara + serak


def boss_mati():
    t = waktu(1.7)
    p = t / t[-1]
    geram = lp(sweep(t, 170, 40, "saw"), 700) * amplop(t, 0.01, tahan=0.2, rel=1.3)
    serak = lp(noise(t), 600) * (0.6 + 0.4 * np.sin(2 * np.pi * 11 * t)) * (1 - p) ** 1.5 * 0.6
    ledak_t = waktu(0.9)
    ledak = (lp(noise(ledak_t), 1800) * 0.7 + sweep(ledak_t, 200, 30) * 0.9) * amplop(ledak_t, 0.002, rel=0.85)
    return geram + serak + susun((0.55, ledak), panjang=len(t))


# ---------- Hasil permainan ----------

def game_over():
    nots = [(0.00, 7, 0.5), (0.35, 3, 0.5), (0.70, 0, 0.5), (1.05, -9, 1.3)]
    potongan = []
    for mulai, n, dur in nots:
        t = waktu(dur)
        s = lp(nada(t, not_(n - 12), "saw") * 0.5 + nada(t, not_(n - 24)) * 0.5, 1400)
        potongan.append((mulai, s * amplop(t, 0.01, tahan=dur * 0.3)))
    return susun(*potongan)


def stage_clear():
    urut = [(0.00, 0, 0.14), (0.14, 0, 0.14), (0.28, 0, 0.14), (0.42, 5, 0.45), (0.78, 3, 0.2), (0.98, 7, 1.2)]
    potongan = []
    for mulai, n, dur in urut:
        t = waktu(dur)
        s = nada(t, not_(n), "sq") * 0.25 + nada(t, not_(n + 12)) * 0.4 + nada(t, not_(n + 19)) * 0.15
        potongan.append((mulai, s * amplop(t, 0.004, tahan=dur * 0.4)))
    t = waktu(1.2)
    akor = sum(nada(t, not_(n)) for n in (7 - 12, 11 - 12, 14 - 12)) * 0.25 * amplop(t, 0.01, tahan=0.5)
    potongan.append((0.98, akor))
    return susun(*potongan)


DAFTAR = {
    "menu_pindah": menu_pindah, "menu_pilih": menu_pilih, "menu_kembali": menu_kembali,
    "levelup": levelup, "upgrade_pilih": upgrade_pilih,
    "ayun_pedang": ayun_pedang, "hit_pedang": hit_pedang,
    "lempar_boomerang": lempar_boomerang, "hit_boomerang": hit_boomerang,
    "tembak": tembak, "hit_peluru": hit_peluru, "skeleton_serang": skeleton_serang,
    "musuh_mati": musuh_mati,
    "boss_muncul": boss_muncul, "boss_lidah": boss_lidah, "boss_semburan": boss_semburan,
    "boss_heal": boss_heal, "boss_hurt": boss_hurt, "boss_mati": boss_mati,
    "game_over": game_over, "stage_clear": stage_clear,
}

if __name__ == "__main__":
    for nama, fungsi in DAFTAR.items():
        simpan(nama, fungsi())
        print("dibuat:", nama)
