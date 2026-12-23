import math
import pygame as pg

import constants
import helpers
import spaces

from datetime import timedelta


bar_colors = {
    spaces.truespace: ((16, 26, 41), (6, 18, 29), (87, 114, 138), (5, 9, 17), (77, 150, 167)),
    spaces.hyperspace: ((78, 20, 26), (49, 10, 16), (195, 80, 88), (26, 4, 8), (233, 94, 105)),
    spaces.quasispace: ((14, 93, 38), (5, 60, 23), (90, 221, 112), (2, 35, 10), (99, 253, 133)),
}
location_color = (207, 245, 255)


def location_name(mode):
    if mode.system is None:
        return mode.space.name.capitalize()
    if mode.planet is None:
        return mode.system.name
    return mode.planet.name


def autopilot_name(mode):
    destination = mode.destination
    if destination is not None:
        if destination.location is spaces.hyperspace:
            return 'Hyperspace'
        return (destination.moon or destination.planet or destination.location).name
    if mode.autopilot_target is not None:
        return mode.autopilot_target.body.name
    return None


def autopilot_distance(mode):
    destination = mode.destination
    if destination is not None and destination.location is not mode.system:
        if destination.location is spaces.hyperspace:
            return None
        origin = mode.system.coords if mode.system is not None else helpers.pos_to_coords(mode.player_ship.pos)
        return f'{math.dist(origin, destination.location.coords):.1f}'

    target = mode.autopilot_target
    if target is not None:
        space_map = mode.space_map
        origin = mode.player_ship.pos
    elif destination is not None:
        space_map = mode.solar_system_mode.space_map
        origin = space_map.element_for(mode.planet).sprite.pos
        target = space_map.element_for(destination.planet)
    else:
        return None

    distance = math.dist(space_map.orbital_coords(origin), space_map.orbital_coords(target.sprite.pos))
    unit = 'ER' if space_map.planet is not None else 'AU'
    if 0.0 < distance < 0.1:
        return f'{distance:.1g} {unit}'
    return f'{distance:.1f} {unit}'


def coordinates(mode):
    if mode.system is None:
        x, y = helpers.pos_to_coords(mode.player_ship.pos)
        x = round(float(x), 1) or 0.0
        y = round(float(y), 1) or 0.0
    else:
        x, y = mode.system.coords
    return f'{x:05.1f} : {y:05.1f}'


class HUD:
    def __init__(self, display):
        self.display = display
        width, height = display.get_size()
        size = max(10, round(min(width / 44, height / 34)))
        self.font = pg.font.SysFont('Consolas', size, bold=True)
        self.bar_height = self.font.get_height() + 2 * (size // 5)
        self.top_bar = pg.Surface((width, self.bar_height), pg.SRCALPHA)
        self.bottom_bar = pg.Surface((width, self.bar_height), pg.SRCALPHA)
        self.state = None

    def draw(self, mode, days):
        name = autopilot_name(mode)
        if mode.searching:
            name = f'> {mode.search_text}_'
            color = (255, 255, 255) if mode.search_valid else (255, 104, 104)
        elif name is None:
            name = location_name(mode)
            color = location_color
        else:
            distance = autopilot_distance(mode)
            if distance is not None:
                name = f'{name} ({distance})'
            color = (190, 107, 42) if pg.time.get_ticks() // 500 % 2 else (255, 224, 113)
        status = 'PAUSED' if mode.paused else None
        self.draw_bars(mode, days, name, color, status)

    def draw_arrival(self, arrival, days):
        self.draw_bars(arrival.flight, days, arrival.body.name, location_color, arrival.status)

    def draw_bars(self, mode, days, name, color, status):
        state = name, color, coordinates(mode), days, mode.space, status
        if state != self.state:
            self.render(*state)
            self.state = state
        self.display.blit(self.top_bar, (0, 0))
        self.display.blit(self.bottom_bar, (0, self.display.get_height() - self.bar_height))

    def render(self, name, color, coords, days, space, status):
        width, height = self.top_bar.get_size()
        half = height // 2
        y = half + height // 16 - 1
        background, inset, outline, shadow, divider = bar_colors[space]
        for bar, border, edge in ((self.top_bar, height - 2, height - 1), (self.bottom_bar, 1, 0)):
            bar.fill((*background, 225))
            pg.draw.line(bar, outline, (0, border), (width, border))
            pg.draw.line(bar, shadow, (0, edge), (width, edge))

        date = constants.start_date + timedelta(days=days)
        calendar = self.font.render(date.strftime('%d %b %Y').upper(), True, (255, 216, 149))
        self.top_bar.blit(calendar, calendar.get_rect(midright=(width - half, y)))

        position = self.font.render(status or coords, True, (114, 239, 231))
        span = self.font.size(coords)[0] // 2 + height
        label = self.font.render(name.upper(), True, color)
        available = max(1, width - calendar.get_width() - 2 * (span + height))
        if label.get_width() > available:
            label = pg.transform.smoothscale(label, (available, label.get_height()))
        self.top_bar.blit(label, label.get_rect(midleft=(half, y)))

        x = max(width // 2, label.get_width() + height + span)
        self.top_bar.fill((*inset, 240), (x - span, 0, 2 * span, height - 2))
        for edge in (x - span, x + span):
            pg.draw.line(self.top_bar, divider, (edge, 0), (edge, height - 2))
        self.top_bar.blit(position, position.get_rect(center=(x, y)))
