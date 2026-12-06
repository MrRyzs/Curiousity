import pygame

from systems import audio
from systems.assets import MAIN_FOLDER, muat_gambar

# Ukuran kartu bawaan (sama dengan assets/ui/levelup/kartu.png).
# Semua angka posisi di bawah ditulis untuk ukuran ini, lalu otomatis
# diskalakan jika gambar kartu diganti dengan ukuran lain.
UKURAN_BAWAAN = (340, 300)

MARGIN = 24
NOMOR_Y = 40
KATEGORI_Y = 112
JUDUL_Y = 148
DESKRIPSI_Y = 186
BARIS_TINGGI = 22
PIPS_Y = 262
ANGKAT_TERPILIH = 8

# Warna teks
WARNA_KECIL = (104, 232, 198)
WARNA_JUDUL = (236, 243, 255)
WARNA_SUB = (150, 166, 190)
WARNA_SUB_REDUP = (110, 126, 150)
WARNA_NOMOR = (138, 154, 178)
WARNA_NAMA = (240, 246, 255)
WARNA_DESKRIPSI = (132, 148, 172)
WARNA_PIP_KOSONG = (44, 56, 76)
WARNA_PETUNJUK = (98, 112, 136)

# Tombol angka untuk langsung memilih kartu 1-5
TOMBOL_ANGKA = {
    pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3, pygame.K_5: 4,
    pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2, pygame.K_KP4: 3, pygame.K_KP5: 4,
}

_cache_font = {}

def _font(ukuran, tebal=False, file=None):
    kunci = (ukuran, tebal, file)

    if kunci not in _cache_font:
        font = None

        if file:
            try:
                font = pygame.font.Font(str(MAIN_FOLDER / file), ukuran)
            except (pygame.error, FileNotFoundError, OSError):
                font = None

        if font is None:
            # Windows punya Segoe UI; kalau tidak ada, pakai font bawaan pygame
            font = pygame.font.SysFont(
                "segoeui,arial,dejavusans,liberationsans",
                ukuran,
                bold=tebal,
            )

        _cache_font[kunci] = font

    return _cache_font[kunci]

def _teks_spasi(font, teks, warna, spasi):
    # Teks dengan jarak antar huruf (untuk label kecil seperti "LEVEL UP")
    bagian = [font.render(huruf, True, warna) for huruf in teks]
    lebar = sum(b.get_width() for b in bagian) + spasi * max(0, len(bagian) - 1)

    hasil = pygame.Surface((max(1, lebar), font.get_height()), pygame.SRCALPHA)
    x = 0

    for b in bagian:
        hasil.blit(b, (x, 0))
        x += b.get_width() + spasi

    return hasil

def _baris_warna(font, potongan):
    # Satu baris dari beberapa potongan teks berwarna: [(teks, warna), ...]
    bagian = [font.render(teks, True, warna) for teks, warna in potongan]
    lebar = sum(b.get_width() for b in bagian)

    hasil = pygame.Surface((max(1, lebar), font.get_height()), pygame.SRCALPHA)
    x = 0

    for b in bagian:
        hasil.blit(b, (x, 0))
        x += b.get_width()

    return hasil

def _bungkus(font, teks, lebar_maks):
    baris = []
    sekarang = ""

    for kata in teks.split():
        coba = kata if not sekarang else f"{sekarang} {kata}"

        if font.size(coba)[0] <= lebar_maks:
            sekarang = coba
        else:
            if sekarang:
                baris.append(sekarang)
            sekarang = kata

    if sekarang:
        baris.append(sekarang)

    return baris


class LayarLevelUp:
    """
    Layar pilih upgrade saat naik level. Waktu permainan berhenti selama layar ini tampil.

    Tampilan kartu diambil dari gambar PNG (lihat "gambar" di data/upgrades.json dan
    "ikon" / "kartu" / "kartu_terpilih" per upgrade). Teks digambar oleh kode di atas
    gambar, jadi bagian gambar yang dilewati teks sebaiknya dibiarkan polos
    (lihat assets/ui/levelup/_panduan_tata_letak.png). Jika sebuah file gambar tidak
    ada, kartu digambar dengan bentuk sederhana sehingga game tetap jalan.
    """

    def __init__(self, pengaturan, data_upgrade, lebar, tinggi):
        self.cfg = pengaturan
        self.data = data_upgrade
        self.lebar = lebar
        self.tinggi = tinggi

        gambar = pengaturan.get("gambar", {})
        self.img_latar = muat_gambar(gambar.get("latar"))
        self.img_kartu = muat_gambar(gambar.get("kartu"))
        self.img_terpilih = muat_gambar(gambar.get("kartu_terpilih"))
        self.img_bingkai = muat_gambar(gambar.get("bingkai_terpilih"))
        self.img_plat = muat_gambar(gambar.get("plat_ikon"))

        # Font kustom opsional; kalau file-nya tidak ada, dipakai font sistem
        self.file_font = pengaturan.get("font")

        if self.file_font and not (MAIN_FOLDER / self.file_font).exists():
            self.file_font = None

        self.pilihan = []
        self.index = 0
        self.level = 1
        self.level_upgrade = {}
        self.jeda = 0.0

        self.rect_kartu = []
        self._cache = {}

    def font(self, ukuran, tebal=False):
        # Font kustom dipakai apa adanya (tebalnya ikut file font itu)
        return _font(max(8, round(ukuran)), tebal, self.file_font)

    # ---------- Kendali dari Game ----------

    def buka(self, pilihan, level, level_upgrade):
        self.pilihan = list(pilihan)
        self.level = level
        self.level_upgrade = level_upgrade
        self.index = 0
        self.jeda = self.cfg.get("jeda_input", 0.4)

        self._susun()

    def update(self, timer):
        self.jeda = max(0, self.jeda - timer)

    def input(self, event, pos_mouse):
        # Mengembalikan id upgrade yang dipilih, atau None jika belum memilih
        if not self.pilihan:
            return None

        if event.type == pygame.MOUSEMOTION:
            index = self._kartu_di(pos_mouse(event.pos))

            if index is not None and index != self.index:
                self.index = index
                audio.play(audio.SFX_MENU_PINDAH)

            return None

        # Jeda singkat setelah layar muncul supaya tombol yang masih ditekan tidak langsung memilih
        if self.jeda > 0:
            return None

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_LEFT, pygame.K_a):
                self.index = (self.index - 1) % len(self.pilihan)
                audio.play(audio.SFX_MENU_PINDAH)

            elif event.key in (pygame.K_RIGHT, pygame.K_d):
                self.index = (self.index + 1) % len(self.pilihan)
                audio.play(audio.SFX_MENU_PINDAH)

            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.pilihan[self.index]

            else:
                nomor = TOMBOL_ANGKA.get(event.key)

                if nomor is not None and nomor < len(self.pilihan):
                    return self.pilihan[nomor]

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            index = self._kartu_di(pos_mouse(event.pos))

            if index is not None:
                return self.pilihan[index]

        return None

    # ---------- Tata letak ----------

    def _susun(self):
        jumlah = len(self.pilihan)
        lebar0, tinggi0 = (
            self.img_kartu.get_size() if self.img_kartu else UKURAN_BAWAAN
        )
        jarak = self.cfg.get("jarak_kartu", 28)

        # Kecilkan kartu jika tidak muat di layar
        ruang = self.lebar - 60 - (jumlah - 1) * jarak
        skala = min(1.0, ruang / (jumlah * lebar0))

        lebar = round(lebar0 * skala)
        tinggi = round(tinggi0 * skala)

        total = jumlah * lebar + (jumlah - 1) * jarak
        kiri = (self.lebar - total) // 2
        atas = round(self.tinggi * 0.37)

        self.rect_kartu = [
            pygame.Rect(kiri + i * (lebar + jarak), atas, lebar, tinggi)
            for i in range(jumlah)
        ]

    def _kartu_di(self, posisi):
        for index, rect in enumerate(self.rect_kartu):
            if rect.collidepoint(posisi):
                return index

        return None

    # ---------- Gambar ----------

    def _skala(self, gambar, ukuran):
        if tuple(gambar.get_size()) == tuple(ukuran):
            return gambar

        kunci = ("skala", id(gambar), tuple(ukuran))

        if kunci not in self._cache:
            self._cache[kunci] = pygame.transform.smoothscale(gambar, ukuran)

        return self._cache[kunci]

    def gambar(self, layar):
        if not self.pilihan:
            return

        self._gambar_latar(layar)
        self._gambar_judul(layar)

        for nomor, (rect, id_upgrade) in enumerate(zip(self.rect_kartu, self.pilihan)):
            self._gambar_kartu(layar, rect, id_upgrade, nomor)

        self._gambar_petunjuk(layar)

    def _gambar_latar(self, layar):
        if self.img_latar is not None:
            layar.blit(self._skala(self.img_latar, layar.get_size()), (0, 0))
            return

        gelap = pygame.Surface(layar.get_size(), pygame.SRCALPHA)
        gelap.fill((4, 8, 18, 215))
        layar.blit(gelap, (0, 0))

    def _gambar_judul(self, layar):
        tengah = self.lebar // 2
        atas = self.rect_kartu[0].top

        kecil = _teks_spasi(
            self.font(15, True),
            self.cfg.get("judul_kecil", "LEVEL UP"),
            WARNA_KECIL,
            4,
        )
        layar.blit(kecil, kecil.get_rect(center=(tengah, atas - 118)))

        besar = self.font(44, True).render(
            self.cfg.get("judul", "Pilih upgrade"),
            True,
            WARNA_JUDUL,
        )
        layar.blit(besar, besar.get_rect(center=(tengah, atas - 80)))

        sub = _baris_warna(self.font(16), [
            (f"LEVEL {self.level}", WARNA_SUB),
            ("   /   ", WARNA_SUB_REDUP),
            (self.cfg.get("subjudul", ""), WARNA_SUB_REDUP),
        ])
        layar.blit(sub, sub.get_rect(center=(tengah, atas - 32)))

    def _gambar_petunjuk(self, layar):
        bawah = self.rect_kartu[0].bottom
        jumlah = len(self.pilihan)

        petunjuk = self.font(14).render(
            f"A / D untuk memilih   |   Enter atau angka 1-{jumlah} untuk mengambil   |   atau klik kartu",
            True,
            WARNA_PETUNJUK,
        )
        layar.blit(
            petunjuk,
            petunjuk.get_rect(center=(self.lebar // 2, bawah + 48)),
        )

    def _latar_kartu(self, data, terpilih, ukuran):
        # Gambar khusus per upgrade ("kartu" / "kartu_terpilih" di JSON) menimpa gambar umum
        khusus = muat_gambar(data.get("kartu_terpilih" if terpilih else "kartu"))
        gambar = khusus or (self.img_terpilih if terpilih else self.img_kartu)

        if gambar is not None:
            return self._skala(gambar, ukuran)

        # Cadangan jika file gambar tidak ada
        kunci = ("kartu_cadangan", terpilih, tuple(ukuran))

        if kunci not in self._cache:
            permukaan = pygame.Surface(ukuran, pygame.SRCALPHA)
            warna = (27, 41, 66) if terpilih else (19, 27, 46)
            garis = (84, 104, 140) if terpilih else (46, 58, 82)
            radius = round(18 * ukuran[0] / UKURAN_BAWAAN[0])

            pygame.draw.rect(permukaan, warna, permukaan.get_rect(), border_radius=radius)
            pygame.draw.rect(permukaan, garis, permukaan.get_rect(), width=1, border_radius=radius)
            self._cache[kunci] = permukaan

        return self._cache[kunci]

    def _bingkai(self, warna, ukuran):
        # Bingkai putih diwarnai sesuai warna upgrade
        kunci = ("bingkai", tuple(warna), tuple(ukuran))

        if kunci not in self._cache:
            if self.img_bingkai is not None:
                bingkai = self._skala(self.img_bingkai, ukuran).copy()
                bingkai.fill((*warna, 255), special_flags=pygame.BLEND_RGBA_MULT)
            else:
                bingkai = pygame.Surface(ukuran, pygame.SRCALPHA)
                radius = round(18 * ukuran[0] / UKURAN_BAWAAN[0])
                pygame.draw.rect(bingkai, warna, bingkai.get_rect(), width=2, border_radius=radius)

            self._cache[kunci] = bingkai

        return self._cache[kunci]

    def _gambar_ikon(self, layar, data, area_plat, k):
        # Plat di belakang ikon
        if self.img_plat is not None:
            plat = self._skala(self.img_plat, area_plat.size)
            layar.blit(plat, area_plat)
        else:
            pygame.draw.rect(layar, (36, 50, 72), area_plat, border_radius=round(12 * k))

        ikon = muat_gambar(data.get("ikon"))
        batas = round(area_plat.width * 0.8)

        if ikon is None:
            # Cadangan: bintang kecil berwarna
            x, y = area_plat.center
            r = round(area_plat.width * 0.3)
            titik = [(x, y - r), (x + r // 3, y - r // 3), (x + r, y), (x + r // 3, y + r // 3),
                     (x, y + r), (x - r // 3, y + r // 3), (x - r, y), (x - r // 3, y - r // 3)]
            pygame.draw.polygon(layar, tuple(data.get("warna", (255, 255, 255))), titik)
            return

        lebar, tinggi = ikon.get_size()
        rasio = min(batas / lebar, batas / tinggi)
        ukuran = (max(1, round(lebar * rasio)), max(1, round(tinggi * rasio)))

        kunci = ("ikon", id(ikon), ukuran)

        if kunci not in self._cache:
            if rasio < 1:
                self._cache[kunci] = pygame.transform.smoothscale(ikon, ukuran)
            else:
                # Pixel art diperbesar tanpa dihaluskan
                self._cache[kunci] = pygame.transform.scale(ikon, ukuran)

        gambar = self._cache[kunci]
        layar.blit(gambar, gambar.get_rect(center=area_plat.center))

    def _gambar_kartu(self, layar, rect, id_upgrade, nomor):
        data = self.data[id_upgrade]
        terpilih = nomor == self.index
        warna = tuple(data.get("warna", (255, 255, 255)))

        sx = rect.width / UKURAN_BAWAAN[0]
        sy = rect.height / UKURAN_BAWAAN[1]
        k = min(sx, sy)

        # Kartu yang disorot sedikit terangkat
        if terpilih:
            rect = rect.move(0, -round(ANGKAT_TERPILIH * k))

        layar.blit(self._latar_kartu(data, terpilih, rect.size), rect)

        if terpilih:
            layar.blit(self._bingkai(warna, rect.size), rect)

        margin = round(MARGIN * sx)
        kiri = rect.left + margin
        kanan = rect.right - margin

        # Ikon
        sisi = self.img_plat.get_width() if self.img_plat else 54
        area_plat = pygame.Rect(
            kiri,
            rect.top + round(MARGIN * sy),
            round(sisi * k),
            round(sisi * k),
        )
        self._gambar_ikon(layar, data, area_plat, k)

        # Nomor kartu (01, 02, 03)
        teks = self.font(20 * k, True).render(f"{nomor + 1:02d}", True, WARNA_NOMOR)
        layar.blit(teks, teks.get_rect(midright=(kanan, rect.top + round(NOMOR_Y * sy))))

        # Kategori
        teks = _teks_spasi(self.font(13 * k, True), data.get("kategori", ""), warna, 2)
        layar.blit(teks, teks.get_rect(midleft=(kiri, rect.top + round(KATEGORI_Y * sy))))

        # Nama upgrade
        teks = self.font(28 * k, True).render(data.get("nama", id_upgrade), True, WARNA_NAMA)
        layar.blit(teks, teks.get_rect(midleft=(kiri, rect.top + round(JUDUL_Y * sy))))

        # Deskripsi (maksimal 3 baris)
        font_desk = self.font(16 * k)
        baris = _bungkus(font_desk, data.get("deskripsi", ""), kanan - kiri)

        for i, isi in enumerate(baris[:3]):
            teks = font_desk.render(isi, True, WARNA_DESKRIPSI)
            y = rect.top + round(DESKRIPSI_Y * sy) + round(i * BARIS_TINGGI * k)
            layar.blit(teks, teks.get_rect(midleft=(kiri, y)))

        # Level upgrade: kotak terisi sampai level yang akan didapat
        maks = data.get("max_level", 5)
        level = self.level_upgrade.get(id_upgrade, 0) + 1
        y_pips = rect.top + round(PIPS_Y * sy)

        label = self.font(15 * k, True).render(f"LV {level}", True, warna)
        area_label = label.get_rect(midright=(kanan, y_pips))
        layar.blit(label, area_label)

        tinggi_pip = max(3, round(5 * k))
        jarak_pip = max(2, round(6 * k))
        lebar_pip = round(20 * k)
        ruang = area_label.left - kiri - round(12 * k)

        if maks * lebar_pip + (maks - 1) * jarak_pip > ruang:
            lebar_pip = max(4, (ruang - (maks - 1) * jarak_pip) // maks)

        for i in range(maks):
            pygame.draw.rect(
                layar,
                warna if i < level else WARNA_PIP_KOSONG,
                (
                    kiri + i * (lebar_pip + jarak_pip),
                    y_pips - tinggi_pip // 2,
                    lebar_pip,
                    tinggi_pip,
                ),
                border_radius=tinggi_pip // 2,
            )
