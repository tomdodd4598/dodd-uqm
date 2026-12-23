import numpy as np
import pygame as pg
import random

import assets
import game
import helpers
import spaces

from sprites import Sprite, FixedSprite


class BackgroundStar(Sprite):
    def __init__(self, image, scale, pos, dist, rng=None):
        super().__init__(image, scale, pos)
        self.dist = dist
        self.rng = rng
        self.set_rect()
        self.padding = max(self.rect.size)

    def rect_blit(self, camera):
        dx, dy = camera[0] / self.dist, camera[1] / self.dist
        x, y = self.pos[0] - dx, self.pos[1] - dy
        width, height = game.screen.display_width, game.screen.display_height
        padding = self.padding
        if x < -padding or x > width + padding:
            self.pos[0] = dx + helpers.extended_mod(x, width, padding)
            if self.rng is not None:
                self.pos[1] = dy + self.rng.random() * height

        if y < -padding or y > height + padding:
            if self.rng is not None:
                self.pos[0] = dx + self.rng.random() * width
            self.pos[1] = dy + helpers.extended_mod(y, height, padding)

        self.rect.topleft = self.pos[0] - dx, self.pos[1] - dy
        return self.rect


def draw(surface, sprites, camera):
    surface.blits([(sprite.image, sprite.rect_blit(camera)) for sprite in sprites], doreturn=False)


truespace_images = [assets.get_background_star(name, 'truespace') for name in [
    '010c', '010d', '010e', '012c', '012d', '012e', '019b', '019c', '020a', '020b', '021a', '021b'
]]


def random_pos(rng, rect):
    return rect.topleft + np.array([rng.random(), rng.random()]) * rect.size


def nebula_opacity(system, rng):
    size = 'sml'.index(system.size)
    color = 'roygwb'.index(system.color)
    return rng.uniform(0.05, 0.15) + 0.025 * size + 0.01 * color


def nebula(system):
    rng = random.Random(helpers.deterministic_hash((system.name, 'nebula')))
    opacity = nebula_opacity(system, rng)
    image = pg.image.load(rng.choice(assets.get_nebulae())).convert_alpha()
    display = game.screen.display_rect
    crop = display.fit(image.get_rect())
    crop.x = round(rng.random() * (image.get_width() - crop.width))
    crop.y = round(rng.random() * (image.get_height() - crop.height))
    image = pg.transform.flip(image.subsurface(crop), rng.getrandbits(1), rng.getrandbits(1))
    image = pg.transform.smoothscale(image, display.size)
    image.set_alpha(round(255 * opacity))

    surface = pg.Surface(display.size)
    surface.fill(spaces.truespace.color)
    surface.blit(image, (0, 0))
    return FixedSprite(surface, 1.0, game.screen.display_center)


def truespace_background(system, scale):
    rng = random.Random(helpers.deterministic_hash(system.name))
    sprites, minimap_stars = [nebula(system)], []
    sqrt_scale = np.sqrt(scale)
    for _ in range(int(200.0 / sqrt_scale)):
        star_scale = 0.2 * sqrt_scale * (1.0 + rng.random())
        dist = 2.0 * (1.0 + rng.random()) / scale
        pos = random_pos(rng, game.screen.display_rect)
        sprites.append(BackgroundStar(rng.choice(truespace_images), star_scale, pos, dist))
        pos = random_pos(rng, game.screen.minimap_rect)
        minimap_stars.append(FixedSprite(rng.choice(truespace_images), 0.5 * star_scale, pos))
    return sprites, minimap_stars


def interstellar_stars(space, scale):
    images = [assets.get_background_star(name, space.name) for name in [
        '010c', '010d', '010e', '019b', '019c', '019d'
    ]]
    rng = random.Random(hash(game.instance))
    distance_scale = (1.0 if space is spaces.quasispace else 0.5) / scale
    stars = []
    for _ in range(200):
        star_scale = 0.25 * (1.0 + rng.random())
        dist = distance_scale * (1.0 + rng.random())
        pos = random_pos(rng, game.screen.display_rect)
        stars.append(BackgroundStar(rng.choice(images), star_scale, pos, dist, rng))
    return stars
