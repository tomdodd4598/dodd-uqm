import math
import pygame as pg

import constants
import helpers
import spaces

from datetime import timedelta


background_colors = {
    spaces.truespace: ((16, 26, 41), (6, 18, 29)),
    spaces.hyperspace: ((66, 22, 30), (40, 11, 19)),
    spaces.quasispace: ((10, 48, 34), (4, 30, 20)),
}


def location_name(mode):
    if mode.system is None:
        return mode.space.name.capitalize()
    if mode.planet is None:
        return mode.system.name
    if mode.ignored_element is not None:
        return mode.ignored_element.body.name
    return mode.planet.name


def autopilot_name(mode):
    destination = mode.destination
    if destination is not None:
        return (destination.moon or destination.planet or destination.system).name
    if mode.autopilot_target is not None:
        return mode.autopilot_target.body.name
    return None


def autopilot_distance(mode):
    destination = mode.destination
    if destination is None or destination.system is mode.system:
        return None
    origin = mode.system.coords if mode.system is not None else helpers.pos_to_coords(mode.player_ship.pos)
    return math.dist(origin, destination.system.coords)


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
            color = (207, 235, 255)
        else:
            distance = autopilot_distance(mode)
            if distance is not None:
                name = f'{name} ({distance:.1f})'
            color = (190, 107, 42) if pg.time.get_ticks() // 500 % 2 else (255, 224, 113)
        state = name, color, coordinates(mode), days, mode.space, mode.paused
        if state != self.state:
            self.render(*state)
            self.state = state
        self.display.blit(self.top_bar, (0, 0))
        self.display.blit(self.bottom_bar, (0, self.display.get_height() - self.bar_height))

    def render(self, name, color, coords, days, space, paused):
        width, height = self.top_bar.get_size()
        half = height // 2
        y = half + height // 16 - 1
        background, inset = background_colors[space]
        for bar, border, edge in ((self.top_bar, height - 2, height - 1), (self.bottom_bar, 1, 0)):
            bar.fill((*background, 225))
            pg.draw.line(bar, (87, 114, 138), (0, border), (width, border))
            pg.draw.line(bar, (5, 9, 17), (0, edge), (width, edge))

        date = constants.start_date + timedelta(days=days)
        calendar = self.font.render(date.strftime('%d %b %Y').upper(), True, (255, 216, 149))
        self.top_bar.blit(calendar, calendar.get_rect(midright=(width - half, y)))

        position = self.font.render('PAUSED' if paused else coords, True, (114, 239, 231))
        span = self.font.size(coords)[0] // 2 + height
        label = self.font.render(name.upper(), True, color)
        available = max(1, width - calendar.get_width() - 2 * (span + height))
        if label.get_width() > available:
            label = pg.transform.smoothscale(label, (available, label.get_height()))
        self.top_bar.blit(label, label.get_rect(midleft=(half, y)))

        x = max(width // 2, label.get_width() + height + span)
        self.top_bar.fill((*inset, 240), (x - span, 0, 2 * span, height - 2))
        for edge in (x - span, x + span):
            pg.draw.line(self.top_bar, (77, 150, 167), (edge, 0), (edge, height - 2))
        self.top_bar.blit(position, position.get_rect(center=(x, y)))
