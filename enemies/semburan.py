import pygame

from senjata.peluru import Peluru

class Semburan(Peluru):
    # Proyektil air milik boss. Memakai gerak dan tabrakan Peluru,
    # tetapi radius dan tampilannya berbeda.
    def __init__(self, posisi, arah, damage, speed, range, rad=9):
        super().__init__(posisi, arah, damage, speed, range)
        self.rad = rad

    def gambar(self, layar, cam):
        posisi = self.pos - cam
        area = pygame.Rect(0, 0, self.rad * 2, self.rad * 2)
        area.center = (
            round(posisi.x),
            round(posisi.y)
        )

        if area.colliderect(layar.get_rect()):
            pygame.draw.circle(layar, (96, 170, 235), area.center, self.rad)
            pygame.draw.circle(layar, (200, 235, 255), area.center, max(2, self.rad // 2))
