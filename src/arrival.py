import math
import numpy as np
import pygame as pg

import backgrounds
import constants
import data
import game


atmosphere_colors = {
    'Blue': (69, 144, 186),
    'Cyan': (69, 193, 197),
    'Green': (88, 189, 108),
    'Orange': (222, 137, 64),
    'Purple': (187, 88, 183),
    'Red': (215, 77, 69),
    'Violet': (137, 99, 218),
    'White': (210, 220, 228),
    'Yellow': (223, 199, 76),
}


def quantity(value):
    if 0.0 < value < 0.1:
        return f'{value:.2g}'
    return f'{value:.2f}'


def warning_color(value, yellow_above, red_above):
    if value > red_above:
        return 255, 80, 80
    if value > yellow_above:
        return 255, 224, 64
    return None


def class_reading(name, level):
    if level is None:
        return name, 'None', '', None
    return name, f'Class {level}', '', warning_color(level, 2, 5)


def readings(body):
    celsius = body.temperature - 273.15
    weather, tectonics = body.weather, body.tectonics
    if body.type_name == 'Gas Giant':
        atmosphere, unit = 'Super Thick', ''
        tectonics = None
    elif body.atmosphere < 0.0001:
        atmosphere = 'None' if body.atmosphere == 0.0 else 'Trace'
        unit = ''
        weather = None
    else:
        atmosphere, unit = quantity(body.atmosphere), 'atm'

    left = [
        ('Orbital radius', quantity(body.orbit), 'ER' if body.is_moon else 'AU', None),
        ('Atmosphere', atmosphere, unit, None),
        ('Temperature', str(round(celsius)), '°C', warning_color(celsius, 100, 350)),
        class_reading('Weather', weather),
        class_reading('Tectonics', tectonics),
    ]
    right = [
        ('Mass', quantity(body.mass), '× Earth', None),
        ('Radius', quantity(body.radius), '× Earth', None),
        ('Surface gravity', quantity(body.gravity), 'g', None),
        ('Day length', quantity(body.day), 'd', None),
        ('Axial tilt', f'{body.tilt:g}°', '', None),
    ]
    return left, right


def render_atmosphere(body, radius, guide):
    opacity = math.tanh(body.atmosphere ** constants.inv_3 / 3.0)
    offset = np.arange(-guide, guide, dtype=np.float32) + 0.5
    distance = np.hypot(offset[:, None], offset)
    intensity = np.clip((guide - distance) / (guide - radius), 0.0, 1.0)
    glow = pg.Surface((2 * guide, 2 * guide), pg.SRCALPHA)
    color = data.planet_types[body.type_name].color
    if color == 'Rainbow':
        angle = np.arctan2(offset[None, :], offset[:, None])
        rgb = pg.surfarray.pixels3d(glow)
        for i in range(3):
            rgb[:, :, i] = 136 + 80 * np.cos(angle - i * constants.two_pi / 3.0)
    else:
        glow.fill(atmosphere_colors[color])
    pg.surfarray.pixels_alpha(glow)[:] = np.rint(255 * opacity * intensity ** 2)
    return glow


def draw_body(surface, elem, diameter):
    body = elem.body
    center = surface.get_rect().center
    radius = diameter // 2
    guide = radius + max(1, diameter // 16)
    if body.atmosphere > 0.0 and body.type_name != 'Gas Giant':
        glow = render_atmosphere(body, radius, guide)
        surface.blit(glow, glow.get_rect(center=center))

    image = pg.transform.rotozoom(elem.image, -body.tilt, diameter / elem.image.get_width())
    surface.blit(image, image.get_rect(center=center))

    pg.draw.circle(surface, (39, 75, 95), center, guide, 1)
    length = max(2, diameter // 60)
    for i in range(4):
        angle = body.tilt * constants.rads + i * constants.pi_2
        direction = np.array([math.cos(angle), math.sin(angle)])
        start = np.rint(center + (guide - length) * direction)
        end = np.rint(center + (guide + length) * direction)
        pg.draw.line(surface, (101, 183, 198), start, end)


def render_value(value, unit, color, value_font, unit_font):
    number = value_font.render(value, True, color or (222, 242, 255))
    if not unit:
        return number

    suffix = unit_font.render(unit, True, color or (114, 239, 231))
    x = number.get_width() + value_font.size(' ')[0] // 2
    line = pg.Surface((x + suffix.get_width(), number.get_height()), pg.SRCALPHA)
    line.blit(number, (0, 0))
    line.blit(suffix, (x, value_font.get_ascent() - unit_font.get_ascent()))
    return line


def draw_readings(surface, body, spacing):
    width, height = surface.get_size()
    label_font = pg.font.SysFont('Consolas', max(9, round(spacing * 0.19)), bold=True)
    value_font = pg.font.SysFont('Consolas', max(12, round(spacing * 0.32)), bold=True)
    unit_font = pg.font.SysFont('Consolas', max(9, round(spacing * 0.21)))
    margin = width // 20
    column_width = round(width * 0.22)
    for right, column in enumerate(readings(body)):
        x = width - margin - column_width if right else margin
        for i, (name, value, unit, color) in enumerate(column):
            y = height // 2 + (i - 2) * spacing
            label = label_font.render(name.upper(), True, (154, 187, 211))
            reading = render_value(value, unit, color, value_font, unit_font)
            top = y - (label.get_height() + reading.get_height()) // 2
            for line in (label, reading):
                if line.get_width() > column_width:
                    line = pg.transform.smoothscale(line, (column_width, line.get_height()))
                left = x + column_width - line.get_width() if right else x
                surface.blit(line, (left, top))
                top += line.get_height()
            if i:
                line_y = y - spacing // 2
                pg.draw.line(surface, (35, 62, 80), (x, line_y), (x + column_width, line_y))


def render_background(sprites, camera):
    surface = pg.Surface(game.screen.display_rect.size)
    backgrounds.draw(surface, sprites, camera)
    surface.fill((54, 64, 78), special_flags=pg.BLEND_RGB_MULT)
    surface.fill((4, 10, 18), special_flags=pg.BLEND_RGB_ADD)
    return surface


def draw_homeworld(surface, elem):
    size = round(0.8 * min(game.screen.view_rect.size))
    image = pg.transform.smoothscale(elem.sprite.image, (size, size))
    surface.blit(image, image.get_rect(center=surface.get_rect().center))


def render(elem, sprites, camera):
    surface = render_background(sprites, camera)
    width, height = game.screen.view_rect.size
    draw_body(surface, elem, round(min(0.36 * width, 0.56 * height)))
    draw_readings(surface, elem.body, round(min(0.12 * width, 0.155 * height)))
    return surface
