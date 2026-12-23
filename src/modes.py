import math
import numpy as np
import pygame as pg
import random

import arrival
import backgrounds
import constants
import data
import game
import helpers
import keys
import navigation
import quasispace
import spaces

from engines import Engine
from fades import Fade
from locations import Portal
from maps import HyperSpaceMap, QuasiSpaceMap, SolarSystemMap, PlanetarySystemMap
from maps import InterstellarElement, PlanetElement, OrbitingElement
from ships import InterceptShip


class SpaceMode:
    def __init__(self, space, space_map, destination):
        self.fade = None
        self.transition = None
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
        self.search_text = None
        self.search_valid = True

    @property
    def searching(self):
        return self.search_text is not None

    def set_destination(self, destination):
        body = destination.next_body(self.space, self.system, self.planet) if destination else None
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

    def search(self, text):
        visited = game.instance.player.visited_systems
        return navigation.search(text, data.systems_by_upper_name, visited, self.system, self.planet)

    def update_search(self):
        completion, destination = self.search(self.search_text)
        self.search_valid = bool(completion) or not self.search_text
        return completion, destination

    def change_date(self, days):
        game.instance.time += days
        self.space_map.set_time(game.instance.time)
        if self.ignored_element is not None:
            self.ignored_element = self.space_map.element_for(self.ignored_element.body)
        if self.autopilot_target is not None:
            self.autopilot_target = self.space_map.element_for(self.autopilot_target.body)

    def handle_search_key(self, event):
        if event.key in (pg.K_ESCAPE, pg.K_F6):
            self.search_text = None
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

        completion, destination = self.update_search()
        if event.key == pg.K_RETURN and destination is not None:
            self.set_destination(destination)
            self.search_text = None
        elif event.key in (pg.K_TAB, pg.K_RETURN) and completion:
            self.search_text = completion

    def handle_event(self, event):
        if event.type != pg.KEYDOWN:
            return self

        if event.key == pg.K_F1:
            self.paused = not self.paused
        elif self.paused and event.key in (pg.K_PAGEUP, pg.K_PAGEDOWN):
            self.change_date(1 if event.key == pg.K_PAGEUP else -1)
        elif self.searching:
            self.handle_search_key(event)
        elif event.key == pg.K_F6:
            self.search_text = ''
            self.search_valid = True
        elif not self.paused:
            if event.key == pg.K_m:
                self.minimap = not self.minimap
            elif event.key == pg.K_p and self.planet is not None:
                self.destination = None
                self.autopilot_target = self.space_map.element_for(self.planet)
            elif event.key in keys.manual_controls:
                self.set_destination(None)
        return self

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
        return self.camera_at(self.player_ship.pos)

    def camera_at(self, pos):
        return pos - game.screen.display_center

    def enter(self, elem):
        raise NotImplementedError

    def leave_system(self):
        raise NotImplementedError

    def animate(self, camera, dt):
        view = game.screen.display_rect.move(*camera)
        self.space_map.animate(view, dt)
        for ship in self.npc_ships:
            ship.animate(dt, ship is not self.encounter_ship and view.collidepoint(ship.rect.center))

    def draw_scene(self, camera):
        backgrounds.draw(game.screen.display, self.background_sprites, camera)

        for elem in self.space_map.visible_elements(camera):
            elem.draw(camera)

        for sprite in self.npc_ships:
            sprite.draw(camera)

    def draw(self, camera):
        self.draw_scene(camera)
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
                transition = ShipTransition.approach(self, elem)
                mode = self.enter(elem)
                mode.transition = transition
                return mode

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
        if self.searching:
            pressed_keys = None
        if self.transition is None and not self.paused and dt > 0.0:
            partial_ticks = math.ceil(dt * constants.min_tick_rate)
            physics_dt = dt / partial_ticks
            for _ in range(partial_ticks):
                self.player_ship.update(pressed_keys, self.autopilot_position(), physics_dt)
                if self.npc_ships:
                    self.update_npc_ships(physics_dt)
                if self.outside_map_bounds():
                    mode = self.leave_system()
                    mode.transition = ShipTransition()
                else:
                    mode = self.check_collisions()
                if mode is not self or self.paused:
                    break

        if mode is not self:
            if not isinstance(mode, SpaceMode):
                return mode.update(pressed_keys, 0.0)
            mode.search_text = self.search_text
            if mode.searching:
                mode.update_search()

        if mode.transition is not None:
            if mode.transition.update(mode, dt if mode is self else 0.0):
                return mode
            mode.transition = None

        camera = mode.get_camera()
        mode.animate(camera, dt)
        mode.draw(camera)
        if pressed_keys is not None and mode.system is not None:
            mode.space_map.draw_highlights(camera, pressed_keys, mode.minimap)
        if mode.fade is not None:
            mode.fade.update(dt)
        game.screen.hud.draw(mode, game.instance.time)
        return mode


class ShipTransition:
    duration = 0.6

    def __init__(self):
        self.departure = None
        self.course = None
        self.elapsed = 0.0

    @classmethod
    def approach(cls, departure, target):
        transition = cls()
        transition.departure = departure
        transition.start = departure.player_ship.pos.copy()
        transition.offset = target.sprite.pos - transition.start
        return transition

    def update(self, arrival, dt):
        if isinstance(arrival, SpaceMode):
            course = arrival.autopilot_target or arrival.destination
            if course is not None and course is not self.course:
                ship = arrival.player_ship
                dx, dy = arrival.autopilot_position() - ship.pos
                if dx or dy:
                    angle = math.atan2(dy, dx) % constants.two_pi
                    ship.set_pos_vel(ship.pos, ship.vel, angle, 0.0)
            self.course = course

        self.elapsed += dt
        if self.departure is not None and self.elapsed >= self.duration:
            if not isinstance(arrival, InterstellarMode):
                return False
            self.departure = None
            self.elapsed -= self.duration

        if self.departure is not None:
            mode = self.departure
            progress = self.elapsed / self.duration
            pos = self.start + progress * progress * (3.0 - 2.0 * progress) * self.offset
        elif self.elapsed < self.duration:
            mode = arrival
            progress = 1.0 - self.elapsed / self.duration
            pos = mode.player_ship.pos
        else:
            return False

        ship = mode.player_ship
        camera = mode.camera_at(pos)
        mode.animate(camera, dt)
        mode.draw_scene(camera)

        angle = ship.angle * constants.degs
        if isinstance(mode, InterstellarMode):
            turns = (2.0 if self.departure else -2.0) * progress ** 2
            angle += 360.0 * turns
        scale = math.cos(constants.pi_2 * progress)
        if scale * ship.base_image.get_width() >= 1.0:
            image = pg.transform.rotozoom(ship.base_image, -angle, scale)
            game.screen.draw(image, image.get_rect(center=np.rint(pos - camera)))
        game.screen.hud.draw(mode, game.instance.time)
        return True


class TrueSpaceMode(SpaceMode):
    entry_type = PlanetElement

    def __init__(self, space_map, destination):
        super().__init__(spaces.truespace, space_map, destination)
        self.camera_limit = space_map.half_size - 0.5 * game.screen.display_size

    def prepare_entry(self, angle, margin=0.0):
        screen = game.screen
        ship = self.player_ship
        limit = self.space_map.half_size - margin * screen.display_size
        limit[1] -= screen.view_rect.top
        if self.planet is not None:
            clearance = ship.radius + self.space_map.element_for(self.planet).sprite.radius + 1
            limit[1] = max(clearance, limit[1] - 0.5 * ship.base_image.get_height() - 1)

        if isinstance(self.autopilot_target, OrbitingElement):
            target = self.autopilot_target.sprite
            pos = helpers.rect_edge(target.pos, limit)
            if math.hypot(*pos) <= math.hypot(*target.pos) + ship.radius + target.radius:
                pos = -pos
            angle = math.atan2(-pos[1], -pos[0]) % constants.two_pi
        else:
            direction = np.array([math.cos(angle), math.sin(angle)])
            pos = -helpers.rect_edge(direction, limit)

        ship.set_pos_vel(pos, np.zeros(2), angle, 0.0)
        self.ignored_element = next(self.colliding_elements(), None)

    def camera_at(self, pos):
        return super().camera_at(np.clip(pos, -self.camera_limit, self.camera_limit))

    def outside_map_bounds(self):
        rect = self.player_ship.rect_blit(self.get_camera())
        return not rect.colliderect(game.screen.display_rect)


class SolarSystemMode(TrueSpaceMode):
    def __init__(self, system_map, destination=None):
        super().__init__(system_map, destination)
        game.instance.player.visited_systems.add(self.system.name.upper())
        self.background_sprites, self.minimap_background_sprites = backgrounds.truespace_background(self.system, self.scale)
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

            backgrounds.draw(screen.display, self.minimap_background_sprites, camera)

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

    def change_date(self, days):
        super().change_date(days)
        self.solar_system_mode.space_map.set_time(game.instance.time)

    def leave_system(self):
        mode = self.solar_system_mode
        mode.place_player(mode.space_map.element_for(self.planet), self.player_ship.angle)
        mode.set_destination(self.destination)
        mode.fade.counter = 0.0
        return mode

    def enter(self, elem):
        return OrbitMode(self, elem)


class ArrivalMode:
    def __init__(self, flight, elem):
        self.flight = flight
        self.body = elem.body
        self.transition = None
        flight.search_text = None
        flight.set_destination(None)
        flight.place_player(elem, flight.player_ship.angle)
        flight.fade = None

    def handle_event(self, event):
        if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
            self.flight.transition = ShipTransition()
            return self.flight
        return self

    def draw_scene(self, dt):
        game.screen.draw(self.scene, (0, 0))

    def update(self, pressed_keys, dt):
        if self.transition is not None:
            if self.transition.update(self, dt):
                return self
            self.transition = None
        self.draw_scene(dt)
        game.screen.hud.draw_arrival(self, game.instance.time)
        return self


class OrbitMode(ArrivalMode):
    status = 'IN ORBIT'

    def __init__(self, flight, elem):
        super().__init__(flight, elem)
        self.scene = arrival.render(elem, flight.background_sprites, flight.get_camera())


class HomeworldMode(ArrivalMode):
    status = 'HOMEWORLD'

    def __init__(self, flight, elem):
        super().__init__(flight, elem)
        self.scene = arrival.render_background(flight.background_sprites, flight.get_camera())
        arrival.draw_homeworld(self.scene, elem)


class FalayMode(ArrivalMode):
    status = '???'

    def __init__(self, flight, elem):
        super().__init__(flight, elem)
        self.elem = elem
        self.background = pg.Surface(game.screen.display_rect.size)
        self.background.fill(flight.space.color)
        backgrounds.draw(self.background, flight.background_sprites, flight.get_camera())
        self.scene = self.background.copy()
        self.frame = None

    def draw_scene(self, dt):
        self.elem.animation.update(dt, True)
        if self.frame is not self.elem.animation.frame:
            self.frame = self.elem.animation.frame
            self.elem.animation.apply(self.elem.sprite)
            self.scene.blit(self.background, (0, 0))
            arrival.draw_homeworld(self.scene, self.elem)
        super().draw_scene(dt)


class InterstellarMode(SpaceMode):
    entry_type = InterstellarElement

    def __init__(self, space, space_map, destination=None):
        super().__init__(space, space_map, destination)
        self.background_sprites = backgrounds.interstellar_stars(space, self.scale)
        game.clock.tick()

    def draw_scene(self, camera):
        game.screen.refresh(self.space.color)
        super().draw_scene(camera)

    def traverse(self, portal, mode):
        pos = helpers.coords_to_pos(portal.destination_coords)
        mode.player_ship.set_pos_vel(pos, np.zeros(2), self.player_ship.angle, 0.0)
        mode.restore_position()
        return mode


class HyperSpaceMode(InterstellarMode):
    def __init__(self, destination=None):
        super().__init__(spaces.hyperspace, HyperSpaceMap(), destination)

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

    def enter(self, elem):
        if isinstance(elem.body, Portal):
            return self.traverse(elem.body, QuasiSpaceMode())
        system_map = SolarSystemMap(elem.body, game.instance.time)
        mode = SolarSystemMode(system_map, self.destination)
        mode.prepare_entry(self.player_ship.angle, margin=0.25)
        return mode


class QuasiSpaceMode(InterstellarMode):
    def __init__(self):
        super().__init__(spaces.quasispace, QuasiSpaceMap())

    def search(self, text):
        homeworld = quasispace.falay
        return navigation.search(text, {homeworld.name.upper(): homeworld})

    def enter(self, elem):
        if isinstance(elem.body, Portal):
            return self.traverse(elem.body, HyperSpaceMode())
        return FalayMode(self, elem)
