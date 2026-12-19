import math
import numpy as np
import pygame as pg
import random

import backgrounds
import constants
import data
import helpers
import game
import navigation
import spaces

from abc import ABCMeta

from engines import NPCEngine
from fades import Fade
from maps import HyperSpaceMap, SolarSystemMap, PlanetarySystemMap, HyperSpaceSystemElement, NaturalOrbitingElement
from ships import InterceptShip


class SpaceMode(metaclass=ABCMeta):
    def __init__(self, scale, space, space_map, destination):
        game.screen.background_color = space.color
        self.background_sprites = set()
        self.fade = None
        self.npc_ships = set()
        self.encounter_ship = None

        self.scale = scale
        self.space = space
        self.space_map = space_map
        self.reset_player()
        self.minimap = False
        self.paused = False

        self.set_destination(destination)
        self.searching = False
        self.search_text = ''
        self.search_text_color = (255, 255, 255)

    def reset_player(self):
        self.player_ship = game.instance.player.get_ship(self.scale, self.space)
        self.can_collide = False

    def set_destination(self, destination):
        self.autopilot_target = self.space_map.target_for(destination) if destination else None
        self.destination = destination if self.autopilot_target is not None else None

    def prepare_entry(self, space_map, margin=0.0):
        angle = self.player_ship.angle
        if self.destination is not None:
            target = space_map.target_for(self.destination)
            if isinstance(target, NaturalOrbitingElement) and target.orbit_angle is not None:
                angle = (math.pi + target.orbit_angle) % constants.two_pi

        x, y = math.cos(angle), math.sin(angle)
        if abs(x) > abs(y):
            x = np.sign(x)
        else:
            y = np.sign(y)
        half_size = np.array([space_map.half_width, space_map.half_height])
        pos = -(half_size + margin * game.screen.display_size) * [x, y]
        game.instance.player.set_pos_vel(pos, np.zeros(2), angle, 0.0)

    def handle_search_key(self, event):
        if event.key in (pg.K_ESCAPE, pg.K_F6):
            self.paused = self.searching = False
            return

        if event.key == pg.K_BACKSPACE:
            self.search_text = self.search_text[:-1]
        elif event.key == pg.K_DELETE:
            self.search_text = ''
        elif event.key not in (pg.K_TAB, pg.K_RETURN):
            if event.unicode == ' ':
                if self.search_text and not self.search_text.endswith(' '):
                    self.search_text += ' '
            elif event.unicode.isascii() and event.unicode.isprintable():
                self.search_text += event.unicode.upper()

        visited = game.instance.player.visited_systems
        completion, destination = navigation.search(self.search_text, data.systems_by_upper_name, visited, self.space_map.system)
        self.search_text_color = (255, 255, 255) if completion or not self.search_text else (255, 0, 0)
        if event.key == pg.K_RETURN and destination is not None:
            self.set_destination(destination)
            self.paused = self.searching = False
        elif event.key in (pg.K_TAB, pg.K_RETURN) and completion:
            self.search_text = completion

    def handle_event(self, event):
        if event.type != pg.KEYDOWN:
            return self

        if self.searching:
            self.handle_search_key(event)
        elif event.key == pg.K_F1:
            self.paused = not self.paused
        elif not self.paused:
            if event.key == pg.K_F6:
                self.paused = self.searching = True
                self.search_text = ''
                self.search_text_color = (255, 255, 255)
            elif event.key == pg.K_m:
                self.minimap = not self.minimap
            else:
                self.set_destination(None)
                if event.key == pg.K_p and isinstance(self.space_map, PlanetarySystemMap):
                    self.autopilot_target = self.space_map.element_for(self.space_map.planet)

        return self

    def draw_search(self, camera):
        if self.paused and not self.searching:
            game.pause_sprite.draw(camera)
        elif self.searching:
            game.search_sprite.draw(camera)
            text_surf = game.search_font.render(self.search_text, True, self.search_text_color)
            display_rect = game.screen.display_rect
            text_rect = text_surf.get_rect(centerx=display_rect.centerx, centery=display_rect.centery + 4)
            game.screen.draw(text_surf, text_rect)

    def flight_bounds(self):
        return None

    def autopilot_position(self, bounds):
        raise NotImplementedError

    def get_camera(self):
        raise NotImplementedError

    def enter(self, elem):
        raise NotImplementedError

    def leave_system(self):
        raise NotImplementedError

    def draw(self, camera):
        game.screen.refresh()

        for sprite in self.background_sprites:
            sprite.draw(camera)

        for elem in self.space_map.elems:
            elem.draw(camera, self.minimap, self.paused)

        for sprite in self.npc_ships:
            sprite.draw(camera)

        self.player_ship.draw(camera)

    def update_npc_ships(self, dt):
        pos = self.player_ship.pos
        for ship in self.npc_ships.copy():
            ship.update(None, pos, dt)
            if np.linalg.norm(pos - ship.pos) > 2.0 * game.screen.display_max_dim:
                self.npc_ships.remove(ship)

    def stop_player(self):
        ship = self.player_ship
        ship.vel = np.zeros(2)
        ship.ang_vel = 0.0
        game.instance.player.set_pos_vel(ship.pos, ship.vel, ship.angle, ship.ang_vel)
        self.paused = True
        self.can_collide = False

    def check_collisions(self):
        ship = self.player_ship
        target = self.autopilot_target
        collision = False

        if self.encounter_ship is not None:
            self.npc_ships.discard(self.encounter_ship)
            self.encounter_ship = None

        for elem in self.space_map.elems:
            if pg.sprite.collide_circle(ship, elem.sprite):
                collision = True
                can_enter = self.can_collide if target is None else target.name == elem.name
                if can_enter and isinstance(elem, self.entry_type):
                    return self.enter(elem)

        for npc_ship in self.npc_ships:
            if not pg.sprite.collide_rect(ship, npc_ship):
                continue
            player_mask = pg.mask.from_surface(ship.image)
            npc_mask = pg.mask.from_surface(npc_ship.image)
            if player_mask.overlap(npc_mask, npc_ship.pos - ship.pos):
                collision = True
                if self.can_collide:
                    self.stop_player()
                    self.encounter_ship = npc_ship
                    break

        if not collision:
            self.can_collide = True

        return self

    def update(self, pressed_keys, dt):
        ship = self.player_ship
        bounds = None
        if not self.paused:
            bounds = self.flight_bounds()
            ship.update(pressed_keys, self.autopilot_position(bounds), dt)
            if self.npc_ships:
                self.update_npc_ships(dt)

        camera = self.get_camera()
        self.draw(camera)

        if not self.paused:
            if bounds is not None and np.any(np.abs(ship.pos) > bounds):
                return self.leave_system()

            mode = self.check_collisions()
            if mode is not self:
                return mode

        if self.fade is not None:
            self.fade.update(dt)

        self.draw_search(camera)

        return self


class TrueSpaceMode(SpaceMode, metaclass=ABCMeta):
    entry_type = NaturalOrbitingElement

    def __init__(self, space_map, destination, camera_margin=0.0):
        super().__init__(space_map.scale, spaces.truespace, space_map, destination)
        self.map_half_size = np.array([space_map.half_width, space_map.half_height])
        self.visible_limit = self.map_half_size + camera_margin * game.screen.display_size

    def flight_bounds(self):
        return self.visible_limit + 0.5 * max(self.player_ship.rect.size)

    def restore_position(self):
        ship = self.player_ship
        if np.any(np.abs(ship.pos) > self.flight_bounds()):
            limit = np.minimum(self.map_half_size, self.visible_limit - 0.5 * max(ship.rect.size))
            ship.pos[:] = np.clip(ship.pos, -limit, limit)
            ship.set_rect()

    def autopilot_position(self, bounds):
        if self.autopilot_target is None:
            return None
        if isinstance(self.autopilot_target, NaturalOrbitingElement):
            return self.autopilot_target.sprite.pos

        border_x, border_y = bounds
        x, y = self.player_ship.pos
        if border_x - abs(x) > border_y - abs(y):
            return np.array([x, 2 * border_y if y > 0 else -2 * border_y])
        return np.array([2 * border_x if x > 0 else -2 * border_x, y])


class SolarSystemMode(TrueSpaceMode):
    def __init__(self, system, destination=None):
        system_map = SolarSystemMap(system, game.instance.time) if isinstance(system, str) else system
        super().__init__(system_map, destination, camera_margin=0.5)
        self.system = system_map.system
        self.minimap_background_sprites = set()
        game.instance.player.visited_systems.add(self.system.name.upper())
        random.seed(helpers.deterministic_hash(self.system.name))
        sqrt_scale = math.sqrt(self.scale)
        for _ in range(int(200.0 / sqrt_scale)):
            bg_scale = 0.2 * sqrt_scale * (1.0 + random.random())
            bg_dist = 2.0 * (1.0 + random.random())
            self.background_sprites.add(backgrounds.random_truespace_background_star(bg_scale, bg_dist / self.scale))
            self.minimap_background_sprites.add(backgrounds.random_truespace_minimap_background_star(0.5 * bg_scale))
        self.fade = Fade(self.space.color, 1.0 / sqrt_scale)
        game.clock.tick()

    def get_camera(self):
        padded_pos = np.clip(self.player_ship.pos, -self.map_half_size, self.map_half_size)
        return padded_pos - 0.5 * game.screen.display_size

    def draw(self, camera):
        super().draw(camera)
        if self.minimap:
            screen = game.screen
            corner_color = np.multiply(0.5, np.add((127, 127, 127), self.space.color))
            edge_color = np.multiply(1.2, corner_color), np.multiply(0.8, corner_color)
            minimap_rect = screen.minimap_rect
            border = screen.minimap_border
            pg.draw.rect(screen.display, corner_color, minimap_rect.move(-border, border))
            pg.draw.rect(screen.display, corner_color, minimap_rect.move(border, -border))
            pg.draw.rect(screen.display, edge_color[0], minimap_rect.move(-border, -border))
            pg.draw.rect(screen.display, edge_color[1], minimap_rect.move(border, border))
            pg.draw.rect(screen.display, self.space.color, screen.minimap_rect)

            for sprite in self.minimap_background_sprites:
                sprite.draw(camera)

            for elem in self.space_map.elems:
                elem.minimap_draw(camera, self.paused)

            for sprite in self.npc_ships:
                sprite.minimap_draw(self.space_map.minimap_scale)

            self.player_ship.minimap_draw(self.space_map.minimap_scale)

    def leave_system(self):
        pos = helpers.coords_to_pos(self.system.coords)
        game.instance.player.set_pos_vel(pos, np.zeros(2), self.player_ship.angle, 0.0)
        return HyperSpaceMode(self.destination)

    def enter(self, elem):
        system_map = PlanetarySystemMap(self.system, elem.planet, game.instance.time)
        self.prepare_entry(system_map)
        self.player_ship = None
        return PlanetarySystemMode(self, system_map, elem.sprite.pos.copy(), self.destination)


class PlanetarySystemMode(TrueSpaceMode):
    def __init__(self, solar_system, planet_info, system_planet_pos, destination=None):
        self.solar_system_mode = SolarSystemMode(solar_system) if isinstance(solar_system, str) else solar_system
        self.solar_system_map = self.solar_system_mode.space_map
        self.solar_system = self.solar_system_map.system
        if isinstance(planet_info, int):
            self.planet = self.solar_system.planets[planet_info - 1]
            planetary_system_map = PlanetarySystemMap(self.solar_system, self.planet, game.instance.time)
        else:
            self.planet = planet_info.planet
            planetary_system_map = planet_info
        super().__init__(planetary_system_map, destination)
        self.system_planet_pos = system_planet_pos
        self.background_sprites = self.solar_system_mode.background_sprites
        self.fade = Fade(self.space.color, 1.0)
        game.clock.tick()

    def restore_position(self):
        super().restore_position()
        if np.any(np.abs(self.system_planet_pos) > self.solar_system_mode.map_half_size):
            self.system_planet_pos = self.solar_system_map.element_for(self.planet).sprite.pos.copy()

    def get_camera(self):
        return -0.5 * game.screen.display_size

    def leave_system(self):
        game.instance.player.set_pos_vel(self.system_planet_pos.copy(), np.zeros(2), self.player_ship.angle, 0.0)
        mode = self.solar_system_mode
        mode.reset_player()
        mode.set_destination(self.destination)
        mode.fade.counter = 0.0
        return mode

    def enter(self, elem):
        self.set_destination(None)
        self.player_ship.pos = elem.sprite.pos.copy()
        self.stop_player()
        return self


class HyperSpaceMode(SpaceMode):
    entry_type = HyperSpaceSystemElement

    def __init__(self, destination=None):
        super().__init__(1.0, spaces.hyperspace, HyperSpaceMap(), destination)
        random.seed(hash(game.instance))
        for _ in range(200):
            bg_scale = 0.25 * (1.0 + random.random())
            bg_dist = 0.5 * (1.0 + random.random())
            bg_star = backgrounds.random_hyperspace_background_star(bg_scale, bg_dist / self.scale)
            self.background_sprites.add(bg_star)
        game.clock.tick()

    def spawn_npc_ship(self):
        ship_pos = self.player_ship.pos
        for race in helpers.each(data.race_list, random.randrange(0, len(data.race_list))):
            if np.linalg.norm(ship_pos - race.soi_pos) < race.soi_radius:
                image = race.get_ship_image(self.space)
                offset = random.uniform(0.0, constants.two_pi)
                pos = ship_pos + game.screen.display_max_dim * np.array([math.cos(offset), math.sin(offset)])
                ship_data = data.ships[race.ship_name]
                thrust, ang_thrust = ship_data.thrust, ship_data.ang_thrust
                engine = NPCEngine(0.8 * thrust, 0.1 * thrust, 0.1 * thrust, ang_thrust, 0.05, 0.05)
                vel = np.zeros(2)
                angle = random.uniform(0.0, constants.two_pi)
                ship = InterceptShip(image, self.scale, pos, self.space, engine, ship_data.mass, ship_data.moi, ship_data.area, vel, angle, 0.0, race.is_ally())
                self.npc_ships.add(ship)
                break

    def autopilot_position(self, bounds):
        return None if self.autopilot_target is None else helpers.coords_to_pos(self.autopilot_target.coords)

    def get_camera(self):
        return self.player_ship.pos - 0.5 * game.screen.display_size

    def enter(self, elem):
        system_map = SolarSystemMap(elem.name, game.instance.time)
        self.prepare_entry(system_map, margin=0.25)
        return SolarSystemMode(system_map, self.destination)
