import numpy as np
import pygame as pg

import assets
import constants
import game

from pygame import Surface


class Sprite(pg.sprite.Sprite):
    def __init__(self, image, scale, pos):
        super().__init__()
        self.image = image if isinstance(image, Surface) else assets.load_image(image)

        width, height = self.image.get_size()
        relative = not isinstance(scale, (int, float))
        if relative:
            image_dim = width if game.screen.display_min_dim_index == 0 else height
            self.scale = scale[0] * game.screen.display_min_dim / image_dim
        else:
            self.scale = scale

        if self.scale != 1.0:
            size = int(self.scale * width), int(self.scale * height)
            if relative or isinstance(image, Surface):
                self.image = pg.transform.smoothscale(self.image, size)
            else:
                self.image = assets.load_scaled_image(image, size)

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
