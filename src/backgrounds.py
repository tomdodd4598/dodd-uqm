import numpy as np
import random

import assets
import game
import helpers

from sprites import Sprite, HUDSprite


class BackgroundSprite(Sprite):
    def __init__(self, image, scale, pos, dist, rand):
        super().__init__(image, scale, pos)
        self.dist = dist
        self.rand = rand
        self.set_rect()
        self.padding = max(self.rect.size)

    def rect_blit(self, camera):
        if self.dist is None:
            return self.rect

        dx, dy = camera[0] / self.dist, camera[1] / self.dist
        x, y = self.pos[0] - dx, self.pos[1] - dy
        width, height = game.screen.display_width, game.screen.display_height
        padding = self.padding
        if x < -padding or x > width + padding:
            self.pos[0] = dx + helpers.extended_mod(x, width, padding)
            if self.rand:
                self.pos[1] = dy + random.random() * height

        if y < -padding or y > height + padding:
            if self.rand:
                self.pos[0] = dx + random.random() * width
            self.pos[1] = dy + helpers.extended_mod(y, height, padding)

        self.rect.topleft = self.pos[0] - dx, self.pos[1] - dy
        return self.rect


def draw(sprites, camera):
    game.screen.display.blits([(sprite.image, sprite.rect_blit(camera)) for sprite in sprites], doreturn=False)


class BackgroundStar(BackgroundSprite):
    def __init__(self, image, scale, pos, dist, rand):
        super().__init__(image, scale, pos, dist, rand)


truespace_background_star_names = [assets.get_truespace_background_star(name) for name in [
    '010c', '010d', '010e', '012c', '012d', '012e', '019b', '019c', '020a', '020b', '021a', '021b'
]]

hyperspace_background_star_names = [assets.get_hyperspace_background_star(name) for name in [
    '010c', '010d', '010e', '019b', '019c', '019d'
]]

quasispace_background_star_names = [assets.get_quasispace_background_star(name) for name in [
    '010c', '010d', '010e', '019b', '019c', '019d'
]]


def random_background_star(scale, dist, rand, name_list):
    pos = np.array([random.random(), random.random()]) * game.screen.display_size
    return BackgroundStar(random.choice(name_list), scale, pos, dist, rand)


def random_truespace_background_star(scale, dist):
    return random_background_star(scale, dist, False, truespace_background_star_names)


def random_hyperspace_background_star(scale, dist):
    return random_background_star(scale, dist, True, hyperspace_background_star_names)


def random_quasispace_background_star(scale, dist):
    return random_background_star(scale, dist, True, quasispace_background_star_names)


def random_minimap_background_star(scale, name_list):
    minimap_rect = game.screen.minimap_rect
    pos = np.array([minimap_rect.x, minimap_rect.y]) + np.array([random.random(), random.random()]) * np.array([minimap_rect.w, minimap_rect.h])
    return HUDSprite(random.choice(name_list), scale, pos)


def random_truespace_minimap_background_star(scale):
    return random_minimap_background_star(scale, truespace_background_star_names)


def random_hyperspace_minimap_background_star(scale):
    return random_minimap_background_star(scale, hyperspace_background_star_names)


def random_quasispace_minimap_background_star(scale):
    return random_minimap_background_star(scale, quasispace_background_star_names)
