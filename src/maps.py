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
import quasispace
import spaces

from functools import cached_property
from pygame import Rect, Surface

from sprites import Animation, RotatingSprite, FixedSprite, screen_scale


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

    def draw(self, camera):
        self.sprite.draw(camera)


class InterstellarElement(Element):
    def __init__(self, body, image, scale):
        super().__init__(body, image, scale, helpers.coords_to_pos(body.coords))


class PortalElement(InterstellarElement):
    def __init__(self, body, frames, scale, opening):
        super().__init__(body, frames[0], scale)
        self.animation = Animation(frames, opening)


class TrueSpaceElement(Element):
    @cached_property
    def name_label(self):
        text = game.screen.hud.font.render(self.body.name.upper(), True, (207, 235, 255))
        padding = max(2, text.get_height() // 5)
        label = Surface((text.get_width() + 4 * padding, text.get_height() + 2 * padding), pg.SRCALPHA)
        label.fill((16, 26, 41, 235))
        label.fill(self.color, (0, 0, padding, label.get_height()))
        label.blit(text, (2 * padding, padding))
        return label

    def draw_name(self, marker, bounds, occupied):
        label = self.name_label
        gap = max(2, label.get_height() // 6)
        positions = [
            label.get_rect(midtop=(marker.centerx, marker.bottom + gap)),
            label.get_rect(midbottom=(marker.centerx, marker.top - gap)),
            label.get_rect(midleft=(marker.right + gap, marker.centery)),
            label.get_rect(midright=(marker.left - gap, marker.centery)),
        ]
        for position in positions:
            position.clamp_ip(bounds)
        rect = min(positions, key=lambda r: (r.colliderect(marker), len(r.collidelistall(occupied))))
        game.screen.draw(label, rect)
        return rect

    def highlight(self, camera, minimap=False):
        pulse = math.sin(16.0 * self.pulse_frequency * pt.time())
        screen = game.screen
        sprite = self.minimap_sprite if minimap else self.sprite
        disc = sprite.base_bounds.move(sprite.rect_blit(camera).center)
        if disc.colliderect(screen.view_rect):
            min_gap = 8
            diameter = max(disc.size)
            diameter += max(2 * min_gap, round(diameter / 8))
            x, y = sprite.base_bounds.center
            limit = min(screen.view_rect.width - 2 * abs(x), screen.view_rect.height - 2 * abs(y))
            size = min(diameter, limit - 2 * min_gap)
            rect = Rect(0, 0, size, size)
            rect.center = disc.center
            ring = rect.move(0, -screen.view_rect.top)
            thickness = int(2.5 + 1.5 * pulse)
            pg.draw.ellipse(screen.view, (5, 9, 17), ring.inflate(2, 2), thickness + 2)
            pg.draw.ellipse(screen.view, self.color, ring, thickness)
            return rect

        center = screen.display_center
        direction = self.sprite.pos - camera - center
        rect = Rect((0, 0), self.marker_size)
        limit = 0.5 * (screen.view_size - rect.size)
        rect.center = np.rint(center + helpers.rect_edge(direction, limit))
        rect.clamp_ip(screen.view_rect)

        surf = Surface(rect.size, pg.SRCALPHA)
        pg.draw.ellipse(surf, (*self.color, int(159.375 + 95.625 * pulse)), surf.get_rect())
        screen.draw(surf, rect)
        return rect


class SolarSystemStarElement(TrueSpaceElement):
    highlight_number = 0
    pulse_frequency = 0.5

    def __init__(self, space_map, scale):
        system = space_map.system
        color = color_map[system.color]
        frames = assets.get_truespace_star(color)
        self.animation = Animation(frames, ())
        self.frame = frames[0]
        self.minimap_frame = frames[0]
        image = assets.load_image(self.frame)
        super().__init__(system, image, screen_scale(image, scale), np.zeros(2))
        self.color = pg.Color(color)[:3]
        self.marker_size = (round(game.screen.display_min_dim / 6),) * 2
        minimap_scale = screen_scale(image, space_map.minimap_scale * scale)
        self.minimap_sprite = FixedSprite(image, minimap_scale, space_map.minimap_pos(self.sprite.pos))

    def animate(self, view, dt):
        self.animation.update(dt, True)
        if self.frame is not self.animation.frame and view.colliderect(self.sprite.rect):
            self.frame = self.animation.frame
            self.sprite.image = pg.transform.smoothscale(assets.load_image(self.frame), self.sprite.rect.size)

    def minimap_draw(self, camera):
        if self.minimap_frame is not self.animation.frame:
            self.minimap_frame = self.animation.frame
            image = assets.load_image(self.minimap_frame)
            self.minimap_sprite.image = pg.transform.smoothscale(image, self.minimap_sprite.rect.size)
        self.minimap_sprite.draw(camera)


class PlanetElement(TrueSpaceElement):
    def __init__(self, body, scale, pos):
        self.image = assets.load_image(assets.get_planet(body.type_name, body.orbit))
        super().__init__(body, self.image, screen_scale(self.image, scale), pos, body.tilt * constants.rads)
        self.color = helpers.temperature_color(body.temperature)
        self.marker_size = self.sprite.base_image.get_size()


class CentralPlanetElement(PlanetElement):
    highlight_number = 0
    pulse_frequency = 0.5

    def __init__(self, system, planet, time, scale):
        super().__init__(planet, scale * helpers.central_planet_scale(planet.radius), np.zeros(2))
        angle = helpers.orbit_angle(system, planet, time)
        display_mult = game.screen.display_max_dim / game.screen.display_min_dim
        self.line_pos = display_mult * np.array([
            game.screen.display_width * math.sin(angle), -game.screen.display_height * math.cos(angle)
        ])

    def draw(self, camera):
        pg.draw.line(game.screen.display, self.color, self.line_pos - camera, -self.line_pos - camera, 1)
        super().draw(camera)


class OrbitingElement(PlanetElement):
    def __init__(self, parent, body, time, scale, orbit_scale, radius_scale):
        self.orbit_angle = helpers.orbit_angle(parent, body, time)
        size = game.screen.view_size if body.is_moon else game.screen.display_size
        self.orbit_size = scale * orbit_scale * size
        pos = self.orbit_size * [math.cos(self.orbit_angle), math.sin(self.orbit_angle)]
        super().__init__(body, scale * radius_scale, pos)
        self.ellipse_rect = Rect((0, 0), np.rint(2.0 * self.orbit_size))
        self.ellipse_rect.center = (0, 0)
        self.highlight_number = body.number
        self.pulse_frequency = 0.25 / math.sqrt(radius_scale)

    def draw(self, camera):
        rect = self.ellipse_rect.move(*np.rint(-camera))
        pg.draw.ellipse(game.screen.display, self.color, rect, 1)
        super().draw(camera)


class SolarSystemPlanetElement(OrbitingElement):
    def __init__(self, space_map, planet, time):
        system = space_map.system
        orbit_scale, radius_scale = helpers.planet_scales(system.radius, planet.orbit, planet.radius)
        super().__init__(system, planet, time, space_map.scale, orbit_scale, radius_scale)

        orbit_size = space_map.minimap_scale * self.orbit_size
        self.minimap_ellipse_rect = Rect((0, 0), np.rint(2.0 * orbit_size))
        self.minimap_ellipse_rect.center = game.screen.minimap_rect.center
        sprite_scale = max(4.0 / game.screen.display_min_dim, space_map.minimap_scale * space_map.scale * radius_scale)
        self.minimap_sprite = FixedSprite(self.image, screen_scale(self.image, sprite_scale), space_map.minimap_pos(self.sprite.pos))

    def minimap_draw(self, camera):
        pg.draw.ellipse(game.screen.display, self.color, self.minimap_ellipse_rect, 1)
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
    def __init__(self, system=None, planet=None):
        self.system = system
        self.planet = planet
        self.elems = []

    def element_for(self, body):
        return next((elem for elem in self.elems if elem.body is body), None)

    def animate(self, view, dt):
        pass

    def visible_elements(self, camera):
        return self.elems

    def collision_candidates(self, ship):
        return self.elems

    def draw_highlights(self, camera, pressed_keys, minimap):
        minimap = minimap and self.planet is None
        bounds = game.screen.minimap_rect if minimap else game.screen.view_rect
        highlights = []
        for elem in self.elems:
            if keys.contains_number(pressed_keys, elem.highlight_number):
                highlights.append((elem, elem.highlight(camera, minimap)))

        occupied = [rect for _, rect in highlights]
        for elem, rect in highlights:
            occupied.append(elem.draw_name(rect, bounds, occupied))


class InterstellarMap(Map):
    scale = 1.0

    def __init__(self, fixed, timed_portal):
        super().__init__()
        self.fixed = fixed
        self.timed_portal = timed_portal
        self.portals = [elem for elem in fixed if isinstance(elem, PortalElement)]
        self.portals.append(timed_portal)
        self.set_time(game.instance.time)
        if self.entrance_open:
            timed_portal.animation.finish_opening()

    def set_time(self, time):
        self.elems = self.fixed.copy()
        self.entrance_open = quasispace.entrance_open(time)
        if self.entrance_open:
            self.elems.append(self.timed_portal)
        self.rects = [elem.sprite.rect for elem in self.elems]

    def animate(self, view, dt):
        for portal in self.portals:
            portal.animation.update(dt, portal is not self.timed_portal or self.entrance_open)
            if view.colliderect(portal.sprite.rect):
                portal.animation.apply(portal.sprite)

    def elements_in(self, rect):
        return (self.elems[i] for i in rect.collidelistall(self.rects))

    def visible_elements(self, camera):
        view = game.screen.display_rect.move(*camera).inflate(2, 2)
        yield from self.elements_in(view)
        portal = self.timed_portal
        if not self.entrance_open and portal.animation.position > 0.0 and view.colliderect(portal.sprite.rect):
            yield portal

    def collision_candidates(self, ship):
        return self.elements_in(ship.rect)


class HyperSpaceMap(InterstellarMap):
    def __init__(self):
        stars = []
        for system in data.systems.values():
            image = assets.get_hyperspace_star(color_map[system.color], size_map[system.size])
            stars.append(InterstellarElement(system, image, 2.0))
        opening = assets.get_portal_opening(spaces.hyperspace)
        entrance = PortalElement(quasispace.entrance, assets.get_hyperspace_quasi_portal(), 2.0, opening)
        super().__init__(stars, entrance)


class QuasiSpaceMap(InterstellarMap):
    def __init__(self):
        frames = assets.get_quasispace_portal()
        landmarks = [PortalElement(portal, frames, 2.0, ()) for portal in quasispace.fixed_portals]
        landmarks.append(PortalElement(quasispace.falay, assets.get_falay(), 1.0, ()))
        opening = assets.get_portal_opening(spaces.quasispace)
        super().__init__(landmarks, PortalElement(quasispace.portal_a, frames, 2.0, opening))


class SolarSystemMap(Map):
    def __init__(self, system, time):
        super().__init__(system)
        star_scale = (2.0 * system.radius ** constants.inv_3) ** constants.inv_3
        self.scale = 1.0 / (star_scale * star_scale)
        self.au_size = self.scale * helpers.au_scale(system.radius) * game.screen.display_size
        orbit, radius = get_body_limits(system.planets, 0.025 * math.sqrt(system.radius), 0.16)
        orbit_scale, _ = helpers.planet_scales(system.radius, orbit, radius)
        self.half_size = (self.scale * orbit_scale + 0.5) * game.screen.display_size
        self.minimap_scale = min(game.screen.minimap_half_size / self.half_size)

        self.star = SolarSystemStarElement(self, star_scale)
        self.elems.append(self.star)
        self.set_time(time)

    def animate(self, view, dt):
        self.star.animate(view, dt)

    def set_time(self, time):
        self.elems[1:] = [SolarSystemPlanetElement(self, planet, time) for planet in self.system.planets]

    def orbital_coords(self, pos):
        pos = pos / self.au_size
        return pos * np.dot(pos, pos)

    def minimap_pos(self, pos):
        return np.rint(game.screen.minimap_rect.center + self.minimap_scale * pos)


class PlanetarySystemMap(Map):
    def __init__(self, system, planet, time):
        super().__init__(system, planet)
        orbit, radius = get_body_limits(planet.moons, 15.0 * planet.radius ** 0.125, 0.08 * planet.radius)
        orbit_scale, radius_scale = helpers.moon_scales(planet.radius, orbit, radius)
        self.scale = 0.5 / (orbit_scale + radius_scale)
        self.er_size = self.scale * helpers.er_scale(planet.radius) * game.screen.view_size
        self.half_size = 0.5 * game.screen.display_size
        self.set_time(time)

    def set_time(self, time):
        self.elems = [CentralPlanetElement(self.system, self.planet, time, self.scale)]
        for moon in self.planet.moons:
            orbit_scale, radius_scale = helpers.moon_scales(self.planet.radius, moon.orbit, moon.radius)
            self.elems.append(OrbitingElement(self.planet, moon, time, self.scale, orbit_scale, radius_scale))

    def orbital_coords(self, pos):
        pos = pos / self.er_size
        return pos * math.hypot(*pos)
