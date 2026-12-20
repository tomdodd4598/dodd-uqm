import numpy as np
import pygame as pg

import constants
import game

from pygame import Surface


class Sprite(pg.sprite.Sprite):
    def __init__(self, image, scale, pos):
        super().__init__()
        self.image = image if isinstance(image, Surface) else pg.image.load(image).convert_alpha()

        scaled_rect = self.image.get_rect()
        if isinstance(scale, (int, float)):
            self.scale = scale
        else:
            image_dim = scaled_rect.width if game.screen.display_min_dim_index == 0 else scaled_rect.height
            self.scale = scale[0] * game.screen.display_min_dim / image_dim
        if self.scale != 1.0:
            scaled_size = self.scale * scaled_rect.width, self.scale * scaled_rect.height
            self.image = pg.transform.smoothscale(self.image, scaled_size)

        self.base_image = self.image
        self.pos = pos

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
        self.set_rect()
        self.radius = self.get_collision_radius()

    def set_rect(self):
        self.image = self.base_image
        if self.angle != 0.0:
            self.image = pg.transform.rotate(self.base_image, -self.angle * constants.degs)
        super().set_rect()


class HUDSprite(Sprite):
    def __init__(self, image, scale, pos):
        super().__init__(image, scale, pos)
        self.set_rect()

    def rect_blit(self, camera):
        return self.rect
