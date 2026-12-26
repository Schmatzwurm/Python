import pygame
from settings import SCREEN_W, SCREEN_H
from pygame import Rect

class UI:
    def __init__(self, font):
        self.font = font
        self.slot_rects = [Rect(50 + i*210, 120, 180, 160) for i in range(4)]
        self.buy_buttons = [Rect(r.x+10, r.y+120, 160, 28) for r in self.slot_rects]
        self.rebirth_rect = Rect(700, 20, 160, 40)
        self.index_rect = Rect(650, 80, 220, 480)

    def draw_shop(self, surf, gm):
        for i, r in enumerate(self.slot_rects):
            slot = gm.shop.get_slot(i)
            pygame.draw.rect(surf, (60,60,90), r)
            # color preview box
            pygame.draw.rect(surf, slot.item.color, (r.x+10, r.y+10, 80, 80))
            # name
            surf.blit(self.font.render(slot.item.name, True, (255,255,255)), (r.x+100, r.y+10))
            surf.blit(self.font.render(slot.item.rarity.upper(), True, (200,200,200)), (r.x+100, r.y+40))
            # price & time left
            surf.blit(self.font.render(f"Price: {slot.item.base_price}", True, (200,200,50)), (r.x+10, r.y+100))
            surf.blit(self.font.render(f"Time: {int(slot.time_left())}s", True, (200,200,200)), (r.x+10, r.y+130))
            # buy button
            b = self.buy_buttons[i]
            pygame.draw.rect(surf, (80,140,80), b)
            surf.blit(self.font.render("BUY", True, (0,0,0)), (b.x+60, b.y+4))

    def draw_hud(self, surf, gm):
        surf.blit(self.font.render(f"Money: {gm.money}", True, (255,255,255)), (20,20))
        surf.blit(self.font.render(f"Rebirths: {gm.rebirths}  Points: {gm.rebirth_points}", True, (255,255,255)), (20,50))
        # rebirth button
        pygame.draw.rect(surf, (140,80,80), self.rebirth_rect)
        surf.blit(self.font.render("REBIRTH", True, (255,255,255)), (self.rebirth_rect.x+20, self.rebirth_rect.y+8))

    def draw_index(self, surf, gm):
        r = self.index_rect
        pygame.draw.rect(surf, (40,40,60), r)
        y = r.y + 10
        surf.blit(self.font.render("INDEX (collected):", True, (255,255,255)), (r.x+10, y))
        y += 30
        for ob in gm.inventory.owned[-20:]:  # show recent up to 20
            surf.blit(self.font.render(ob.data.name, True, (200,200,200)), (r.x+10, y))
            y += 20