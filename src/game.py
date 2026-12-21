import numpy as np
import pygame as pg

import assets
import constants

from pygame import Rect
from pygame.time import Clock

from hud import HUD


class Screen:
    def __init__(self):
        self.display = pg.display.set_mode((0, 0))
        self.hud = HUD(self.display)
        self.display_rect = self.display.get_rect()
        top = self.hud.bar.get_height()
        self.view_rect = Rect(0, top, self.display_rect.width, self.display_rect.height - top)
        self.display_width = float(self.display.get_width())
        self.display_height = float(self.display.get_height())
        self.display_size = np.array([self.display_width, self.display_height])
        self.display_center = np.array(self.display_rect.center)
        self.display_min_dim = min(self.display_width, self.display_height)
        self.display_max_dim = max(self.display_width, self.display_height)
        self.display_min_dim_index = 1 if self.display_min_dim == self.display_height else 0

        self.background_color = (0, 0, 0)

        self.minimap_rect = Rect((0, 0), 0.75 * self.display_size)
        self.minimap_rect.center = self.display_rect.center
        self.minimap_half_size = 0.5 * np.array(self.minimap_rect.size)
        self.minimap_border = 0.015625 * self.display_min_dim

    def refresh(self):
        self.display.fill(self.background_color)

    def draw(self, source, dest):
        self.display.blit(source, dest)


class Game:
    def __init__(self):
        self.name = None
        self.player = None
        self.time = None
        self.mode = None


clock: Clock
screen: Screen
instance = Game()

pause_sprite: pg.sprite.Sprite
search_sprite: pg.sprite.Sprite
search_font: pg.font.Font


def loop():
    while True:
        dt = 0.001 * clock.tick(constants.max_frame_rate)
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            instance.mode.handle_event(event)

        if dt == 0.0:
            continue

        pressed_keys = pg.key.get_pressed()
        instance.mode = instance.mode.update(pressed_keys, dt)

        pg.display.flip()


def init():
    from sprites import HUDSprite

    global clock, screen, pause_sprite, search_sprite, search_font
    clock = pg.time.Clock()
    screen = Screen()
    assets.load_scaled_image.cache_clear()
    assets.load_image.cache_clear()
    pause_sprite = HUDSprite(assets.image_dir / 'pause.png', 1.0, screen.display_rect.center)
    search_sprite = HUDSprite(assets.image_dir / 'search.png', 1.0, screen.display_rect.center)
    search_font = pg.font.SysFont('Consolas', 52)
