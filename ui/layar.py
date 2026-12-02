import pygame

from ui import tema


class Layar:
    """
    Mengatur jendela game supaya bisa diperbesar sampai memenuhi layar
    (klik ikon kotak / maximize di pojok kanan atas) dan diperkecil kembali
    (klik ikon yang sama lagi).

    Cara kerja:
    - Game tetap menggambar di `kanvas` berukuran tetap (lebar x tinggi logika),
      jadi posisi HUD, kamera, spawn musuh, dll tidak perlu diubah.
    - Saat `tampil()` dipanggil, kanvas diskalakan ke ukuran jendela yang
      sebenarnya dengan perbandingan aspek tetap (sisanya jadi pita warna latar).
    - `pos_mouse()` mengubah posisi mouse di jendela kembali ke koordinat kanvas,
      supaya tombol (misalnya PAUSE) tetap bisa diklik di ukuran berapa pun.
    """

    def __init__(self, lebar, tinggi, judul="Curiousity"):
        self.lebar = lebar
        self.tinggi = tinggi

        # RESIZABLE membuat tombol maximize di pojok kanan atas jendela aktif
        self.jendela = pygame.display.set_mode(
            (lebar, tinggi),
            pygame.RESIZABLE,
        )
        pygame.display.set_caption(judul)

        # Surface tempat semua objek game digambar (ukuran tetap)
        self.kanvas = pygame.Surface((lebar, tinggi)).convert()

        self.skala = 1.0
        self.area = pygame.Rect(0, 0, lebar, tinggi)
        self._ukuran_jendela = None

        self._hitung_area()

    def _hitung_area(self):
        # Ambil surface jendela terbaru (ukurannya berubah saat maximize/restore)
        self.jendela = pygame.display.get_surface()
        ukuran = self.jendela.get_size()

        if ukuran == self._ukuran_jendela:
            return

        self._ukuran_jendela = ukuran
        lebar_win, tinggi_win = ukuran

        # Skala terbesar yang muat tanpa merusak perbandingan aspek
        self.skala = min(
            lebar_win / self.lebar,
            tinggi_win / self.tinggi,
        )

        lebar_baru = max(1, round(self.lebar * self.skala))
        tinggi_baru = max(1, round(self.tinggi * self.skala))

        self.area = pygame.Rect(0, 0, lebar_baru, tinggi_baru)
        self.area.center = (lebar_win // 2, tinggi_win // 2)

        # Bersihkan sisa gambar lama (pita di kiri/kanan atau atas/bawah)
        self.jendela.fill(tema.LATAR)

    def tampil(self):
        # Gantikan pygame.display.flip() di game
        self._hitung_area()

        if self.area.size == self.kanvas.get_size():
            self.jendela.blit(self.kanvas, self.area)
        else:
            hasil = pygame.transform.scale(self.kanvas, self.area.size)
            self.jendela.blit(hasil, self.area)

        pygame.display.flip()

    def pos_mouse(self, pos=None):
        # Ubah posisi mouse di jendela menjadi posisi di kanvas game
        if pos is None:
            pos = pygame.mouse.get_pos()

        x = (pos[0] - self.area.x) / self.skala
        y = (pos[1] - self.area.y) / self.skala

        return (x, y)
