import json
import pygame
from pathlib import Path

MAIN_FOLDER = Path(__file__).resolve().parent.parent

# Cache spritesheet supaya file PNG besar tidak dibaca ulang setiap animasi/objek dibuat
_cache_sheet = {}

def read_json(nmfile):
    with open(MAIN_FOLDER / nmfile,"r",encoding = "utf-8") as file:
        return json.load(file)

def load_sheet(nmfile):
    if nmfile not in _cache_sheet:
        _cache_sheet[nmfile] = pygame.image.load(str(MAIN_FOLDER / nmfile)).convert_alpha()

    return _cache_sheet[nmfile]

def load_frame(nmfile, szframe, row, jum, skala=2, col=0):
    # row dan col menunjukkan frame pertama. Jika count melewati kolom terakhir,
    # pembacaan lanjut ke baris berikutnya (untuk sheet yang frame-nya berurutan)
    sprite = load_sheet(nmfile)
    lbframe, tgframe = szframe
    jml_kolom = max(1, sprite.get_width() // lbframe)
    mulai = row * jml_kolom + col
    list_frame = []

    for i in range(jum):
        baris, kolom = divmod(mulai + i, jml_kolom)
        area = pygame.Rect(
            kolom * lbframe,
            baris * tgframe,
            lbframe,
            tgframe
        )

        frame = sprite.subsurface(area).copy()
        frame = pygame.transform.scale(
            frame,
            (round(lbframe * skala), round(tgframe * skala))
        )
        list_frame.append(frame)

    return list_frame

def load_animasi(datasprite):
    list_animasi = {}
    for nmanimasi, list_arah in datasprite["animations"].items():
        list_animasi[nmanimasi] = {}

        for nm_arah, settings in list_arah.items():
            # Animasi boleh punya file, ukuran frame, dan anchor sendiri (opsional),
            # untuk boss yang spritesheet-nya dipisah per animasi dengan lebar frame berbeda
            list_frame = load_frame(
                settings.get("file", datasprite["file"]),
                tuple(settings.get("frame_size", datasprite["frame_size"])),
                settings["row"],
                settings["count"],
                datasprite.get("scale", 2),
                settings.get("col", 0)
            )
            list_animasi[nmanimasi][nm_arah] = {
                "frames": list_frame,
                "fps": settings["fps"],
                "anchor": settings.get("anchor")
            }

    return list_animasi

def area_frame(gambar, datasprite, posisi_layar, flip=False):
    # Tanpa "anchor" frame dipusatkan di posisi objek (perilaku lama).
    # Dengan "anchor": [x, y] (piksel di frame asli) titik itu yang ditempel ke posisi objek,
    # berguna untuk sheet dengan karakter tidak di tengah frame.
    area = gambar.get_rect()
    anchor = datasprite.get("anchor")

    if anchor is None:
        area.center = (round(posisi_layar.x), round(posisi_layar.y))
        return area

    skala = datasprite.get("scale", 2)
    ax = anchor[0] * skala
    ay = anchor[1] * skala

    if flip:
        ax = area.width - ax

    area.topleft = (round(posisi_layar.x - ax), round(posisi_layar.y - ay))
    return area


# Cache gambar opsional (UI). Berbeda dengan load_sheet, tidak error jika file hilang.
_cache_opsional = {}

def muat_gambar(nmfile):
    # Mengembalikan Surface, atau None jika nmfile kosong / file tidak ada / rusak.
    if not nmfile:
        return None

    if nmfile not in _cache_opsional:
        try:
            _cache_opsional[nmfile] = pygame.image.load(
                str(MAIN_FOLDER / nmfile)
            ).convert_alpha()
        except (pygame.error, FileNotFoundError):
            _cache_opsional[nmfile] = None

    return _cache_opsional[nmfile]


# Latar bergambar. cam=None -> satu gambar memenuhi layar (menu).
# cam diisi -> gambar diulang (tile) dan ikut bergeser mengikuti kamera (arena).
_cache_latar = {}

def gambar_latar(layar, nmfile, cam=None, cadangan=(0, 0, 0)):
    if nmfile not in _cache_latar:
        gambar = muat_gambar(nmfile)
        _cache_latar[nmfile] = gambar.convert() if gambar else None

    gambar = _cache_latar[nmfile]

    if gambar is None:
        layar.fill(cadangan)
        return

    if cam is None:
        if gambar.get_size() != layar.get_size():
            gambar = pygame.transform.smoothscale(gambar, layar.get_size())
            _cache_latar[nmfile] = gambar
        layar.blit(gambar, (0, 0))
        return

    lb, tg = gambar.get_size()
    x0 = -int(cam.x) % lb - lb
    y0 = -int(cam.y) % tg - tg

    for y in range(y0, layar.get_height(), tg):
        for x in range(x0, layar.get_width(), lb):
            layar.blit(gambar, (x, y))
