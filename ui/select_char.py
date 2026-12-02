import pygame
from ui.menu import Menu
from ui import tema
from systems.assets import load_frame

class PilihKarakter(Menu):
    def __init__(self, data_char):
        self.data_char = data_char

        self.list_id = [
            char_id
            for char_id, data in data_char.items()
            if isinstance(data.get("sprite"), dict)
            and "senjata" in data
        ]

        if not self.list_id:
            raise ValueError(
                "Belum ada konfigurasi"
                "Char dan Senjata"
            )

        list_name = [
            data_char[char_id]["name"]
            for char_id in self.list_id
        ]

        super().__init__(
            title="Select Karakter",
            select=list_name,
        )

        self.prev_frame = {}
        self.prev_id = None
        self.prev_start = 0
        self.offset_y = 120

    def active_select(self):
        return self.list_id[self.index]

    def preview_char(self, layar, char_id):
        sprite = self.data_char[char_id]["sprite"]
        idle = sprite["animations"]["idle"]["side"]

        if char_id not in self.prev_frame:
            self.prev_frame[char_id] = load_frame(
                sprite["file"],
                sprite["frame_size"],
                idle["row"],
                idle["count"],
                skala=sprite.get("preview_scale", 3),
                col=idle.get("col", 0)
            )

        now = pygame.time.get_ticks()

        if char_id != self.prev_id:
            self.prev_id = char_id
            self.prev_start = now

        dtk = (now - self.prev_start) / 1000
        frame = self.prev_frame[char_id]
        idx = int(dtk * idle["fps"]) % len(frame)
        gambar = frame[idx]

        area = gambar.get_rect(
            center=(layar.get_width() // 2, 
                    layar.get_height() // 2 - 20)  
        ) 
        layar.blit(gambar, area)

    def gambar(self, layar):
        super().gambar(layar)

        char_id = self.active_select()
        self.preview_char(layar, char_id)
        data = self.data_char[char_id]

        text = (
            f"HP {data['max_hp']}   "
            f"SPD {data['spd']}   "
            f"ATK {data['atk']}   "
            f"ASPD {data['aspd']} dtk"
        )

        label = self.font_select.render(text, True, tema.TEKS_REDUP)

        layar.blit(
            label,
            label.get_rect(center=(
                layar.get_width() // 2,
                layar.get_height() // 2 + 65
            ))
        )
