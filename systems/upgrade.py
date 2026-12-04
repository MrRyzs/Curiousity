import math
import random

# Efek upgrade. Tiap fungsi menerima nilai dari "efek" di data/upgrades.json,
# lalu mengubah pemain dan/atau senjata yang sedang dipakai.
# Untuk efek baru: tulis fungsinya di sini, daftarkan di EFEK, lalu pakai namanya di JSON.

def _max_hp(nilai, pemain, senjata):
    pemain.max_hp += nilai

def _pulihkan(nilai, pemain, senjata):
    pemain.pulihkan(nilai)

def _kecepatan_serang(persen, pemain, senjata):
    # dur adalah jeda antar serangan, jadi "lebih cepat" berarti jedanya dikecilkan
    senjata.dur = max(0.08, senjata.dur * (1 - persen))

def _damage(persen, pemain, senjata):
    # Dibulatkan ke atas supaya selalu naik dan HP musuh tetap bilangan bulat
    senjata.damage = math.ceil(senjata.damage * (1 + persen))

def _kecepatan_gerak(persen, pemain, senjata):
    pemain.spd = round(pemain.spd * (1 + persen))

def _jangkauan(persen, pemain, senjata):
    senjata.range = round(senjata.range * (1 + persen))

def _regen(nilai, pemain, senjata):
    pemain.regen += nilai

EFEK = {
    "max_hp": _max_hp,
    "pulihkan": _pulihkan,
    "kecepatan_serang": _kecepatan_serang,
    "damage": _damage,
    "kecepatan_gerak": _kecepatan_gerak,
    "jangkauan": _jangkauan,
    "regen": _regen,
}

def terapkan(efek, pemain, senjata):
    for nama, nilai in efek.items():
        if nama not in EFEK:
            raise ValueError(f"Efek upgrade belum ditambahkan: {nama}")

        EFEK[nama](nilai, pemain, senjata)

def pilih_kartu(data_upgrade, level_upgrade, jumlah=3):
    # Upgrade yang sudah mencapai max_level tidak ditawarkan lagi
    sisa = [
        id_upgrade
        for id_upgrade, data in data_upgrade.items()
        if level_upgrade.get(id_upgrade, 0) < data.get("max_level", 5)
    ]

    return random.sample(sisa, min(jumlah, len(sisa)))
