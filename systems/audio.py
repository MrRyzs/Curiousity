import pygame
from systems.assets import MAIN_FOLDER

# Sound effect bawaan yang dipakai semua karakter (bisa ditimpa lewat "sfx" di characters.json)
SFX_KENA_HIT = "assets/sfx/kena_hit.mp3"

# Volume per sound effect (0.0 - 1.0). Ubah di sini untuk menyeimbangkan suara.
VOLUME = {
    "assets/sfx/kena_hit.mp3": 0.7,
    "assets/sfx/ngehit_musuh.mp3": 0.6,
    "assets/sfx/summon.mp3": 0.7,
    "assets/sfx/swing.mp3": 0.6,
}

# Jeda minimum (detik) sebelum file yang sama boleh diputar lagi,
# supaya suara tidak menumpuk saat banyak hit dalam waktu singkat
JEDA_MIN = 0.12

_cache = {}
_terakhir = {}
_aktif = None

def _siap():
    # Mixer dicek sekali; jika perangkat audio tidak ada, game tetap jalan tanpa suara
    global _aktif

    if _aktif is None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            _aktif = True
        except pygame.error:
            _aktif = False

    return _aktif

def muat(nmfile):
    if nmfile not in _cache:
        try:
            suara = pygame.mixer.Sound(str(MAIN_FOLDER / nmfile))
            suara.set_volume(VOLUME.get(nmfile, 1.0))
            _cache[nmfile] = suara
        except (pygame.error, FileNotFoundError):
            _cache[nmfile] = None

    return _cache[nmfile]

def play(nmfile):
    # Aman dipanggil kapan saja: tidak melakukan apa-apa jika nmfile kosong / audio tidak tersedia
    if not nmfile or not _siap():
        return

    sekarang = pygame.time.get_ticks() / 1000

    if sekarang - _terakhir.get(nmfile, -999) < JEDA_MIN:
        return

    suara = muat(nmfile)

    if suara is not None:
        _terakhir[nmfile] = sekarang
        suara.play()
