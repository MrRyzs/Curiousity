import math
import pygame
from systems import audio
from systems.assets import load_frame


class Pedang:
    def __init__(self, damage, dur, range=90, speed=450, sfx_swing=None, sfx_hit=None):
        self.sfx_swing = sfx_swing
        self.sfx_hit = sfx_hit
        self.damage = damage
        self.dur = dur
        self.range = range
        # rof dibaca sebagai kecepatan sapuan mata pedang, derajat per detik
        self.speed = speed

        self.timer = 0
        self.pos = pygame.Vector2()
        self.ayunan = None
        self.lebar = math.radians(100)
        self.lifesteal = 0.1
        # Pecahan hasil lifesteal disimpan di sini; HP pemain hanya bertambah dengan bilangan bulat
        self._sisa_lifesteal = 0.0

        self.animation = load_frame(
            "assets/sword_slash.png",
            (550, 400),
            row=0,
            jum=5,
            skala=5
        )
        self.fps_animasi = 16
        self.time_animasi = 0.0

    def update(self, timer, player, list_musuh, mode):
        self.timer = max(0, self.timer - timer)
        self.pos = pygame.Vector2(player.pos)

        if self.ayunan is not None and self.ayunan["waktu"] >= self.ayunan["durasi"]:
            self.ayunan = None

        mulai = False

        if player.hp > 0 and self.timer <= 0 and self.ayunan is None:
            arah = self._arah(player, list_musuh, mode)

            if arah is not None:
                sudut = math.atan2(arah.y, arah.x)
                laju = math.radians(max(self.speed, 1))

                self.ayunan = {
                    "sudut_awal": sudut - self.lebar / 2,
                    "sudut_arah": sudut,
                    "durasi": self.lebar / laju,
                    "waktu": 0,
                    "kena": set(),
                }

                self.time_animasi = 0.0
                self.timer = self.dur
                mulai = True
                audio.play(self.sfx_swing)

        if self.ayunan is not None:
            self.time_animasi += timer
            self._sapu(timer, player, list_musuh)

        if mulai:
            return True

    def gambar(self, layar, cam):
        if self.ayunan is None:
            return

        ayunan = self.ayunan

        if ayunan["durasi"] <= 0:
            return

    # Progress ayunan
        progress = min(
            1.0,
            ayunan["waktu"] / ayunan["durasi"]
        )

    # Ambil index frame berdasarkan FPS
        index_frame = int(
            self.time_animasi * self.fps_animasi
        )

        index_frame = min(
            index_frame,
            len(self.animation) - 1
        )

    # Ambil frame animasi slash
        frame = self.animation[index_frame]

    # Resize efek slash agar sesuai ukuran karakter
        ukuran = (180, 130)

        frame = pygame.transform.smoothscale(
            frame,
            ukuran
        )

    # Rotasi mengikuti arah serangan
        sudut = ayunan["sudut_arah"]

        frame_rotasi = pygame.transform.rotate(
            frame,
            -math.degrees(sudut)
        )

    # Posisi efek mengikuti player dan kamera
        pusat = self.pos - cam

        rect = frame_rotasi.get_rect(
            center=(
                int(pusat.x),
                int(pusat.y)
            )
        )

    # Transparansi efek di akhir animasi
        alpha = int(255 * (1 - progress * 0.3))
        frame_rotasi.set_alpha(alpha)

    # Render efek slash
        layar.blit(
            frame_rotasi,
            rect
        )

    def _arah(self, player, list_musuh, mode):
        if mode == "auto":
            target = None
            closest_musuh = float("inf")

            for musuh in list_musuh:
                if musuh.hp <= 0:
                    continue

                diff = player.pos.distance_to(musuh.pos)

                if diff <= self.range + musuh.rad and diff < closest_musuh:
                    target = musuh
                    closest_musuh = diff

            if target is None:
                return None

            arah = target.pos - player.pos
        else:
            arah = player.hadap_ke.copy()

        if arah.length_squared() == 0:
            return None

        return arah

    def _sapu(self, timer, player, list_musuh):
        ayunan = self.ayunan
        sebelum = ayunan["waktu"] / ayunan["durasi"]
        ayunan["waktu"] = min(ayunan["durasi"], ayunan["waktu"] + timer)
        sesudah = ayunan["waktu"] / ayunan["durasi"]

        batas_awal = self.lebar * sebelum
        batas_akhir = self.lebar * sesudah

        for musuh in list_musuh:
            if musuh.hp <= 0 or id(musuh) in ayunan["kena"]:
                continue

            sel = musuh.pos - player.pos
            jar = sel.length()

            if jar == 0 or jar > self.range + musuh.rad:
                continue

            sudut = math.atan2(sel.y, sel.x)
            delta = (sudut - ayunan["sudut_awal"]) % math.tau

            if delta <= self.lebar and batas_awal <= delta <= batas_akhir:

                hp_sebelum = musuh.hp

                musuh.terserang(self.damage)

    # Hitung damage aktual
                damage_aktual = max(0, hp_sebelum - musuh.hp)

    # Lifesteal
                self._sisa_lifesteal += damage_aktual * self.lifesteal
                heal = int(self._sisa_lifesteal)
                self._sisa_lifesteal -= heal

                if heal > 0:
                    player.pulihkan(heal)

                ayunan["kena"].add(id(musuh))

                # Satu suara per kena; jeda di audio.play mencegah menumpuk saat banyak musuh
                audio.play(self.sfx_hit)
