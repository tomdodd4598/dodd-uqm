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


@cache
def get_nebulae():
    folder = image_dir / 'truespace' / 'background'
    return tuple(sorted(folder.glob('nebula-*.png')))


@cache
def get_truespace_star(color):
    folder = image_dir / 'truespace' / 'stars'
    return tuple(folder / f'{color}-{i:02}.png' for i in range(32))


@cache
def get_hyperspace_star(color, size):
    return image_dir / 'hyperspace' / 'stars' / f'{color}-{size}.png'


def get_planet(name, orbit):
    file = f'gas-giant-{hash(orbit) % 9}' if name == 'Gas Giant' else name.lower()
    return image_dir / 'truespace' / 'planets' / f'{file}.png'


def get_hyperspace_encounter():
    return image_dir / 'hyperspace' / 'encounter.png'


@cache
def get_encounter_opening():
    return tuple(image_dir / 'hyperspace' / f'encounter-open-{i}.png' for i in range(8))


@cache
def get_portal_opening(space):
    folder = image_dir / space.name
    if space.name == 'hyperspace':
        folder /= 'quasi'
    return tuple(folder / f'portal-open-{i}.png' for i in range(8))


@cache
def get_hyperspace_quasi_portal():
    folder = image_dir / 'hyperspace' / 'quasi'
    return tuple(folder / f'portal-{i:02}.png' for i in range(32))


@cache
def get_quasispace_portal():
    return tuple(image_dir / 'quasispace' / f'portal-{i:02}.png' for i in range(32))


@cache
def get_falay():
    return tuple(image_dir / 'quasispace' / f'falay-{i:02}.png' for i in range(32))
