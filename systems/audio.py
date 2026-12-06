import pygame
from systems.assets import MAIN_FOLDER

# ---------------------------------------------------------------------------
# Daftar file suara. Nama konstanta dipakai di kode lain: audio.play(audio.SFX_...)
# ---------------------------------------------------------------------------

# Sound effect bawaan yang dipakai semua karakter (bisa ditimpa lewat "sfx" di characters.json)
SFX_KENA_HIT = "assets/sfx/kena_hit.mp3"

# Menu dan antarmuka
SFX_MENU_PINDAH = "assets/sfx/menu_pindah.wav"
SFX_MENU_PILIH = "assets/sfx/menu_pilih.wav"
SFX_MENU_KEMBALI = "assets/sfx/menu_kembali.wav"
SFX_LEVELUP = "assets/sfx/levelup.wav"
SFX_UPGRADE_PILIH = "assets/sfx/upgrade_pilih.wav"

# Senjata (dipakai sebagai nilai awal; karakter bisa menimpa lewat "sfx" di characters.json)
SFX_AYUN_PEDANG = "assets/sfx/ayun_pedang.wav"
SFX_HIT_PEDANG = "assets/sfx/hit_pedang.wav"
SFX_LEMPAR_BOOMERANG = "assets/sfx/lempar_boomerang.wav"
SFX_HIT_BOOMERANG = "assets/sfx/hit_boomerang.wav"
SFX_TEMBAK = "assets/sfx/tembak.wav"
SFX_HIT_PELURU = "assets/sfx/hit_peluru.wav"
SFX_SKELETON_SERANG = "assets/sfx/skeleton_serang.wav"

# Musuh dan boss
SFX_MUSUH_MATI = "assets/sfx/musuh_mati.wav"
SFX_BOSS_MUNCUL = "assets/sfx/boss_muncul.wav"
SFX_BOSS_LIDAH = "assets/sfx/boss_lidah.wav"
SFX_BOSS_SEMBURAN = "assets/sfx/boss_semburan.wav"
SFX_BOSS_HEAL = "assets/sfx/boss_heal.wav"
SFX_BOSS_HURT = "assets/sfx/boss_hurt.wav"
SFX_BOSS_MATI = "assets/sfx/boss_mati.wav"

# Hasil permainan
SFX_GAME_OVER = "assets/sfx/game_over.wav"
SFX_STAGE_CLEAR = "assets/sfx/stage_clear.wav"

# Musik latar (BGM). Kunci ini dipakai di game.py -> audio.bgm("sebelum")
BGM = {
    "sebelum": "assets/bgm/sebelum_battle.ogg",  # menu sampai stage dipilih
    "awal": "assets/bgm/awal_battle.ogg",        # permainan berjalan (dari awal)
    "puncak": "assets/bgm/puncak_battle.ogg",    # saat boss muncul
}

# ---------------------------------------------------------------------------
# Pengaturan volume
# ---------------------------------------------------------------------------

# Volume per sound effect (0.0 - 1.0). Ubah di sini untuk menyeimbangkan suara.
VOLUME = {
    "assets/sfx/kena_hit.mp3": 0.7,
    "assets/sfx/ngehit_musuh.mp3": 0.6,
    "assets/sfx/summon.mp3": 0.7,
    "assets/sfx/swing.mp3": 0.6,
    SFX_MENU_PINDAH: 0.45,
    SFX_MENU_PILIH: 0.6,
    SFX_MENU_KEMBALI: 0.5,
    SFX_LEVELUP: 0.7,
    SFX_UPGRADE_PILIH: 0.6,
    SFX_AYUN_PEDANG: 0.5,
    SFX_HIT_PEDANG: 0.55,
    SFX_LEMPAR_BOOMERANG: 0.5,
    SFX_HIT_BOOMERANG: 0.55,
    SFX_TEMBAK: 0.45,
    SFX_HIT_PELURU: 0.4,
    SFX_SKELETON_SERANG: 0.4,
    SFX_MUSUH_MATI: 0.5,
    SFX_BOSS_MUNCUL: 0.9,
    SFX_BOSS_LIDAH: 0.7,
    SFX_BOSS_SEMBURAN: 0.7,
    SFX_BOSS_HEAL: 0.6,
    SFX_BOSS_HURT: 0.6,
    SFX_BOSS_MATI: 0.9,
    SFX_GAME_OVER: 0.8,
    SFX_STAGE_CLEAR: 0.8,
}

# Jeda minimum (detik) sebelum file yang sama boleh diputar lagi,
# supaya suara tidak menumpuk saat banyak hit dalam waktu singkat
JEDA_MIN = 0.12

# Pengecualian jeda untuk suara tertentu (detik)
JEDA_KHUSUS = {
    SFX_MENU_PINDAH: 0.04,
    SFX_MUSUH_MATI: 0.06,
    SFX_BOSS_MUNCUL: 1.0,
    SFX_GAME_OVER: 1.0,
    SFX_STAGE_CLEAR: 1.0,
}

VOLUME_BGM = 0.45      # volume musik normal
VOLUME_BGM_REDAM = 0.18  # volume musik saat pause / layar level up
DURASI_FADE_KELUAR = 0.6  # detik, musik lama memudar sebelum diganti
DURASI_FADE_MASUK = 1.0   # detik, musik baru muncul perlahan
KECEPATAN_REDAM = 2.5     # seberapa cepat volume turun/naik saat diredam

# ---------------------------------------------------------------------------
# Mesin audio
# ---------------------------------------------------------------------------

_cache = {}
_terakhir = {}
_aktif = None
_mute = False

_bgm_sasaran = None   # kunci BGM yang diinginkan game (None = hening)
_bgm_sekarang = None  # kunci BGM yang sedang diputar
_bgm_gagal = set()    # kunci yang gagal dimuat, jangan dicoba terus-menerus
_bgm_fade = 1.0       # 0..1, pengali untuk fade masuk / keluar
_bgm_redam = False
_bgm_faktor_redam = 1.0

def _siap():
    # Mixer dicek sekali; jika perangkat audio tidak ada, game tetap jalan tanpa suara
    global _aktif

    if _aktif is None:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            # Lebih banyak kanal agar efek suara tidak saling memotong saat ramai
            pygame.mixer.set_num_channels(32)
            _aktif = True
        except pygame.error:
            _aktif = False

    return _aktif

def pra_init():
    # Panggil SEBELUM pygame.init() supaya delay efek suara kecil
    try:
        pygame.mixer.pre_init(44100, -16, 2, 512)
    except pygame.error:
        pass

# ---------- Sound effect ----------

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
    if not nmfile or _mute or not _siap():
        return

    sekarang = pygame.time.get_ticks() / 1000
    jeda = JEDA_KHUSUS.get(nmfile, JEDA_MIN)

    if sekarang - _terakhir.get(nmfile, -999) < jeda:
        return

    suara = muat(nmfile)

    if suara is not None:
        _terakhir[nmfile] = sekarang
        suara.play()

def muat_semua():
    # Muat semua efek suara di awal supaya tidak ada patah-patah saat pertama kali diputar
    if not _siap():
        return

    for nmfile in VOLUME:
        muat(nmfile)

# ---------- Musik latar ----------

def bgm(kunci):
    # Minta musik tertentu (kunci di BGM) atau None untuk hening.
    # Aman dipanggil tiap frame: musik hanya diganti jika kuncinya berbeda.
    global _bgm_sasaran
    _bgm_sasaran = kunci

def ulang_bgm(kunci):
    # Jika musik "kunci" sedang diputar, putar ulang dari awal (mis. saat Retry / Try Again).
    # Musik memudar dulu lalu dimulai lagi; musik lain tidak disentuh.
    global _bgm_sekarang

    if _bgm_sekarang == kunci:
        _bgm_sekarang = "_ulang"

def redam_bgm(ya):
    # True = kecilkan volume musik (pause, layar level up)
    global _bgm_redam
    _bgm_redam = ya

def _terapkan_volume():
    if not _siap():
        return

    nilai = 0.0 if _mute else VOLUME_BGM * _bgm_fade * _bgm_faktor_redam

    try:
        pygame.mixer.music.set_volume(max(0.0, min(1.0, nilai)))
    except pygame.error:
        pass

def update_bgm(timer):
    # Dipanggil sekali per frame dari game loop
    global _bgm_sekarang, _bgm_fade, _bgm_faktor_redam

    if not _siap():
        return

    # Redam / pulihkan volume secara halus
    tujuan = (VOLUME_BGM_REDAM / VOLUME_BGM) if _bgm_redam else 1.0

    if _bgm_faktor_redam < tujuan:
        _bgm_faktor_redam = min(tujuan, _bgm_faktor_redam + KECEPATAN_REDAM * timer)
    elif _bgm_faktor_redam > tujuan:
        _bgm_faktor_redam = max(tujuan, _bgm_faktor_redam - KECEPATAN_REDAM * timer)

    if _bgm_sekarang != _bgm_sasaran:
        # Musik lama memudar dulu, baru musik baru dimulai
        if _bgm_sekarang is not None:
            _bgm_fade = max(0.0, _bgm_fade - timer / DURASI_FADE_KELUAR)

            if _bgm_fade <= 0:
                try:
                    pygame.mixer.music.stop()
                except pygame.error:
                    pass

                _bgm_sekarang = None
        else:
            _mulai_bgm(_bgm_sasaran)
    elif _bgm_sekarang is not None and _bgm_fade < 1.0:
        _bgm_fade = min(1.0, _bgm_fade + timer / DURASI_FADE_MASUK)

    _terapkan_volume()

def _mulai_bgm(kunci):
    global _bgm_sekarang, _bgm_fade

    if kunci is None or kunci in _bgm_gagal:
        _bgm_sekarang = kunci
        return

    try:
        pygame.mixer.music.load(str(MAIN_FOLDER / BGM[kunci]))
        pygame.mixer.music.set_volume(0)
        pygame.mixer.music.play(loops=-1)
        _bgm_fade = 0.0
    except (pygame.error, FileNotFoundError, KeyError):
        # File hilang / format tidak didukung: game tetap jalan tanpa musik
        _bgm_gagal.add(kunci)

    _bgm_sekarang = kunci

# ---------- Mute ----------

def toggle_mute():
    # Tombol M di game. Mengembalikan True jika sekarang senyap.
    global _mute
    _mute = not _mute

    if _mute and _siap():
        pygame.mixer.stop()

    _terapkan_volume()
    return _mute
