import math
import numpy as np
import pygame as pg
import time as pt

import assets
import constants
import data
import game
import helpers
import keys

from pygame import Rect, Surface

from sprites import Sprite, HUDSprite


color_map = {
    'r': 'red',
    'o': 'orange',
    'y': 'yellow',
    'g': 'green',
    'w': 'white',
    'b': 'blue',
}

size_map = {
    's': 'small',
    'm': 'medium',
    'l': 'large',
}


class Element:
    def __init__(self, body, image, scale, pos, angle=0.0):
        self.body = body
        self.sprite = ElementSprite(image, scale, pos, angle)

    def draw(self, camera, paused):
        self.sprite.draw(camera)


class HyperSpaceSystemElement(Element):
    def __init__(self, system):
        image = assets.get_hyperspace_star(color_map[system.color], size_map[system.size])
        super().__init__(system, image, 2.0, helpers.coords_to_pos(system.coords))


class SolarSystemStarElement(Element):
    def __init__(self, system, scale, minimap_scale):
        image = assets.get_truespace_star(color_map[system.color])
        super().__init__(system, image, (scale,), np.zeros(2))
        self.minimap_sprite = HUDSprite(image, (minimap_scale * scale,), game.screen.minimap_center)

    def minimap_draw(self, camera):
        self.minimap_sprite.draw(camera)


class PlanetElement(Element):
    def __init__(self, body, scale, pos):
        self.image_path = assets.get_planet(body.type_name, body.orbit)
        super().__init__(body, self.image_path, (scale,), pos, body.tilt * constants.rads)
        self.ellipse_color = helpers.temperature_color(body.temperature)


class CentralPlanetElement(PlanetElement):
    def __init__(self, system, planet, time, scale):
        super().__init__(planet, scale * helpers.central_planet_scale(planet.radius), np.zeros(2))
        angle = helpers.orbit_angle(system, planet, time)
        display_mult = game.screen.display_max_dim / game.screen.display_min_dim
        self.line_pos = display_mult * np.array([game.screen.display_width * math.sin(angle),
                                                 -game.screen.display_height * math.cos(angle)])

    def draw(self, camera, paused):
        pg.draw.line(game.screen.display, self.ellipse_color, self.line_pos - camera, -self.line_pos - camera, 1)
        super().draw(camera, paused)


class OrbitingElement(PlanetElement):
    def __init__(self, parent, body, time, scale, orbit_scale, radius_scale):
        self.orbit_angle = helpers.orbit_angle(parent, body, time)
        self.orbit_size = scale * orbit_scale * game.screen.display_size
        pos = self.orbit_size * [math.cos(self.orbit_angle), math.sin(self.orbit_angle)]
        super().__init__(body, scale * radius_scale, pos)
        self.ellipse_rect = Rect(-self.orbit_size, 2.0 * self.orbit_size)
        self.pulse_frequency = 0.25 / math.sqrt(radius_scale)

    def draw(self, camera, paused):
        rect = self.ellipse_rect.move(-camera[0], -camera[1])
        pg.draw.ellipse(game.screen.display, self.ellipse_color, rect, 1)
        super().draw(camera, paused)
        if not paused and keys.contains_number(pg.key.get_pressed(), self.body.number):
            self.highlight(camera)

    def highlight(self, camera):
        pulse = math.sin(16.0 * self.pulse_frequency * pt.time())
        rect = self.sprite.rect_blit(camera)
        if rect.colliderect(game.screen.display_rect):
            thickness = int(2.5 + 1.5 * pulse)
            pg.draw.ellipse(game.screen.display, self.ellipse_color, rect.inflate(16, 16), thickness)
            return

        cx, cy = rect.center
        half_width, half_height = 0.5 * game.screen.display_size
        x_ratio = 1.0 if cx == half_width else abs(half_width / (cx - half_width))
        y_ratio = 1.0 if cy == half_height else abs(half_height / (cy - half_height))
        ratio = min(x_ratio, y_ratio)
        rect.centerx = half_width + ratio * (cx - half_width)
        rect.centery = half_height + ratio * (cy - half_height)

        surf = Surface(rect.size, pg.SRCALPHA)
        pg.draw.ellipse(surf, (*self.ellipse_color, int(159.375 + 95.625 * pulse)), surf.get_rect())
        game.screen.draw(surf, rect)


class SolarSystemPlanetElement(OrbitingElement):
    def __init__(self, system, planet, time, scale, minimap_scale):
        orbit_scale, radius_scale = helpers.planet_scales(system.radius, planet.orbit, planet.radius)
        super().__init__(system, planet, time, scale, orbit_scale, radius_scale)

        factor = game.screen.minimap_size_mult * minimap_scale
        orbit_size = factor * self.orbit_size
        pos = game.screen.minimap_center + factor * self.sprite.pos
        sprite_scale = scale * radius_scale
        self.minimap_sprite = HUDSprite(self.image_path, (minimap_scale * sprite_scale,), pos)
        self.minimap_ellipse_rect = Rect(game.screen.minimap_center - orbit_size, 2.0 * orbit_size)

    def minimap_draw(self, camera):
        pg.draw.ellipse(game.screen.display, self.ellipse_color, self.minimap_ellipse_rect, 1)
        self.minimap_sprite.draw(camera)


class ElementSprite(Sprite):
    def __init__(self, image, scale, pos, angle):
        super().__init__(image, scale, pos)
        self.angle = angle
        self.set_rect()
        self.radius = self.get_collision_radius()

    def set_rect(self):
        super().set_rect()
        self.image, self.rect = helpers.rotate(self.base_image, self.rect, self.angle, self.rect.center)

    def get_collision_radius(self):
        return 0.5 * super().get_collision_radius()

    def rect_blit(self, camera):
        return self.rect.move(-camera[0], -camera[1])


def get_body_limits(bodies, orbit, radius):
    for body in bodies:
        orbit = max(orbit, body.orbit)
        radius = max(radius, body.radius)
    return orbit, radius


class Map:
    def __init__(self, system=None):
        self.system = system
        self.elems = []

    def element_for(self, body):
        if body is None:
            return None
        return next(elem for elem in self.elems if elem.body is body)


class HyperSpaceMap(Map):
    scale = 1.0

    def __init__(self):
        super().__init__()
        for system in data.systems.values():
            self.elems.append(HyperSpaceSystemElement(system))

    def target_for(self, destination):
        return self.element_for(destination.system)


class SolarSystemMap(Map):
    def __init__(self, system, time):
        super().__init__(system)
        star_scale = (2.0 * system.radius ** constants.inv_3) ** constants.inv_3
        self.scale = 1.0 / (star_scale * star_scale)
        orbit, radius = get_body_limits(system.planets, 0.025 * math.sqrt(system.radius), 0.16)
        orbit_scale, radius_scale = helpers.planet_scales(system.radius, orbit, radius)
        self.half_size = self.scale * (game.screen.display_size * orbit_scale + 2.0 * radius_scale)
        minimap_factor = 1.0 / (orbit_scale + 2.0 * radius_scale)
        self.minimap_scale = minimap_factor / self.scale

        self.elems.append(SolarSystemStarElement(system, star_scale, minimap_factor))
        for planet in system.planets:
            self.elems.append(SolarSystemPlanetElement(system, planet, time, self.scale, self.minimap_scale))

    def target_for(self, destination):
        if destination.system is not self.system:
            return destination.system
        return self.element_for(destination.planet)


class PlanetarySystemMap(Map):
    def __init__(self, system, planet, time):
        super().__init__(system)
        self.planet = planet
        orbit, radius = get_body_limits(planet.moons, 15.0 * planet.radius ** 0.125, 0.08 * planet.radius)
        orbit_scale, radius_scale = helpers.moon_scales(planet.radius, orbit, radius)
        self.scale = 0.5 / (orbit_scale + radius_scale)
        self.half_size = 0.5 * game.screen.display_size

        self.elems.append(CentralPlanetElement(system, planet, time, self.scale))
        for moon in planet.moons:
            orbit_scale, radius_scale = helpers.moon_scales(planet.radius, moon.orbit, moon.radius)
            self.elems.append(OrbitingElement(planet, moon, time, self.scale, orbit_scale, radius_scale))

    def target_for(self, destination):
        if destination.system is not self.system:
            return destination.system
        if destination.planet is not self.planet:
            return destination.planet
        return self.element_for(destination.moon)
