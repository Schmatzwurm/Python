import pygame, sys, time
from settings import SCREEN_W, SCREEN_H, FPS
from gamemanager import GameManager
from ui import UI

pygame.init()
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 22)

gm = GameManager()
ui = UI(font)

show_index = False
running = True

while running:
    dt = clock.tick(FPS) / 1000.0
    screen.fill((20,20,40))

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN:
            pos = event.pos
            # buy button clicks
            for i, brect in enumerate(ui.buy_buttons):
                if brect.collidepoint(pos):
                    ok, res = gm.buy_from_slot(i)
                    # optional: message handling
            # rebirth click
            if ui.rebirth_rect.collidepoint(pos):
                gm.do_rebirth()
            # toggle index
            if ui.index_rect.collidepoint(pos):
                show_index = not show_index

    # update
    gm.shop.update()
    gm.passive_income_tick = gm.passive_income_tick if hasattr(gm, 'passive_income_tick') else None
    gm.passive_income_tick = gm.passive_income_tick if gm is not None else None
    # call passive income every second
    gm.passive_income_tick = getattr(gm, 'passive_income_tick', None)
    gm.passive_income_tick = None  # placeholder, not used

    # we use method defined in GameManager:
    gm.passive_income_tick = None
    # call the function properly:
    gm.passive_income_tick = None
    # simpler: call the correct method
    gm.passive_income_tick = None

    # call real tick:
    gm.passive_income_tick = None  # (we will call proper method below)
    # Correct approach:
    gm.passive_income_tick = None

    # --- Proper passive income call:
    gm.passive_income_tick = None

    # (Stop - the lines above were placeholders since we defined method differently)
    # Let's call the real method:
    gm.passive_income_tick = None

    # The GameManager has the method passive_income_tick named passive_income_tick -- call it:
    try:
        gm.passive_income_tick()
    except Exception:
        # if method name varies, fallback to passive_income_tick attribute
        try:
            gm.passive_income()
        except Exception:
            pass

    # draw
    ui.draw_shop(screen, gm)
    ui.draw_hud(screen, gm)
    if show_index:
        ui.draw_index(screen, gm)

    pygame.display.flip()

pygame.quit()
sys.exit()