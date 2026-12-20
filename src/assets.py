import pygame as pg

from functools import cache, lru_cache
from pathlib import Path


root_dir = Path(__file__).resolve().parents[1]
image_dir = root_dir / 'assets' / 'images'


@cache
def load_image(path):
    return pg.image.load(path).convert_alpha()


@lru_cache(maxsize=256)
def load_scaled_image(path, size):
    return pg.transform.smoothscale(load_image(path), size)


def get_data(name):
    return root_dir / 'assets' / 'data' / f'{name}.txt'


def get_ship(name, space):
    return image_dir / 'ships' / name.lower() / f'{space.name}.png'


def get_background_star(name, space):
    return image_dir / space / 'background' / f'star-{name}.png'


def get_truespace_background_star(name):
    return get_background_star(name, 'truespace')


def get_hyperspace_background_star(name):
    return get_background_star(name, 'hyperspace')


def get_quasispace_background_star(name):
    return get_background_star(name, 'quasispace')


def get_truespace_star(color):
    return image_dir / 'truespace' / 'stars' / f'{color}.png'


@cache
def get_hyperspace_star(color, size):
    return image_dir / 'hyperspace' / 'stars' / f'{color}-{size}.png'


def get_planet(name, orbit):
    file = f'gas-giant-{hash(orbit) % 9}' if name == 'Gas Giant' else name.lower()
    return image_dir / 'truespace' / 'planets' / f'{file}.png'


def get_hyperspace_hole():
    return image_dir / 'hyperspace' / 'hole.png'


def get_hyperspace_ship_hole():
    return image_dir / 'hyperspace' / 'hole-ship.png'


def get_hyperspace_quasi_hole():
    return image_dir / 'hyperspace' / 'hole-quasi.png'


def get_quasispace_hole():
    return image_dir / 'quasispace' / 'hole.png'
