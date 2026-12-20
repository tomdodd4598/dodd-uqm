import hashlib
import math
import numba
import numpy as np
import pickle
import pygame as pg

import constants


class MinMax:
    def __init__(self):
        self.min = None
        self.max = None

    def update(self, value):
        if self.min is None or self.min > value:
            self.min = value
        if self.max is None or self.max < value:
            self.max = value


roman_numerals = ['I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX']

roman_numeral_map = {k + 1: v for k, v in enumerate(roman_numerals)}


def to_letter(x):
    return chr(64 + x)


def rotate(image, rect, angle, center=None):
    if angle != 0.0:
        image = pg.transform.rotate(image, -angle * constants.degs)
    rect = image.get_rect(center=rect.topleft if center is None else center)
    return image, rect


@numba.njit
def extended_mod(x, y, extension):
    return (x + extension) % (y + 2 * extension) - extension


@numba.njit
def extend_bounded(x, y, extension):
    return not x < -extension and not x > y + extension


@numba.njit
def coords_to_pos(coords):
    return 500.0 * np.array([coords[0], -coords[1]])


def orbit_angle(parent, body, time):
    rate = constants.MOON_ORBIT_RAD_PER_DAY if body.is_moon else constants.PLANET_ORBIT_RAD_PER_DAY
    return body.initial_angle + body.direction * rate * time * math.sqrt(parent.mass / body.orbit ** 3)


@numba.njit
def planet_scales(star_radius, orbit, radius):
    orbit_scale = 4.0 * star_radius ** 0.125 * orbit ** constants.inv_3
    radius_scale = (7.16 + radius) / 43.92
    return orbit_scale, radius_scale


@numba.njit
def central_planet_scale(planet_radius):
    return (7.16 + planet_radius) / 32.94


@numba.njit
def moon_scales(planet_radius, orbit, radius):
    orbit_scale = 0.275 * central_planet_scale(planet_radius) * math.sqrt(orbit)
    radius_scale = (7.16 + planet_radius) * (0.56 + radius / planet_radius) / 72.0
    return orbit_scale, radius_scale


@numba.njit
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


@numba.njit
def clamped_lerp(a, b, x):
    if x <= 0.0:
        return a
    elif x >= 1.0:
        return b
    else:
        return (1.0 - x) * a + x * b


def each(seq, start):
    for i in range(start - len(seq), start):
        yield seq[i]


def positive_fmod(x, y):
    return np.fmod(np.fmod(x, y) + y, y)


def normalize(vector):
    norm = np.linalg.norm(vector)
    return vector if norm <= 0.0 else vector / norm


def deterministic_hash(value):
    return int.from_bytes(hashlib.sha1(pickle.dumps(value)).digest(), byteorder='little', signed=False)
