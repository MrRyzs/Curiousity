import math
import pygame

from systems import audio

class Sabit:
    # Serangan area jarak dekat berbentuk kipas (sektor lingkaran) di depan pemain.
    # Damage diberikan sekali per ayunan, setelah jeda delay_hit supaya pas dengan
    # frame ayunan pada animasi attack.
    def __init__(self, damage, dur, range=120, sudut=140, delay_hit=0.35,
                 sfx_swing=None, sfx_hit=None):
        self.damage = damage
        self.dur = dur
        self.range = range
        self.sudut = sudut
        self.delay_hit = delay_hit
        self.sfx_swing = sfx_swing
        self.sfx_hit = sfx_hit

        self.timer = 0
        self.tunggu_hit = None
        self.arah = pygame.Vector2(1, 0)

        # Efek kipas tipis yang menandai area serang sungguhan
        self.efek_dur = 0.15
        self.efek = 0
        self.efek_pos = pygame.Vector2()

    def kena_kipas(self, player, musuh, arah):
        selisih = musuh.pos - player.pos
        jarak = selisih.length()

        if jarak > self.range + musuh.rad:
            return False

        # Musuh yang menempel di badan pemain selalu kena
        if jarak <= player.rad + musuh.rad:
            return True

        selisih_sudut = abs(arah.angle_to(selisih))

        if selisih_sudut > 180:
            selisih_sudut = 360 - selisih_sudut

        # Toleransi sudut agar ukuran badan musuh ikut dihitung
        toleransi = math.degrees(math.asin(min(1, musuh.rad / jarak)))

        return selisih_sudut <= self.sudut / 2 + toleransi

    def update(self, timer, player, list_musuh, mode):
        self.timer = max(0, self.timer - timer)
        self.efek = max(0, self.efek - timer)

        # Ayunan yang sedang berjalan: tunggu frame ayunan, lalu beri damage
        if self.tunggu_hit is not None:
            self.tunggu_hit -= timer

            if self.tunggu_hit <= 0:
                self.tunggu_hit = None
                self.efek = self.efek_dur
                self.efek_pos = player.pos.copy()

                kena = False

                for musuh in list_musuh:
                    if musuh.hp > 0 and self.kena_kipas(player, musuh, self.arah):
                        musuh.terserang(self.damage)
                        kena = True

                # Satu suara per ayunan, tidak peduli berapa musuh yang kena
                if kena:
                    audio.play(self.sfx_hit)

            return False

        if player.hp <= 0 or self.timer > 0:
            return False

        # Jangan menyayun saat pemain sedang menjalankan animasi skill
        if player.sedang("skill"):
            return False

        if mode == "auto":
            target = None
            terdekat = float("inf")

            for musuh in list_musuh:
                if musuh.hp <= 0:
                    continue

                jarak = player.pos.distance_to(musuh.pos)

                if jarak <= self.range + musuh.rad and jarak < terdekat:
                    target = musuh
                    terdekat = jarak

            if target is None:
                return False

            arah = target.pos - player.pos
        else:
            arah = player.hadap_ke.copy()

        if arah.length_squared() == 0:
            arah = pygame.Vector2(1 if player.hadap_kanan else -1, 0)

        self.arah = arah.normalize()

        # Sprite hanya punya arah kiri/kanan, jadi hadapkan pemain ke sisi serangan
        if self.arah.x > 0.01:
            player.hadap_kanan = True
        elif self.arah.x < -0.01:
            player.hadap_kanan = False

        self.tunggu_hit = self.delay_hit
        self.timer = self.dur

        # Suara ayunan dimulai bersama animasi; desisnya jatuh dekat frame pukul
        audio.play(self.sfx_swing)

        return True

    def gambar(self, layar, cam):
        if self.efek <= 0:
            return

        ukuran = round(self.range * 2)
        permukaan = pygame.Surface((ukuran, ukuran), pygame.SRCALPHA)
        pusat = pygame.Vector2(self.range, self.range)

        sudut_tengah = math.atan2(self.arah.y, self.arah.x)
        setengah = math.radians(self.sudut / 2)

        titik = [(pusat.x, pusat.y)]
        langkah = 12

        for i in range(langkah + 1):
            a = sudut_tengah - setengah + (2 * setengah) * i / langkah
            titik.append((
                pusat.x + math.cos(a) * self.range,
                pusat.y + math.sin(a) * self.range,
            ))

        alpha = round(90 * (self.efek / self.efek_dur))
        pygame.draw.polygon(permukaan, (235, 245, 235, alpha), titik)

        posisi = self.efek_pos - cam
        layar.blit(permukaan, permukaan.get_rect(
            center=(round(posisi.x), round(posisi.y))
        ))
