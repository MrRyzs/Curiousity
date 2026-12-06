import random

import pygame

from enemies.enemy import Musuh
from enemies.semburan import Semburan
from systems import audio
from systems.assets import area_frame

class Boss(Musuh):
    # Boss memakai pola Musuh (pos, hp, rad, terserang, serang sentuh) sehingga senjata dan
    # skeleton bisa menyerangnya lewat daftar sasaran yang sama dengan musuh biasa.
    #
    # state sama dengan nama animasinya:
    # "gerak" (idle/move) -> "hurt" / "tongue" / "spit" / "heal" -> kembali "gerak"
    # "mati" -> animasi hurt memudar, lalu selesai = True
    ANIM_ULANG = ("idle", "move")

    def __init__(self, data, posisi_awal, tingkat=0):
        data = self.skala_data(data, tingkat)
        super().__init__(data, posisi_awal)

        self.tingkat = tingkat
        self.skor = data.get("skor", 25)
        self.cfg_skill = data["skill"]
        self.jeda_hurt = data.get("jeda_hurt", 1.5)
        self.durasi_mati = data.get("durasi_mati", 1.0)

        self.state = "gerak"
        self.nm_animasi = "idle"
        self.selesai = False
        self.fade = 0

        self.timer_skill = random.uniform(*self.cfg_skill["jeda"])
        self.cd_heal = 0
        self.cd_hurt = 0
        self.sudah_hit = False
        self.sisa_heal = 0

        # Diisi Game tiap frame: pemain dan skeleton aktif yang bisa terkena skill boss
        self.daftar_target = []
        self.target_skill = None
        self.list_semburan = []

    @staticmethod
    def skala_data(data, tingkat):
        # Tiap boss yang sudah dikalahkan membuat boss berikutnya lebih kuat
        skala = data.get("skala_level", {})
        baru = dict(data)

        baru["max_hp"] = round(data["max_hp"] * (1 + skala.get("hp", 0) * tingkat))
        baru["atk"] = round(data["atk"] * (1 + skala.get("atk", 0) * tingkat))
        baru["spd"] = min(
            data["spd"] * (1 + skala.get("spd", 0) * tingkat),
            data["spd"] * skala.get("spd_maks", 1 + skala.get("spd", 0) * tingkat),
        )

        return baru

    def dur_animasi(self, nama):
        animasi = self.animasi[nama]["side"]
        return len(animasi["frames"]) / animasi["fps"]

    def ganti_animasi(self, nama):
        if nama != self.nm_animasi:
            self.nm_animasi = nama
            self.time_animasi = 0

    def mulai(self, nama):
        # Paksa animasi mulai dari frame pertama
        self.state = nama
        self.nm_animasi = nama
        self.time_animasi = 0
        self.sudah_hit = False

    def kembali_gerak(self):
        self.state = "gerak"
        self.ganti_animasi("idle")
        self.timer_skill = random.uniform(*self.cfg_skill["jeda"])

    def sasaran(self, target):
        hidup = [t for t in self.daftar_target if t.hp > 0]
        return hidup if hidup else [target]

    def terserang(self, dmg):
        if self.state == "mati":
            return

        self.hp = max(0, self.hp - dmg)

        if self.hp <= 0:
            self.state = "mati"
            self.mulai("hurt")
            self.state = "mati"
            self.fade = 0
            audio.play(audio.SFX_BOSS_MATI)
            self.list_semburan.clear()
            return

        # Animasi hurt hanya menyela saat berjalan, dengan jeda agar tidak terus tertahan
        if self.state == "gerak" and self.cd_hurt <= 0:
            self.mulai("hurt")
            audio.play(audio.SFX_BOSS_HURT)
            self.cd_hurt = self.jeda_hurt

    def update(self, timer, target):
        if self.state == "mati":
            self.time_animasi += timer
            self.fade += timer

            if self.fade >= self.durasi_mati:
                self.selesai = True

            return

        self.time_animasi += timer
        self.timer_skill = max(0, self.timer_skill - timer)
        self.cd_heal = max(0, self.cd_heal - timer)
        self.cd_hurt = max(0, self.cd_hurt - timer)

        self.update_semburan(timer, target)

        if self.state == "gerak":
            self.update_gerak(timer, target)
        elif self.state == "hurt":
            if self.time_animasi >= self.dur_animasi("hurt"):
                self.state = "gerak"
                self.ganti_animasi("idle")
        elif self.state == "tongue":
            self.update_lidah(target)
        elif self.state == "spit":
            self.update_spit(target)
        elif self.state == "heal":
            self.update_heal(timer)

    def update_gerak(self, timer, target):
        # Mengejar target seperti musuh biasa
        sel = target.pos - self.pos
        jar = sel.length()

        jar_stop = self.rad + target.rad
        moving = jar > jar_stop

        if moving:
            arah = sel.normalize()

            step = min(self.spd * timer, jar - jar_stop)
            self.pos += arah * step

        if sel.x > 0:
            self.hadap_kanan = True
        elif sel.x < 0:
            self.hadap_kanan = False

        self.ganti_animasi("move" if moving else "idle")

        if self.timer_skill <= 0:
            self.pilih_skill(target, jar)

    def lidah_kena(self, target):
        cfg = self.cfg_skill["tongue"]
        arah = 1 if self.hadap_kanan else -1

        dx = (target.pos.x - self.pos.x) * arah
        dy = abs(target.pos.y - (self.pos.y + cfg["offset_y"]))

        return (
            -target.rad <= dx <= cfg["jangkauan"] + target.rad
            and dy <= cfg["setengah_lebar"] + target.rad
        )

    def pilih_skill(self, target, jar):
        heal = self.cfg_skill["heal"]

        if self.hp < self.max_hp * heal["batas_hp"] and self.cd_heal <= 0:
            self.mulai("heal")
            audio.play(audio.SFX_BOSS_HEAL)
            self.sisa_heal = 0
            return

        bisa_lidah = self.lidah_kena(target)
        bisa_spit = jar <= self.cfg_skill["spit"]["range"]

        if bisa_lidah and (not bisa_spit or random.random() < 0.6):
            self.target_skill = target
            self.mulai("tongue")
            audio.play(audio.SFX_BOSS_LIDAH)
        elif bisa_spit:
            self.target_skill = target
            self.mulai("spit")
        else:
            # Target terlalu jauh: coba lagi sebentar lagi
            self.timer_skill = 0.5

    def update_lidah(self, target):
        cfg = self.cfg_skill["tongue"]

        if not self.sudah_hit and self.time_animasi >= cfg["delay_hit"]:
            self.sudah_hit = True
            damage = round(self.atk * cfg["damage"])

            for t in self.sasaran(target):
                if self.lidah_kena(t):
                    t.terserang(damage)

        if self.time_animasi >= self.dur_animasi("tongue"):
            self.kembali_gerak()

    def posisi_mulut(self):
        mulut = self.cfg_skill["spit"]["mulut"]
        arah = 1 if self.hadap_kanan else -1

        return self.pos + (arah * mulut[0], mulut[1])

    def update_spit(self, target):
        cfg = self.cfg_skill["spit"]

        if not self.sudah_hit and self.time_animasi >= cfg["delay"]:
            self.sudah_hit = True

            audio.play(audio.SFX_BOSS_SEMBURAN)
            asal = self.posisi_mulut()
            tujuan = self.target_skill if self.target_skill else target
            arah = tujuan.pos - asal

            if arah.length_squared() == 0:
                arah = pygame.Vector2(1 if self.hadap_kanan else -1, 0)

            jumlah = cfg["jumlah"]
            damage = round(self.atk * cfg["damage"])

            for i in range(jumlah):
                geser = (i - (jumlah - 1) / 2) * cfg["sudut"]

                self.list_semburan.append(Semburan(
                    asal,
                    arah.rotate(geser),
                    damage,
                    cfg["speed"],
                    cfg["range"],
                    cfg.get("rad", 9),
                ))

        if self.time_animasi >= self.dur_animasi("spit"):
            self.kembali_gerak()

    def update_heal(self, timer):
        cfg = self.cfg_skill["heal"]
        durasi = self.dur_animasi("heal")

        # Pulihkan HP bertahap selama animasi; sisa pecahan disimpan agar tidak hilang
        self.sisa_heal += self.max_hp * cfg["persen"] * timer / durasi
        tambah = int(self.sisa_heal)
        self.sisa_heal -= tambah
        self.hp = min(self.max_hp, self.hp + tambah)

        if self.time_animasi >= durasi:
            self.cd_heal = cfg["cooldown"]
            self.kembali_gerak()

    def update_semburan(self, timer, target):
        sisa = []

        for semburan in self.list_semburan:
            semburan.update(timer)

            kena = False

            for t in self.sasaran(target):
                if semburan.hit(t):
                    t.terserang(semburan.damage)
                    kena = True
                    break

            if not kena and semburan.jarak > 0:
                sisa.append(semburan)

        self.list_semburan = sisa

    def gambar(self, layar, cam):
        for semburan in self.list_semburan:
            semburan.gambar(layar, cam)

        if self.selesai:
            return

        animasi = self.animasi[self.nm_animasi]["side"]
        list_frame = animasi["frames"]
        index = int(self.time_animasi * animasi["fps"])

        if self.state == "mati":
            index = 1
        elif self.nm_animasi in self.ANIM_ULANG:
            index %= len(list_frame)
        else:
            index = min(index, len(list_frame) - 1)

        gambar = list_frame[index]

        arah_kanan = (self.sprite.get("side_faces", "right") == "right")
        flip = self.hadap_kanan != arah_kanan

        if flip:
            gambar = pygame.transform.flip(gambar, True, False)

        if self.state == "mati":
            alpha = round(255 * max(0, 1 - self.fade / self.durasi_mati))
            gambar = gambar.copy()
            gambar.fill((255, 255, 255, alpha), special_flags=pygame.BLEND_RGBA_MULT)

        posisi_layar = self.pos - cam

        # Anchor boleh berbeda per animasi karena lebar frame idle berbeda
        info = {
            "anchor": animasi.get("anchor") or self.sprite.get("anchor"),
            "scale": self.sprite.get("scale", 2),
        }
        area = area_frame(gambar, info, posisi_layar, flip)

        if area.colliderect(layar.get_rect()):
            self.gambar_peringatan(layar, posisi_layar)
            layar.blit(gambar, area)

    def gambar_peringatan(self, layar, posisi_layar):
        # Tanda area lidah sebelum mengenai target agar pemain sempat menghindar
        if self.state != "tongue" or self.sudah_hit:
            return

        cfg = self.cfg_skill["tongue"]
        arah = 1 if self.hadap_kanan else -1
        lebar = cfg["jangkauan"]
        tinggi = cfg["setengah_lebar"] * 2

        permukaan = pygame.Surface((lebar, tinggi), pygame.SRCALPHA)
        permukaan.fill((255, 91, 115, 70))

        area = permukaan.get_rect()
        area.centery = round(posisi_layar.y + cfg["offset_y"])

        if arah > 0:
            area.left = round(posisi_layar.x)
        else:
            area.right = round(posisi_layar.x)

        layar.blit(permukaan, area)
