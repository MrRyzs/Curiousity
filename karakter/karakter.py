import pygame
from systems import audio
from systems.assets import load_animasi, area_frame

class Karakter:
    # Animasi yang diputar satu kali lalu kembali ke idle/walk
    ANIM_SEKALI = ("attack", "skill")

    def __init__(self,data,posisi_awal):
        # Data Player
        self.nama = data["name"]
        self.pos = pygame.Vector2(posisi_awal)

        self.max_hp = data["max_hp"]
        self.hp = self.max_hp

        self.spd = data["spd"]
        self.rad = data["rad"]
        self.atk = data["atk"]
        self.aspd = data["aspd"]

        # Pemulihan HP per detik (dari upgrade). Sisa pecahan disimpan agar HP tetap bulat
        self.regen = 0
        self._sisa_regen = 0.0

        # Setting arah movement
        self.hadap_ke = pygame.Vector2(1,0)
        self.hadap_kanan = True

        # Sound effect: kena_hit dipakai semua karakter, sisanya opsional per karakter
        self.sfx = data.get("sfx", {})

        # Animasi
        self.sprite = data["sprite"]
        self.animasi = load_animasi(self.sprite)

        self.nm_animasi = "idle"
        self.time_animasi = 0

    def update(self, timer, button):
        arah = pygame.Vector2(
            int(button[pygame.K_d] or button[pygame.K_RIGHT])
            - int(button[pygame.K_a] or button[pygame.K_LEFT]),
            int(button[pygame.K_s] or button[pygame.K_DOWN])
            - int(button[pygame.K_w] or button[pygame.K_UP])
        )

        moving = arah.length_squared() > 0

        if moving:
            arah = arah.normalize()
            self.hadap_ke = arah.copy()

            # Saat animasi serang/skill berjalan, arah hadap dikunci agar
            # animasi tetap sinkron dengan area serangan (yang arahnya sudah terkunci)
            if not self.hadap_terkunci():
                if arah.x > 0:
                    self.hadap_kanan = True
                if arah.x < 0:
                    self.hadap_kanan = False

        self.pos += arah * self.spd * timer

        # Logic Animasi, saat ini masih temporary
        self.time_animasi += timer
        
        if self.nm_animasi in self.ANIM_SEKALI:
            animasi = self.animasi[self.nm_animasi]["side"]
            
            dur = (len(animasi["frames"]) / animasi["fps"])

            if self.time_animasi < dur:
                return
            
        kondisi = "walk" if moving else "idle"

        if kondisi != self.nm_animasi:
            self.nm_animasi = kondisi
            self.time_animasi = 0

    def hadap_terkunci(self):
        # True selama animasi sekali-putar (attack/skill) belum selesai
        if self.nm_animasi not in self.ANIM_SEKALI:
            return False

        animasi = self.animasi[self.nm_animasi]["side"]
        dur = len(animasi["frames"]) / animasi["fps"]

        return self.time_animasi < dur

    def gambar(self, layar, cam):
        animasi = self.animasi[self.nm_animasi]["side"]
        list_frame = animasi["frames"]

        index = int(self.time_animasi * animasi["fps"]) 

        if self.nm_animasi in self.ANIM_SEKALI:
            index=min(index, len(list_frame) - 1)
        else:
            index %= len(list_frame)

        gambar = list_frame[index]
        arah_kanan = (self.sprite.get("side_faces", "right") == "right")
        
        if self.hadap_kanan != arah_kanan:
            gambar = pygame.transform.flip(gambar,True,False)

        posisi_layar = self.pos - cam

        area = area_frame(
            gambar,
            self.sprite,
            posisi_layar,
            self.hadap_kanan != arah_kanan
        )

        if area.colliderect(layar.get_rect()):
            layar.blit(gambar, area)

    def terserang(self, dmg):
        if self.hp > 0 and dmg > 0:
            audio.play(self.sfx.get("kena_hit", audio.SFX_KENA_HIT))

        self.hp = max(0, self.hp - dmg)

    def serang(self, nama="attack"):
        # nama = "attack" (serangan senjata) atau "skill" (jika sprite punya animasinya)
        if self.hp <= 0 or nama not in self.animasi:
            return

        self.nm_animasi = nama
        self.time_animasi = 0

    def sedang(self, nama):
        return self.nm_animasi == nama

    def pulihkan(self, jumlah):
        if self.hp > 0:
            self.hp = min(self.max_hp, self.hp + int(jumlah))

    def update_regen(self, timer):
        if self.regen <= 0 or self.hp <= 0:
            return

        self._sisa_regen += self.regen * timer
        utuh = int(self._sisa_regen)

        if utuh > 0:
            self._sisa_regen -= utuh
            self.pulihkan(utuh)
