import numpy as np
import pygame as pg

import assets
import constants
import game

from functools import cached_property
from pygame import Surface


def screen_scale(image, scale):
    image_dim = image.get_size()[game.screen.display_min_dim_index]
    return scale * game.screen.display_min_dim / image_dim


class Sprite(pg.sprite.Sprite):
    def __init__(self, image, scale, pos):
        super().__init__()
        self.image = image if isinstance(image, Surface) else assets.load_image(image)
        self.scale = scale

        if scale != 1.0:
            width, height = self.image.get_size()
            size = int(scale * width), int(scale * height)
            if isinstance(image, Surface):
                self.image = pg.transform.smoothscale(self.image, size)
            else:
                self.image = assets.load_scaled_image(image, size)

        self.base_image = self.image
        self.pos = pos

    @cached_property
    def base_bounds(self):
        x, y = self.base_image.get_rect().center
        return self.base_image.get_bounding_rect(min_alpha=128).move(-x, -y)

    def set_rect(self):
        self.rect = self.image.get_rect(center=np.rint(self.pos))

    def get_collision_radius(self):
        return 0.5 * max(self.base_image.get_size())

    def rect_blit(self, camera):
        return self.image.get_rect(center=np.rint(self.pos - camera))

    def draw(self, camera):
        rect_blit = self.rect_blit(camera)
        if rect_blit.colliderect(game.screen.display_rect):
            game.screen.draw(self.image, rect_blit)


class RotatingSprite(Sprite):
    def __init__(self, image, scale, pos, angle):
        super().__init__(image, scale, pos)
        self.angle = angle
        self.image_angle = 0.0
        self.set_rect()
        self.radius = self.get_collision_radius()

    def set_rect(self):
        if self.angle != self.image_angle:
            self.image = self.base_image
            if self.angle != 0.0:
                self.image = pg.transform.rotate(self.base_image, -self.angle * constants.degs)
            self.image_angle = self.angle
        super().set_rect()


class HUDSprite(Sprite):
    def __init__(self, image, scale, pos):
        super().__init__(image, scale, pos)
        self.set_rect()

    def rect_blit(self, camera):
        return self.rect
