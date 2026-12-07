import pygame

from ui import tema
from ui.menu import Menu
from ui.hud import HUD
from ui.layar import Layar
from ui.levelup import LayarLevelUp
from ui.select_char import PilihKarakter
from karakter.karakter import Karakter
from enemies.enemy import Musuh
from senjata.pistol import Pistol
from senjata.boomerang import Boomerang
from senjata.sabit import Sabit
from senjata.pedang import Pedang
from skill.summon_skeleton import SummonSkeleton
from systems import audio, upgrade
from systems.assets import read_json, gambar_latar
from systems.spawn import Spawn
from systems.spawn_boss import SpawnBoss

class Game:
    def __init__(self):
        audio.pra_init()
        pygame.init()

        self.lebar = 1200
        self.tinggi = 675

        # Jendela bisa di-maximize; semua objek tetap digambar di kanvas ukuran tetap
        self.tampilan = Layar(self.lebar, self.tinggi, "Curiousity")
        self.layar = self.tampilan.kanvas

        self.time = pygame.time.Clock()
        self.font_info = pygame.font.Font(None, 28)
        self.run = True

        # Main Data
        self.data_char = read_json("data/characters.json")
        self.data_musuh= read_json("data/enemies.json")
        self.data_summon = read_json("data/summons.json")
        self.data_boss = read_json("data/bosses.json")
        self.data_upgrade = read_json("data/upgrades.json")

        self.select_char = "test"
        self.select_musuh = "slime"
        self.select_boss = "frogger"
        self.aim_mode = "auto"
        self.game_mode = "stage"

        self.hud = HUD(self.lebar)
        self.hud.pos_mouse = self.tampilan.pos_mouse

        # Layar pilih upgrade saat naik level (gambar kartu diatur di data/upgrades.json)
        self.levelup = LayarLevelUp(
            self.data_upgrade["pengaturan"],
            self.data_upgrade["upgrade"],
            self.lebar,
            self.tinggi,
        )

        audio.muat_semua()

        self.start_game()
        self.menu = Menu(
            select=["Start", "Settings", "Quit"]
        )
        self.menu_char = PilihKarakter(self.data_char)
        self.menu_mode = Menu(
            title="Pilih Mode",
            select=["Stage", "Endless"]
        )
        self.settings = Menu(
            title="Settings",
            select=["Auto","Manual","Back"],
        )
        self.menu_gameover = Menu(
            title="Game Over",
            select=["Try Again","Select Character", "Main Menu"],
        )
        self.menu_pause = Menu(
            title="Pause",
            select=["Continue", "Retry", "Main Menu"],
        )
        self.victory = Menu(
            title="Stage Clear!",
            select=["Try Again", "Select Character", "Main Menu"]
        )
        self.condition = "main_menu"

    def start_game(self):
        data = self.data_char[self.select_char]

        # spawn_musuh = [(150,150),(950,150),(600,650)]
        self.list_musuh = []

        ttl_musuh = 20 if self.game_mode == "stage" else None

        self.spawn = Spawn(
            daftar_musuh=self.data_musuh,
            jeda=1.5,
            limit_musuh=20,
            total=None,
        )

        # Boss muncul berdasarkan waktu main (jeda_muncul di data/bosses.json)
        self.spawn_boss = SpawnBoss(
            self.data_boss[self.select_boss],
            self.game_mode,
        )
        self.list_boss = []
        self.pesan_boss = 0

        self.player = Karakter(data, (self.lebar/2, self.tinggi/2))
        self.list_musuh = []

        data_weap = data["senjata"]
        sfx = data.get("sfx", {})

        if data_weap["tipe"] == "pistol":
            self.weap = Pistol(
                damage=self.player.atk,
                dur=self.player.aspd,
                range=data_weap["range"],
                speed=data_weap["rof"],
                sfx_swing=sfx.get("swing", audio.SFX_TEMBAK),
                sfx_hit=sfx.get("hit_musuh", audio.SFX_HIT_PELURU),
            )
        elif data_weap["tipe"] == "boomerang":
            self.weap = Boomerang(
                damage=self.player.atk,
                dur=self.player.aspd,
                range=data_weap["range"],
                speed=data_weap["rof"],
                sfx_swing=sfx.get("swing", audio.SFX_LEMPAR_BOOMERANG),
                sfx_hit=sfx.get("hit_musuh", audio.SFX_HIT_BOOMERANG),
            )
        elif data_weap["tipe"] == "sabit":
            self.weap = Sabit(
                damage=self.player.atk,
                dur=self.player.aspd,
                range=data_weap["range"],
                sudut=data_weap.get("sudut", 140),
                delay_hit=data_weap.get("delay_hit", 0.35),
                sfx_swing=data.get("sfx", {}).get("swing"),
                sfx_hit=data.get("sfx", {}).get("hit_musuh"),
            )
        elif data_weap["tipe"] == "pedang":
            self.weap = Pedang(
                damage=self.player.atk,
                dur=self.player.aspd,
                range=data_weap["range"],
                speed=data_weap["rof"],
                sfx_swing=sfx.get("swing", audio.SFX_AYUN_PEDANG),
                sfx_hit=sfx.get("hit_musuh", audio.SFX_HIT_PEDANG),
            )
        else:
            raise ValueError(
                f"Tipe Senjata belum ditambahkan: "
                f"{data_weap['tipe']}"
            )

        # Skill karakter (opsional)
        self.skill = None
        data_skill = data.get("skill")

        if data_skill:
            if data_skill["tipe"] == "summon_skeleton":
                self.skill = SummonSkeleton(
                    data_skill,
                    self.data_summon[data_skill["summon"]],
                    sfx_summon=data.get("sfx", {}).get("summon"),
                )
            else:
                raise ValueError(
                    f"Tipe Skill belum ditambahkan: "
                    f"{data_skill['tipe']}"
                )

        self.cam = self.player.pos - pygame.Vector2(self.lebar/2, self.tinggi/2)

        self.hud.set_char(self.player)
        self.xp = 0
        self.xp_limit = self.data_upgrade["pengaturan"].get("xp_awal", 20)
        self.level = 1

        # Upgrade yang sudah diambil pada run ini: {id_upgrade: level}
        self.level_upgrade = {}
        self.antrian_levelup = 0

        self.skor = 0
        self.timer = 0

        # Run baru (Start / Try Again / Retry): musik permainan diputar dari awal
        audio.ulang_bgm("awal")
        audio.ulang_bgm("puncak")

        self.stage = 1
        self.kill_stage = 0
        self.target_kill = 20
        self.max_stage = 1

    def read_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.run = False

            elif self.condition == "levelup":
                pilihan = self.levelup.input(event, self.tampilan.pos_mouse)

                if pilihan is not None:
                    self.pilih_upgrade(pilihan)

            elif event.type == pygame.KEYDOWN:
                self.bunyi_tombol(event.key)

                if self.condition == "main_menu":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu.slide(-1)

                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu.slide(1)

                    elif event.key == pygame.K_RETURN:
                        select = self.menu.active_select()
                        if select == "Start":
                            self.condition = "select_char"

                        elif select == "Settings":
                            self.settings.index=(
                                0 if self.aim_mode == "auto" else 1
                            )
                            self.condition = "settings"

                        elif select == "Quit":
                            self.run = False

                    elif event.key == pygame.K_ESCAPE:
                        self.run = False

                elif self.condition == "playing":
                    if event.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.menu_pause.index = 0
                        self.condition = "pause"

                elif self.condition == "select_char":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu_char.slide(-1)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_char.slide(1)
                    elif event.key == pygame.K_RETURN:
                        self.select_char = self.menu_char.active_select()
                        self.condition = "select_mode"
                    elif event.key == pygame.K_ESCAPE:
                        self.condition = "main_menu"

                elif self.condition == "select_mode":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu_mode.slide(-1)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_mode.slide(1)
                    elif event.key == pygame.K_RETURN:
                        select = self.menu_mode.active_select()
                        self.game_mode = (
                            "stage" if select == "Stage" else "endless"
                        )
                        self.start_game()
                        self.condition = "playing"
                    elif event.key == pygame.K_ESCAPE:
                        self.condition = "select_char"

                elif self.condition == "settings":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.settings.slide(-1)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.settings.slide(1)
                    elif event.key == pygame.K_RETURN:
                        select = self.settings.active_select()
                        if select == "Auto":
                            self.aim_mode = "auto"
                        elif select == "Manual":
                            self.aim_mode = "manual"
                        self.condition = "main_menu"
                    elif event.key == pygame.K_ESCAPE:
                        self.condition = "main_menu"

                elif self.condition == "gameover":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu_gameover.slide(-1)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_gameover.slide(1)
                    elif event.key == pygame.K_RETURN:
                        select = self.menu_gameover.active_select()
                        if select == "Try Again":
                            self.start_game()
                            self.condition = "playing"
                        elif select == "Select Character":
                            self.condition = "select_char"
                        elif select == "Main Menu":
                            self.condition = "main_menu"
                    elif event.key == pygame.K_ESCAPE:
                        self.condition = "main_menu"

                elif self.condition == "pause":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.menu_pause.slide(-1)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.menu_pause.slide(1)
                    elif event.key == pygame.K_RETURN:
                        select = self.menu_pause.active_select()
                        if select == "Continue":
                            self.condition = "playing"
                        elif select == "Retry":
                            self.start_game()
                            self.condition = "playing"
                        else:
                            self.condition = "main_menu"
                    elif event.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.condition = "playing"

                elif self.condition == "victory":
                    if event.key in (pygame.K_UP, pygame.K_w):
                        self.victory.slide(-1)
                    elif event.key in (pygame.K_DOWN, pygame.K_s):
                        self.victory.slide(1)
                    elif event.key == pygame.K_RETURN:
                        select = self.victory.active_select()

                        if select == "Try Again":
                            self.start_game()
                            self.condition = "playing"
                        elif select == "Select Character":
                            self.condition = "select_char"
                        else:
                            self.condition = "main_menu"

                    elif event.key in (pygame.K_ESCAPE, pygame.K_p):
                        self.condition = "main_menu"

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if(
                    self.condition == "playing"
                    and event.button == 1
                    and self.hud.pause_button.collidepoint(
                        self.tampilan.pos_mouse(event.pos)
                    )
                ):
                    audio.play(audio.SFX_MENU_KEMBALI)
                    self.menu_pause.index = 0
                    self.condition = "pause"

    def bunyi_tombol(self, tombol):
        # Dipanggil sebelum kondisi berubah, jadi self.condition masih layar tempat tombol ditekan
        if tombol == pygame.K_m:
            audio.toggle_mute()
            return

        if self.condition == "playing":
            if tombol in (pygame.K_ESCAPE, pygame.K_p):
                audio.play(audio.SFX_MENU_KEMBALI)
            return

        if self.condition in (
            "main_menu", "select_char", "select_mode",
            "settings", "gameover", "pause", "victory",
        ):
            if tombol == pygame.K_RETURN:
                audio.play(audio.SFX_MENU_PILIH)
            elif tombol == pygame.K_ESCAPE or (
                tombol == pygame.K_p and self.condition in ("pause", "victory")
            ):
                audio.play(audio.SFX_MENU_KEMBALI)

    def update(self, timer):
        if self.condition == "levelup":
            self.levelup.update(timer)
            return

        if self.condition != "playing":
            return

        if self.player.hp <= 0:
            self.menu_gameover.index = 0
            self.condition = "gameover"
            audio.play(audio.SFX_GAME_OVER)
            return

        self.timer += timer

        button = pygame.key.get_pressed()

        self.player.update(timer,button)
        self.player.update_regen(timer)

        new_musuh = self.spawn.update(
            timer,
            self.player,
            self.list_musuh,
            (self.lebar,self.tinggi),
        )

        self.list_musuh.extend(new_musuh)

        boss_baru = self.spawn_boss.update(
            timer,
            self.player,
            self.list_boss,
            (self.lebar,self.tinggi),
        )

        if boss_baru is not None:
            self.list_boss.append(boss_baru)
            self.pesan_boss = 3
            audio.play(audio.SFX_BOSS_MUNCUL)

        for musuh in self.list_musuh:
            # Musuh mengejar pemain, atau pasukan skill yang lebih dekat
            target = self.player

            if self.skill:
                target = self.skill.pilih_target(musuh, self.player)

            musuh.update(timer,target)
            musuh.serang(timer,target)

        ttl_hp_lama = sum(
            musuh.hp > 0
            for musuh in self.list_musuh
        )

        # Boss mengejar pemain atau skeleton terdekat; skill-nya bisa mengenai semuanya
        daftar_target = [self.player]

        if self.skill:
            daftar_target = self.skill.daftar_target(self.player)

        for boss in self.list_boss:
            target = self.player

            if self.skill:
                target = self.skill.pilih_target(boss, self.player)

            boss.daftar_target = daftar_target
            boss.update(timer, target)
            boss.serang(timer, target)

        # Senjata dan skill menyerang musuh biasa maupun boss
        sasaran = self.list_musuh + self.list_boss

        serang = self.weap.update(timer, self.player, sasaran, self.aim_mode)

        if serang:
            self.player.serang()

        # Skill dijalankan sebelum hitung kill agar kill dari pasukan ikut terhitung
        if self.skill:
            if self.skill.update(timer, self.player, sasaran):
                self.player.serang("skill")

        ttl_hp_baru = sum(
            musuh.hp > 0
            for musuh in self.list_musuh
        )

        jml_kill = ttl_hp_lama - ttl_hp_baru

        self.skor += jml_kill

        if jml_kill > 0:
            audio.play(audio.SFX_MUSUH_MATI)

        if self.game_mode == "stage":
            self.kill_stage += jml_kill

        # Boss dihitung kalah setelah animasi matinya selesai.
        # Stage selesai saat boss kalah, Endless lanjut dengan boss yang lebih kuat.
        for boss in self.list_boss:
            if not boss.selesai:
                continue

            self.skor += boss.skor
            self.tambah_xp(boss.xp)
            self.spawn_boss.catat_kalah()

            if self.game_mode == "stage":
                self.victory.index = 0
                self.condition = "victory"
                audio.play(audio.SFX_STAGE_CLEAR)

        self.list_boss = [
            boss
            for boss in self.list_boss
            if not boss.selesai
        ]

        self.pesan_boss = max(0, self.pesan_boss - timer)

        # XP dari musuh yang mati frame ini (langsung dihapus di bawah, jadi tiap musuh terhitung sekali)
        self.tambah_xp(sum(
            musuh.xp
            for musuh in self.list_musuh
            if musuh.hp <= 0
        ))

        # Hapus musuh yang sudah ded
        self.list_musuh = [
            musuh
            for musuh in self.list_musuh
            if musuh.hp > 0
        ]

        self.cam = self.player.pos - pygame.Vector2(self.lebar/2, self.tinggi/2)

        self.cek_levelup()

    def tambah_xp(self, jumlah):
        if jumlah <= 0:
            return

        cfg = self.data_upgrade["pengaturan"]
        self.xp += jumlah

        # Satu kill besar bisa melewati lebih dari satu level
        while self.xp >= self.xp_limit:
            self.xp -= self.xp_limit
            self.level += 1
            self.antrian_levelup += 1
            self.xp_limit = (
                round(self.xp_limit * cfg.get("xp_kali", 1.3))
                + cfg.get("xp_tambah", 10)
            )

    def cek_levelup(self):
        # Buka layar upgrade jika ada level yang belum dipilih upgrade-nya
        if (
            self.antrian_levelup <= 0
            or self.condition != "playing"
            or self.player.hp <= 0
        ):
            return

        cfg = self.data_upgrade["pengaturan"]
        pilihan = upgrade.pilih_kartu(
            self.data_upgrade["upgrade"],
            self.level_upgrade,
            cfg.get("jumlah_kartu", 3),
        )

        if not pilihan:
            # Semua upgrade sudah maksimal: ganti dengan sedikit pemulihan HP
            self.antrian_levelup = 0
            self.player.pulihkan(self.player.max_hp // 4)
            return

        # Level yang sedang dipilihkan upgrade-nya (bisa lebih rendah dari self.level jika antre)
        self.levelup.buka(
            pilihan,
            self.level - self.antrian_levelup + 1,
            self.level_upgrade,
        )
        self.condition = "levelup"
        audio.play(audio.SFX_LEVELUP)

    def pilih_upgrade(self, id_upgrade):
        data = self.data_upgrade["upgrade"][id_upgrade]

        upgrade.terapkan(data["efek"], self.player, self.weap)
        audio.play(audio.SFX_UPGRADE_PILIH)
        self.level_upgrade[id_upgrade] = self.level_upgrade.get(id_upgrade, 0) + 1
        self.antrian_levelup = max(0, self.antrian_levelup - 1)

        self.condition = "playing"
        self.cek_levelup()

    def gambar(self):
        if self.condition == "main_menu":
            self.menu.gambar(self.layar)
            self.tampilan.tampil()
            return

        if self.condition == "select_char":
            self.menu_char.gambar(self.layar)
            self.tampilan.tampil()
            return

        if self.condition == "select_mode":
            self.menu_mode.gambar(self.layar)
            self.tampilan.tampil()
            return

        if self.condition == "settings":
            self.settings.title = (f"Settings - Aim : {self.aim_mode.upper()}")
            self.settings.gambar(self.layar)
            self.tampilan.tampil()
            return

        if self.condition == "gameover":
            self.menu_gameover.gambar(self.layar)
            self.tampilan.tampil()
            return

        if self.condition == "pause":
            self.menu_pause.gambar(self.layar)
            self.tampilan.tampil()
            return

        if self.condition == "victory":
            self.victory.gambar(self.layar)
            self.tampilan.tampil()
            return

        # Gameplay (juga menjadi latar layar level up)
        self.gambar_dunia()

        if self.condition == "levelup":
            self.levelup.gambar(self.layar)

        self.tampilan.tampil()

    def gambar_dunia(self):
        # Latar arena: berganti saat boss muncul
        gambar_latar(
            self.layar,
            "assets/arena/boss.png" if self.list_boss else "assets/arena/battle.png",
            self.cam,
            tema.LATAR,
        )

        for musuh in self.list_musuh: musuh.gambar(self.layar, self.cam)
        for boss in self.list_boss: boss.gambar(self.layar, self.cam)
        if self.skill:
            self.skill.gambar(self.layar, self.cam)

        self.player.gambar(self.layar, self.cam)
        self.weap.gambar(self.layar, self.cam)

        stage = (self.stage if self.game_mode == "stage" else "-")

        self.hud.gambar(
            self.layar,
            self.player,
            self.xp,
            self.xp_limit,
            self.level,
            self.skor,
            self.timer,
            stage,
        )

        if self.list_boss:
            self.hud.gambar_boss(self.layar, self.list_boss[0])

        spawn_txt = self.font_info.render(
            f"Musuh saat ini : {len(self.list_musuh)}",
            True,
            tema.TEKS_REDUP
        )

        self.layar.blit(spawn_txt, (20,115))

        # Hitung mundur boss; Stage hanya punya satu boss
        if not self.list_boss and not (
            self.game_mode == "stage" and self.spawn_boss.sudah_muncul
        ):
            sisa = int(self.spawn_boss.timer) + 1
            label = "Boss muncul" if self.game_mode == "stage" else "Boss berikutnya"

            boss_txt = self.font_info.render(
                f"{label} : {sisa // 60:02d}:{sisa % 60:02d}",
                True,
                tema.TEKS_REDUP
            )

            self.layar.blit(boss_txt, (20,145))

        if self.game_mode == "endless":
            kalah_txt = self.font_info.render(
                f"Boss dikalahkan : {self.spawn_boss.dikalahkan}",
                True,
                tema.TEKS_REDUP
            )

            self.layar.blit(kalah_txt, (20,175))

        if self.pesan_boss > 0 and self.list_boss:
            boss = self.list_boss[0]
            pesan = self.font_info.render(
                f"BOSS {boss.nama.upper()} MUNCUL!",
                True,
                tema.DANGER
            )

            self.layar.blit(pesan, pesan.get_rect(center=(self.lebar//2, 170)))

        if self.player.hp <= 0:
            lose_txt = self.font_info.render(
                "Game Over",
                True,
                tema.DANGER
            )

            area = lose_txt.get_rect(center=(
                self.lebar//2,
                self.tinggi//2+70,
            ))

            self.layar.blit(lose_txt,area)

    def atur_bgm(self, timer):
        # Pilih musik sesuai situasi: menu -> sebelum_battle, bermain -> awal_battle,
        # ada boss -> puncak_battle (otomatis kembali ke awal_battle setelah boss hilang)
        if self.condition in ("main_menu", "select_char", "select_mode", "settings"):
            audio.bgm("sebelum")
        elif self.condition in ("playing", "pause", "levelup"):
            audio.bgm("puncak" if self.list_boss else "awal")
        else:
            # Game over / stage clear: musik memudar, diganti jingle
            audio.bgm(None)

        # Volume musik dikecilkan saat pause atau memilih upgrade
        audio.redam_bgm(self.condition in ("pause", "levelup"))
        audio.update_bgm(timer)

    def running(self):
        try:
            while self.run:
                timer = min(self.time.tick(60) / 1000, 0.05)

                self.read_input()

                if not self.run:
                    break

                self.update(timer)
                self.atur_bgm(timer)
                self.gambar()

        finally:
            pygame.quit()
