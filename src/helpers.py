import hashlib
import math
import numpy as np
import pickle

import constants


roman_numerals = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX']


def to_letter(x):
    return chr(64 + x)


def rect_edge(direction, half_size):
    return direction / np.max(np.abs(direction) / half_size)


def extended_mod(x, y, extension):
    return (x + extension) % (y + 2 * extension) - extension


def coords_to_pos(coords):
    return constants.hyperspace_coord_scale * np.array([coords[0], -coords[1]])


def pos_to_coords(pos):
    return np.array([pos[0], -pos[1]]) / constants.hyperspace_coord_scale


def orbit_angle(parent, body, time):
    rate = constants.MOON_ORBIT_RAD_PER_DAY if body.is_moon else constants.PLANET_ORBIT_RAD_PER_DAY
    return body.initial_angle + body.direction * rate * time * math.sqrt(parent.mass / body.orbit ** 3)


def au_scale(star_radius):
    return 4.0 * star_radius ** 0.125


def planet_scales(star_radius, orbit, radius):
    orbit_scale = au_scale(star_radius) * orbit ** constants.inv_3
    radius_scale = (7.16 + radius) / 43.92
    return orbit_scale, radius_scale


def central_planet_scale(planet_radius):
    return (7.16 + planet_radius) / 32.94


def er_scale(planet_radius):
    return 0.275 * central_planet_scale(planet_radius)


def moon_scales(planet_radius, orbit, radius):
    orbit_scale = er_scale(planet_radius) * math.sqrt(orbit)
    radius_scale = (7.16 + planet_radius) * (0.56 + radius / planet_radius) / 72.0
    return orbit_scale, radius_scale


def temperature_color(temperature):
    celsius = temperature - 273.15
    if celsius < -150.0:
        return 0x00, 0x3f, 0xef
    elif celsius < -100.0:
        return 0x1f, 0x5f, 0xcf
    elif celsius < -50.0:
        return 0x3f, 0x7f, 0xaf
    elif celsius < 0.0:
        return 0x5f, 0x9f, 0x8f
    elif celsius < 75.0:
        return 0x5f, 0xbf, 0x5f
    elif celsius < 150.0:
        return 0xbf, 0x9f, 0x3f
    elif celsius < 225.0:
        return 0xdf, 0x1f, 0x1f
    elif celsius < 300.0:
        return 0xef, 0x3f, 0x1f
    else:
        return 0xff, 0x5f, 0x1f


def each(seq, start):
    for i in range(start - len(seq), start):
        yield seq[i]


def deterministic_hash(value):
    return int.from_bytes(hashlib.sha1(pickle.dumps(value)).digest(), byteorder='little', signed=False)
