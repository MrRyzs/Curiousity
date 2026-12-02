import random

from skill.skeleton import Skeleton
from systems import audio
from systems.assets import load_animasi

class SummonSkeleton:
    # Skill Jack: memanggil skeleton setiap beberapa detik.
    # Skeleton hilang jika hp habis atau durasi hidupnya selesai.
    def __init__(self, data_skill, data_summon, sfx_summon=None):
        self.sfx_summon = sfx_summon
        self.data_summon = data_summon
        self.cooldown = data_skill.get("cooldown", [4, 5])
        self.durasi = data_skill.get("durasi", 8)
        self.max_aktif = data_skill.get("max_aktif", 3)
        self.delay = data_skill.get("delay", 0.5)
        self.jarak_muncul = data_skill.get("jarak_muncul", 100)
        self.offset_y = data_skill.get("offset_y", 18)

        # Animasi dimuat sekali lalu dipakai bersama semua skeleton
        self.animasi = load_animasi(data_summon["sprite"])

        # Unsummon = animasi spawn diputar terbalik
        spawn = self.animasi["spawn"]["side"]
        self.animasi["unsummon"] = {
            "side": {
                "frames": spawn["frames"][::-1],
                "fps": spawn["fps"]
            }
        }

        self.timer = random.uniform(*self.cooldown)
        self.tunggu_spawn = None
        self.list_skeleton = []

    def jumlah_aktif(self):
        return sum(1 for s in self.list_skeleton if s.state in ("spawn", "aktif"))

    def pilih_target(self, musuh, player):
        # Target terdekat bagi musuh: pemain atau skeleton yang sudah aktif
        target = player
        terdekat = musuh.pos.distance_to(player.pos)

        for skel in self.list_skeleton:
            if not skel.aktif:
                continue

            jarak = musuh.pos.distance_to(skel.pos)

            if jarak < terdekat:
                target = skel
                terdekat = jarak

        return target

    def daftar_target(self, player):
        # Pemain dan skeleton aktif; dipakai skill boss yang mengenai area
        return [player] + [s for s in self.list_skeleton if s.aktif]

    def spawn(self, player):
        arah = 1 if player.hadap_kanan else -1
        posisi = player.pos + (arah * self.jarak_muncul, self.offset_y)

        self.list_skeleton.append(Skeleton(
            self.data_summon,
            posisi,
            self.animasi,
            self.durasi,
        ))

    def update(self, timer, player, list_musuh):
        # Return True saat pemain perlu memainkan animasi skill
        for skel in self.list_skeleton:
            skel.update(timer, list_musuh, player)

        self.list_skeleton = [s for s in self.list_skeleton if not s.selesai]

        if player.hp <= 0:
            return False

        self.timer = max(0, self.timer - timer)

        if self.tunggu_spawn is not None:
            self.tunggu_spawn -= timer

            if self.tunggu_spawn <= 0:
                self.tunggu_spawn = None
                self.spawn(player)

            return False

        if self.timer > 0 or self.jumlah_aktif() >= self.max_aktif:
            return False

        # Tunggu ayunan sabit selesai agar animasinya tidak terpotong
        if player.sedang("attack"):
            return False

        # Cooldown dihitung dari awal cast, jadi jeda antar summon 4-5 detik
        self.timer = random.uniform(*self.cooldown)
        self.tunggu_spawn = self.delay
        audio.play(self.sfx_summon)
        return True

    def gambar(self, layar, cam):
        for skel in self.list_skeleton:
            skel.gambar(layar, cam)
