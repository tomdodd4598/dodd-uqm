import math
import numpy as np
import pygame as pg
import random

import backgrounds
import constants
import data
import game
import helpers
import navigation
import spaces

from engines import Engine
from fades import Fade
from maps import HyperSpaceMap, SolarSystemMap, PlanetarySystemMap
from maps import HyperSpaceSystemElement, PlanetElement, OrbitingElement
from ships import InterceptShip


class SpaceMode:
    def __init__(self, space, space_map, destination):
        game.screen.background_color = space.color
        self.fade = None
        self.npc_ships = set()
        self.encounter_ship = None

        self.space = space
        self.space_map = space_map
        self.system = space_map.system
        self.planet = space_map.planet
        self.scale = space_map.scale
        self.player_ship = game.instance.player.get_ship(self.scale, self.space)
        self.ignored_element = None
        self.minimap = False
        self.paused = False

        self.set_destination(destination)
        self.searching = False
        self.search_text = ''
        self.search_text_color = (255, 255, 255)

    def set_destination(self, destination):
        body = destination.next_body(self.system, self.planet) if destination else None
        self.destination = destination if body is not None else None
        self.autopilot_target = self.space_map.element_for(body) if body is not None else None

    def place_player(self, elem, angle):
        self.ignored_element = elem
        self.player_ship.set_pos_vel(elem.sprite.pos.copy(), np.zeros(2), angle, 0.0)

    def restore_position(self):
        if self.outside_map_bounds():
            ship = self.player_ship
            camera = self.get_camera()
            rect = ship.rect_blit(camera).clamp(game.screen.display_rect)
            ship.pos[:] = camera + rect.center
            ship.set_rect()
        self.ignored_element = next(self.colliding_elements(), None)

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
        completion, destination = navigation.search(self.search_text, data.systems_by_upper_name, visited, self.system)
        self.search_text_color = (255, 255, 255) if completion or not self.search_text else (255, 0, 0)
        if event.key == pg.K_RETURN and destination is not None:
            self.set_destination(destination)
            self.paused = self.searching = False
        elif event.key in (pg.K_TAB, pg.K_RETURN) and completion:
            self.search_text = completion

    def handle_event(self, event):
        if event.type != pg.KEYDOWN:
            return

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
                if event.key == pg.K_p and self.planet is not None:
                    self.autopilot_target = self.space_map.element_for(self.planet)

    def draw_search(self, camera):
        if self.paused and not self.searching:
            game.pause_sprite.draw(camera)
        elif self.searching:
            game.search_sprite.draw(camera)
            text_surf = game.search_font.render(self.search_text, True, self.search_text_color)
            display_rect = game.screen.display_rect
            text_rect = text_surf.get_rect(centerx=display_rect.centerx, centery=display_rect.centery + 4)
            game.screen.draw(text_surf, text_rect)

    def outside_map_bounds(self):
        return False

    def autopilot_position(self):
        if self.autopilot_target is not None:
            return self.autopilot_target.sprite.pos
        if self.destination is None:
            return None

        border_x, border_y = self.space_map.half_size
        x, y = self.player_ship.pos
        if border_x - abs(x) > border_y - abs(y):
            return np.array([x, 2 * border_y if y > 0 else -2 * border_y])
        return np.array([2 * border_x if x > 0 else -2 * border_x, y])

    def get_camera(self):
        raise NotImplementedError

    def enter(self, elem):
        raise NotImplementedError

    def leave_system(self):
        raise NotImplementedError

    def draw(self, camera):
        game.screen.refresh()

        backgrounds.draw(self.background_sprites, camera)

        for elem in self.space_map.visible_elements(camera):
            elem.draw(camera)

        for sprite in self.npc_ships:
            sprite.draw(camera)

        self.player_ship.draw(camera)

    def update_npc_ships(self, dt):
        pos = self.player_ship.pos
        for ship in self.npc_ships.copy():
            ship.autopilot_update(pos, dt)
            if np.linalg.norm(pos - ship.pos) > 2.0 * game.screen.display_max_dim:
                self.npc_ships.remove(ship)

    def colliding_elements(self):
        ship = self.player_ship
        for elem in self.space_map.collision_candidates(ship):
            if isinstance(elem, self.entry_type) and pg.sprite.collide_circle(ship, elem.sprite):
                yield elem

    def check_collisions(self):
        ship = self.player_ship
        target = self.autopilot_target
        manual = target is None and self.destination is None

        if self.encounter_ship is not None:
            self.npc_ships.discard(self.encounter_ship)
            self.encounter_ship = None

        if self.ignored_element is not None and not pg.sprite.collide_circle(ship, self.ignored_element.sprite):
            self.ignored_element = None

        for elem in self.colliding_elements():
            if target is elem or (manual and elem is not self.ignored_element):
                return self.enter(elem)

        for npc_ship in self.npc_ships:
            if not pg.sprite.collide_rect(ship, npc_ship):
                continue
            if pg.sprite.collide_mask(ship, npc_ship) is not None:
                ship.vel[:] = 0.0
                ship.ang_vel = 0.0
                self.paused = True
                self.encounter_ship = npc_ship
                break

        return self

    def update(self, pressed_keys, dt):
        mode = self
        if not self.paused and dt > 0.0:
            partial_ticks = math.ceil(dt * constants.min_tick_rate)
            physics_dt = dt / partial_ticks
            for _ in range(partial_ticks):
                self.player_ship.update(pressed_keys, self.autopilot_position(), physics_dt)
                if self.npc_ships:
                    self.update_npc_ships(physics_dt)
                mode = self.leave_system() if self.outside_map_bounds() else self.check_collisions()
                if mode is not self or self.paused:
                    break

        camera = mode.get_camera()
        mode.draw(camera)
        if not mode.paused and mode.system is not None:
            mode.space_map.draw_highlights(camera, pressed_keys, mode.minimap)
        if mode.fade is not None:
            mode.fade.update(dt)
        game.screen.hud.draw(mode, game.instance.time)
        mode.draw_search(camera)
        return mode


class TrueSpaceMode(SpaceMode):
    entry_type = PlanetElement

    def __init__(self, space_map, destination):
        super().__init__(spaces.truespace, space_map, destination)
        self.camera_limit = space_map.half_size - 0.5 * game.screen.display_size

    def prepare_entry(self, angle, margin=0.0):
        if isinstance(self.autopilot_target, OrbitingElement):
            direction = -self.autopilot_target.sprite.pos
            angle = math.atan2(direction[1], direction[0]) % constants.two_pi
        else:
            direction = np.array([math.cos(angle), math.sin(angle)])

        limit = self.space_map.half_size - margin * game.screen.display_size
        pos = -helpers.rect_edge(direction, limit)
        self.player_ship.set_pos_vel(pos, np.zeros(2), angle, 0.0)

    def get_camera(self):
        center = np.clip(self.player_ship.pos, -self.camera_limit, self.camera_limit)
        return center - game.screen.display_center

    def outside_map_bounds(self):
        rect = self.player_ship.rect_blit(self.get_camera())
        return not rect.colliderect(game.screen.display_rect)


class SolarSystemMode(TrueSpaceMode):
    def __init__(self, system_map, destination=None):
        super().__init__(system_map, destination)
        game.instance.player.visited_systems.add(self.system.name.upper())
        self.background_sprites, self.minimap_background_sprites = backgrounds.truespace_stars(self.system.name, self.scale)
        self.fade = Fade(self.space.color, 1.0 / math.sqrt(self.scale))
        game.clock.tick()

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

            backgrounds.draw(self.minimap_background_sprites, camera)

            for elem in self.space_map.elems:
                elem.minimap_draw(camera)

            for sprite in self.npc_ships:
                sprite.minimap_draw(self.space_map)

            self.player_ship.minimap_draw(self.space_map)

    def leave_system(self):
        mode = HyperSpaceMode(self.destination)
        mode.place_player(mode.space_map.element_for(self.system), self.player_ship.angle)
        return mode

    def enter(self, elem):
        system_map = PlanetarySystemMap(self.system, elem.body, game.instance.time)
        mode = PlanetarySystemMode(self, system_map, self.destination)
        mode.prepare_entry(self.player_ship.angle)
        return mode


class PlanetarySystemMode(TrueSpaceMode):
    def __init__(self, solar_system_mode, planetary_system_map, destination=None):
        super().__init__(planetary_system_map, destination)
        self.solar_system_mode = solar_system_mode
        self.background_sprites = solar_system_mode.background_sprites
        self.fade = Fade(self.space.color, 1.0)
        game.clock.tick()

    def leave_system(self):
        mode = self.solar_system_mode
        mode.place_player(mode.space_map.element_for(self.planet), self.player_ship.angle)
        mode.set_destination(self.destination)
        mode.fade.counter = 0.0
        return mode

    def enter(self, elem):
        self.set_destination(None)
        self.place_player(elem, self.player_ship.angle)
        self.paused = True
        return self


class HyperSpaceMode(SpaceMode):
    entry_type = HyperSpaceSystemElement

    def __init__(self, destination=None):
        super().__init__(spaces.hyperspace, HyperSpaceMap(), destination)
        self.background_sprites = backgrounds.hyperspace_stars(self.scale)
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
                engine = Engine(0.8 * thrust, 0.1 * thrust, 0.1 * thrust, ang_thrust, 0.05, 0.05)
                angle = random.uniform(0.0, constants.two_pi)
                ship = InterceptShip(image, self.scale, pos, self.space, engine, ship_data, angle, race.is_ally())
                self.npc_ships.add(ship)
                break

    def get_camera(self):
        return self.player_ship.pos - game.screen.display_center

    def enter(self, elem):
        system_map = SolarSystemMap(elem.body, game.instance.time)
        mode = SolarSystemMode(system_map, self.destination)
        mode.prepare_entry(self.player_ship.angle, margin=0.25)
        return mode
