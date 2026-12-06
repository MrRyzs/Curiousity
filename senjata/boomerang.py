import pygame
from systems import audio
from systems.assets import load_frame

class Boomerang:
    def __init__(self, damage, dur, range, speed, sfx_swing=None, sfx_hit=None):
        self.sfx_swing = sfx_swing
        self.sfx_hit = sfx_hit
        self.damage = damage
        self.dur = dur
        self.range = range
        self.speed = speed
        self.rad = 9

        self.timer = 0
        self.pos = None
        self.arah = pygame.Vector2(1, 0)
        self.sisa_jarak = 0
        self.kembali = False
        self.hit = set()

        self.animation = load_frame(
            "assets/senjata/boomerang.png",
            (32,32),
            row=0,
            jum=8,
            skala=2,
        )
        self.fps_animasi = 16
        self.time_animasi = 0.0

    def update(self, timer, player, list_musuh, mode):
        self.timer = max(0, self.timer - timer)

        # Logic Serangan Boomerang
        if self.pos is not None:
            self.time_animasi += timer
            langkah = self.speed * timer
            tangkap = False

            if self.kembali:
                # Tujuan mengikuti Posisi Char
                selisih = player.pos - self.pos
                jarak = selisih.length()

                if jarak <= langkah:
                    self.pos = player.pos.copy()
                    self.time_animasi
                    tangkap = True
                else:
                    self.pos += (selisih/jarak) * langkah

            else:
                langkah = min(langkah, self.sisa_jarak)
                self.pos += self.arah*langkah
                self.sisa_jarak -= langkah

            for musuh in list_musuh:
                if musuh.hp <= 0 or musuh in self.hit:
                    continue
                if self.pos.distance_to(musuh.pos) <= self.rad + musuh.rad:
                    musuh.terserang(self.damage)
                    self.hit.add(musuh)
                    audio.play(self.sfx_hit)

            if tangkap:
                self.pos = None
                self.hit.clear()
            elif not self.kembali and self.sisa_jarak <= 0:
                self.kembali = True
                self.hit.clear()

            return False

        if player.hp <= 0 or self.timer > 0 :
            return False

        arah = player.hadap_ke.copy()

        if mode == "auto":
            target = [
                musuh for musuh in list_musuh
                if musuh.hp > 0
                and player.pos.distance_to(musuh.pos) <= self.range
            ]

            if not target:
                return False

            target = min(target, key=lambda musuh: player.pos.distance_to(musuh.pos))
            selisih = target.pos - player.pos
            if selisih.length_squared() > 0:
                arah = selisih

        self.pos = player.pos.copy()
        self.arah = arah.normalize()
        self.sisa_jarak = self.range
        self.kembali = False
        self.hit.clear()
        self.timer = self.dur
        audio.play(self.sfx_swing)

        return True

    def gambar(self, layar, cam):
        if self.pos is None:
            return

        index = int(self.time_animasi * self.fps_animasi) % len(self.animation)
        gambar = self.animation[index]

        pos_layer = self.pos - cam
        area = gambar.get_rect(
            center=(round(pos_layer.x), round(pos_layer.y))
        )

        layar.blit(gambar, area)