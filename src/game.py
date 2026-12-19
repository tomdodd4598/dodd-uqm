import numpy as np
import pygame as pg

import assets

from pygame import Rect
from pygame.time import Clock


class Screen:
    def __init__(self):
        self.display = pg.display.set_mode((0, 0))
        self.display_rect = self.display.get_rect()
        self.display_width = float(self.display.get_width())
        self.display_height = float(self.display.get_height())
        self.display_size = np.array([self.display_width, self.display_height])
        self.display_min_dim = min(self.display_width, self.display_height)
        self.display_max_dim = max(self.display_width, self.display_height)
        self.display_min_dim_index = 1 if self.display_min_dim == self.display_height else 0
        self.display_max_dim_index = 1 if self.display_max_dim == self.display_height else 0

        self.background_color = (0, 0, 0)

        self.minimap_size_mult = 0.375
        self.minimap_center = 0.5 * self.display_size
        self.minimap_half_size = self.minimap_size_mult * self.display_size
        self.minimap_rect = Rect(self.minimap_center - self.minimap_half_size, 2.0 * self.minimap_half_size)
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
        dt = 0.001 * max(1, clock.tick())
        for event in pg.event.get():
            if event.type == pg.QUIT:
                return
            instance.mode = instance.mode.handle_event(event)

        pressed_keys = pg.key.get_pressed()
        instance.mode = instance.mode.update(pressed_keys, dt)

        pg.display.flip()


def init():
    from sprites import HUDSprite

    global clock, screen, pause_sprite, search_sprite, search_font
    clock = pg.time.Clock()
    screen = Screen()
    pause_sprite = HUDSprite(assets.image_dir / 'pause.png', 1.0, screen.display_rect.center)
    search_sprite = HUDSprite(assets.image_dir / 'search.png', 1.0, screen.display_rect.center)
    search_font = pg.font.SysFont('Consolas', 52)
