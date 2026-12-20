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

from sprites import RotatingSprite, HUDSprite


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
    def __init__(self, space_map, scale):
        system = space_map.system
        image = assets.get_truespace_star(color_map[system.color])
        super().__init__(system, image, (scale,), np.zeros(2))
        self.minimap_sprite = HUDSprite(image, (space_map.minimap_scale * scale,), space_map.minimap_pos(self.sprite.pos))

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
        self.ellipse_rect = Rect((0, 0), np.rint(2.0 * self.orbit_size))
        self.ellipse_rect.center = (0, 0)
        self.pulse_frequency = 0.25 / math.sqrt(radius_scale)

    def draw(self, camera, paused):
        rect = self.ellipse_rect.move(*np.rint(-camera))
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

        center = game.screen.display_center
        direction = self.sprite.pos - camera - center
        limit = 0.5 * (game.screen.display_size - rect.size)
        rect.center = np.rint(center + helpers.rect_edge(direction, limit))
        rect.clamp_ip(game.screen.display_rect)

        surf = Surface(rect.size, pg.SRCALPHA)
        pg.draw.ellipse(surf, (*self.ellipse_color, int(159.375 + 95.625 * pulse)), surf.get_rect())
        game.screen.draw(surf, rect)


class SolarSystemPlanetElement(OrbitingElement):
    def __init__(self, space_map, planet, time):
        system = space_map.system
        orbit_scale, radius_scale = helpers.planet_scales(system.radius, planet.orbit, planet.radius)
        super().__init__(system, planet, time, space_map.scale, orbit_scale, radius_scale)

        orbit_size = space_map.minimap_scale * self.orbit_size
        self.minimap_ellipse_rect = Rect((0, 0), np.rint(2.0 * orbit_size))
        self.minimap_ellipse_rect.center = game.screen.minimap_rect.center
        sprite_scale = max(4.0 / game.screen.display_min_dim, space_map.minimap_scale * space_map.scale * radius_scale)
        self.minimap_sprite = HUDSprite(self.image_path, (sprite_scale,), space_map.minimap_pos(self.sprite.pos))

    def minimap_draw(self, camera):
        pg.draw.ellipse(game.screen.display, self.ellipse_color, self.minimap_ellipse_rect, 1)
        self.minimap_sprite.draw(camera)


class ElementSprite(RotatingSprite):
    def get_collision_radius(self):
        return 0.5 * super().get_collision_radius()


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

    def visible_elements(self, camera):
        return self.elems

    def collision_candidates(self, ship):
        return self.elems


class HyperSpaceMap(Map):
    scale = 1.0

    def __init__(self):
        super().__init__()
        for system in data.systems.values():
            self.elems.append(HyperSpaceSystemElement(system))
        self.rects = [elem.sprite.rect for elem in self.elems]

    def elements_in(self, rect):
        return (self.elems[i] for i in rect.collidelistall(self.rects))

    def visible_elements(self, camera):
        view = game.screen.display_rect.move(*camera).inflate(2, 2)
        return self.elements_in(view)

    def collision_candidates(self, ship):
        return self.elements_in(ship.rect)

    def target_for(self, destination):
        return self.element_for(destination.system)


class SolarSystemMap(Map):
    def __init__(self, system, time):
        super().__init__(system)
        star_scale = (2.0 * system.radius ** constants.inv_3) ** constants.inv_3
        self.scale = 1.0 / (star_scale * star_scale)
        orbit, radius = get_body_limits(system.planets, 0.025 * math.sqrt(system.radius), 0.16)
        orbit_scale, _ = helpers.planet_scales(system.radius, orbit, radius)
        self.half_size = (self.scale * orbit_scale + 0.5) * game.screen.display_size
        self.minimap_scale = min(game.screen.minimap_half_size / self.half_size)

        self.elems.append(SolarSystemStarElement(self, star_scale))
        for planet in system.planets:
            self.elems.append(SolarSystemPlanetElement(self, planet, time))

    def minimap_pos(self, pos):
        return np.rint(game.screen.minimap_rect.center + self.minimap_scale * pos)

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
