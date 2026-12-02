import random

from enemies.boss import Boss

class SpawnBoss:
    # Mengatur kemunculan boss berdasarkan waktu main.
    # Stage: satu boss muncul setelah jeda. Endless: boss muncul terus tiap jeda,
    # dan setiap boss yang sudah dikalahkan membuat boss berikutnya lebih kuat.
    def __init__(self, data_boss, mode="stage"):
        self.data_boss = data_boss
        self.mode = mode
        self.jeda = data_boss.get("jeda_muncul", 300)

        self.timer = self.jeda
        self.sudah_muncul = False
        self.dikalahkan = 0

    def pos_spawn(self, posisi_player, ukuran_layar):
        lebar, tinggi = ukuran_layar

        kiri = posisi_player.x - lebar/2
        kanan= posisi_player.x + lebar/2
        atas = posisi_player.y - tinggi/2
        bawah= posisi_player.y + tinggi/2

        add_pos = random.uniform(200, 260)
        sisi = random.choice(["kiri", "kanan", "bawah", "atas"])
        if sisi == "kiri":
            return(kiri - add_pos, random.uniform(atas,bawah))
        if sisi == "kanan":
            return(kanan + add_pos, random.uniform(atas,bawah))
        if sisi == "atas":
            return(random.uniform(kiri,kanan), atas - add_pos)
        return(random.uniform(kiri,kanan), bawah + add_pos)

    def update(self, timer, player, list_boss, ukuran_layar):
        # Return boss baru, atau None jika belum waktunya
        self.timer = max(0, self.timer - timer)

        if self.mode == "stage" and self.sudah_muncul:
            return None

        if self.timer > 0:
            return None

        # Satu boss pada satu waktu: tunggu boss sebelumnya selesai
        if list_boss:
            return None

        pos = self.pos_spawn(
            player.pos,
            ukuran_layar
        )

        self.sudah_muncul = True
        self.timer = self.jeda

        return Boss(self.data_boss, pos, self.dikalahkan)

    def catat_kalah(self):
        self.dikalahkan += 1
