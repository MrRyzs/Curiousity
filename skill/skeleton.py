import pygame

from systems import audio
from systems.assets import area_frame

class Skeleton:
    # Pasukan sementara milik Jack. Punya hp, pos, rad, dan terserang() seperti Karakter,
    # sehingga Musuh bisa menjadikannya target lewat Musuh.update() dan Musuh.serang().
    #
    # state: "spawn" -> "aktif" -> "mati" (hp habis) atau "unsummon" (waktu habis) -> selesai
    def __init__(self, data, posisi_awal, animasi, durasi):
        self.nama = data["name"]
        self.pos = pygame.Vector2(posisi_awal)

        self.max_hp = data["max_hp"]
        self.hp = self.max_hp

        self.spd = data["spd"]
        self.rad = data["rad"]
        self.atk = data["atk"]
        self.aspd = data["aspd"]
        self.jangkauan = data.get("jangkauan", 30)
        self.pandang = data.get("pandang", 450)
        self.jarak_ikut = data.get("jarak_ikut", 90)

        self.timer_atk = 0
        self.umur = durasi

        self.sprite = data["sprite"]
        self.animasi = animasi
        self.hadap_kanan = True

        self.state = "spawn"
        self.selesai = False
        self.nm_animasi = "spawn"
        self.time_animasi = 0

    @property
    def aktif(self):
        return self.state == "aktif"

    def dur_animasi(self, nama):
        animasi = self.animasi[nama]["side"]
        return len(animasi["frames"]) / animasi["fps"]

    def ganti_animasi(self, nama):
        if nama != self.nm_animasi:
            self.nm_animasi = nama
            self.time_animasi = 0

    def terserang(self, dmg):
        if not self.aktif:
            return

        self.hp = max(0, self.hp - dmg)

        if self.hp <= 0:
            self.state = "mati"
            self.ganti_animasi("death")

    def cari_target(self, list_musuh):
        target = None
        terdekat = self.pandang

        for musuh in list_musuh:
            if musuh.hp <= 0:
                continue

            jarak = self.pos.distance_to(musuh.pos)

            if jarak < terdekat:
                target = musuh
                terdekat = jarak

        return target

    def gerak_ke(self, tujuan, timer, jarak_henti):
        selisih = tujuan - self.pos
        jarak = selisih.length()

        if jarak <= jarak_henti or jarak == 0:
            return False

        step = min(self.spd * timer, jarak - jarak_henti)
        self.pos += (selisih / jarak) * step

        if selisih.x > 0:
            self.hadap_kanan = True
        elif selisih.x < 0:
            self.hadap_kanan = False

        return True

    def update(self, timer, list_musuh, player):
        self.time_animasi += timer

        if self.state == "spawn":
            if self.time_animasi >= self.dur_animasi("spawn"):
                self.state = "aktif"
                self.ganti_animasi("idle")
            return

        if self.state in ("mati", "unsummon"):
            if self.time_animasi >= self.dur_animasi(self.nm_animasi):
                self.selesai = True
            return

        # Kondisi aktif
        self.umur -= timer
        self.timer_atk = max(0, self.timer_atk - timer)

        if self.umur <= 0:
            self.state = "unsummon"
            self.ganti_animasi("unsummon")
            return

        # Selama animasi serangan, skeleton berdiri di tempat
        if self.nm_animasi == "attack":
            if self.time_animasi < self.dur_animasi("attack"):
                return

        target = self.cari_target(list_musuh)
        moving = False

        if target is not None:
            jarak_serang = self.rad + target.rad + self.jangkauan
            jarak = self.pos.distance_to(target.pos)

            if jarak <= jarak_serang and self.timer_atk <= 0:
                target.terserang(self.atk)
                audio.play(audio.SFX_SKELETON_SERANG)
                self.timer_atk = self.aspd
                self.hadap_kanan = target.pos.x >= self.pos.x
                self.ganti_animasi("attack")
                self.time_animasi = 0
                return

            moving = self.gerak_ke(
                target.pos,
                timer,
                self.rad + target.rad + self.jangkauan * 0.6
            )
        else:
            # Tidak ada musuh: tetap dekat pemain
            moving = self.gerak_ke(player.pos, timer, self.jarak_ikut)

        self.ganti_animasi("walk" if moving else "idle")

    def gambar(self, layar, cam):
        animasi = self.animasi[self.nm_animasi]["side"]
        list_frame = animasi["frames"]
        index = int(self.time_animasi * animasi["fps"])

        if self.nm_animasi in ("spawn", "unsummon", "death", "attack"):
            index = min(index, len(list_frame) - 1)
        else:
            index %= len(list_frame)

        gambar = list_frame[index]

        arah_kanan = (self.sprite.get("side_faces", "right") == "right")
        flip = self.hadap_kanan != arah_kanan

        if flip:
            gambar = pygame.transform.flip(gambar, True, False)

        posisi_layar = self.pos - cam
        area = area_frame(gambar, self.sprite, posisi_layar, flip)

        if not area.colliderect(layar.get_rect()):
            return

        layar.blit(gambar, area)

        # Bar hp kecil di atas kepala saat aktif
        if self.aktif:
            lebar = 36
            x = round(posisi_layar.x - lebar / 2)
            y = round(posisi_layar.y - self.rad - 38)
            pygame.draw.rect(layar, (40, 40, 52), (x, y, lebar, 5))
            isi = round(lebar * self.hp / self.max_hp)
            pygame.draw.rect(layar, (120, 220, 120), (x, y, isi, 5))
