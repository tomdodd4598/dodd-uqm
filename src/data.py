import numpy as np

import assets
import constants
import helpers
import spaces

from dataclasses import dataclass

from thrusters import Thruster


sol_names = {
    'Sol I': 'Mercury',
    'Sol II': 'Venus',
    'Sol III': 'Earth',
    'Sol III-A': 'Luna',
    'Sol IV': 'Mars',
    'Sol V': 'Jupiter',
    'Sol V-A': 'Io',
    'Sol V-B': 'Europa',
    'Sol V-C': 'Ganymede',
    'Sol V-D': 'Callisto',
    'Sol VI': 'Saturn',
    'Sol VI-A': 'Titan',
    'Sol VII': 'Uranus',
    'Sol VIII': 'Neptune',
    'Sol VIII-A': 'Triton',
    'Sol IX': 'Pluto',
}


@dataclass
class SystemData:
    name: str
    coords: np.ndarray
    color: str
    temperature: float
    size: str
    radius: float
    luminosity: float
    mass: float
    planets: list
    encounters: list


@dataclass
class PlanetData:
    name: str
    is_moon: bool
    number: int
    type_name: str
    surface: str
    orbit: float
    atmosphere: float
    temperature: float
    weather: int
    tectonics: int
    mass: float
    radius: float
    gravity: float
    day: float
    tilt: float
    fuel_use: float
    minerals: list
    lifeforms: list
    moons: list
    direction: int
    initial_angle: float
    inhabitants: list
    shielded: bool
    starbase: bool
    artifacts: list
    sites: list
    encounters: list


@dataclass
class MineralDepositData:
    name: str
    quality: int
    latitude: int
    longitude: int


@dataclass
class LifeformInstanceData:
    name: str


def split_list(text, separator):
    return text.split(separator) if text else []


def parse_mineral_data(text):
    name, quality, latitude, longitude = text.split(',')
    return MineralDepositData(name, int(quality), int(latitude), int(longitude))


def parse_planet_data(data, parent_name, is_moon):
    parts = data.split('::' if is_moon else '??')
    number = int(parts[0])
    suffix = f'-{helpers.to_letter(number)}' if is_moon else f' {helpers.roman_numerals[number - 1]}'
    name = f'{parent_name}{suffix}'
    return PlanetData(
        name=sol_names.get(name, name),
        is_moon=is_moon,
        number=number,
        type_name=parts[1],
        surface=parts[2],
        orbit=float(parts[3]),
        atmosphere=float(parts[4]),
        temperature=float(parts[5]),
        weather=int(parts[6]),
        tectonics=int(parts[7]),
        mass=float(parts[8]),
        radius=float(parts[9]),
        gravity=float(parts[10]),
        day=float(parts[11]),
        tilt=float(parts[12]),
        fuel_use=float(parts[13]),
        minerals=[parse_mineral_data(part) for part in split_list(parts[14], ';;')],
        lifeforms=[LifeformInstanceData(part) for part in split_list(parts[15], ';;')],
        moons=[parse_planet_data(part, name, True) for part in split_list(parts[16], '^^')],
        direction=int(parts[17]),
        initial_angle=float(parts[18]),
        inhabitants=split_list(parts[19], ';;'),
        shielded=bool(int(parts[20])),
        starbase=bool(int(parts[21])),
        artifacts=split_list(parts[22], ';;'),
        sites=split_list(parts[23], ';;'),
        encounters=split_list(parts[24], ';;'),
    )


def data_records(name):
    with assets.get_data(name).open() as file:
        for line in file:
            line = line.rstrip()
            if line:
                yield line.split('&&')


@dataclass
class MineralTypeData:
    name: str
    category: str
    value: int
    density: int  # kg/m^3


mineral_types = {}


def load_mineral_types():
    mineral_types.clear()
    for parts in data_records('minerals'):
        name = parts[0]
        category = parts[1]
        value = int(parts[2])
        density = int(parts[3])
        mineral_types[name] = MineralTypeData(name, category, value, density)


@dataclass
class LifeformTypeData:
    name: str
    behaviour: str
    intelligence: int
    value: int
    health: int
    speed: int
    danger: int


lifeform_types = {}


def load_lifeform_types():
    lifeform_types.clear()
    for parts in data_records('lifeforms'):
        name = parts[0]
        behaviour = parts[1]
        intelligence = int(parts[2])
        value = int(parts[3])
        health = int(parts[4])
        speed = int(parts[5])
        danger = int(parts[6])
        lifeform_types[name] = LifeformTypeData(name, behaviour, intelligence, value, health, speed, danger)


@dataclass
class PlanetTypeData:
    name: str
    size: str
    surface: str
    color: str
    tectonics: tuple[int, int]
    density: tuple[float, float]  # g/cm^3
    weather: tuple[int, int]
    minerals: list


planet_types = {}


def load_planet_types():
    planet_types.clear()
    for parts in data_records('planets'):
        name = parts[0]
        size = parts[1]
        surface = parts[2]
        color = parts[3]
        tectonics = tuple(map(int, parts[4].split(',')))
        density = tuple(map(float, parts[5].split(',')))
        weather = tuple(map(int, parts[6].split(',')))
        minerals = []
        for part in split_list(parts[7], ';;'):
            info = part.split(',')
            mineral_type = mineral_types[info[0]]
            quantity = tuple(map(int, info[1:3]))
            quality = tuple(map(int, info[3:5]))
            minerals.append((mineral_type, quantity, quality))
        planet_types[name] = PlanetTypeData(name, size, surface, color, tectonics, density, weather, minerals)


systems = {}
systems_by_upper_name = {}


def load_systems():
    systems.clear()
    systems_by_upper_name.clear()
    for parts in data_records('systems'):
        name = parts[0]
        systems[name] = SystemData(
            name=name,
            coords=np.array(parts[1:3], dtype=float),
            color=parts[3],
            temperature=float(parts[4]),
            size=parts[5],
            radius=float(parts[6]),
            luminosity=float(parts[7]),
            mass=float(parts[8]),
            planets=[parse_planet_data(part, name, False) for part in split_list(parts[9], '||')],
            encounters=split_list(parts[10], ';;'),
        )
        systems_by_upper_name[name.upper()] = systems[name]


@dataclass
class RaceData:
    name: str
    side: str
    ship_name: str
    soi_pos: np.ndarray
    soi_radius: float

    def is_ally(self):
        return self.side == 'Ally'

    def get_ship_image(self, space):
        if space == spaces.hyperspace and not self.is_ally():
            return assets.get_hyperspace_ship_hole()
        else:
            return assets.get_ship(self.ship_name, space)


races = {}
race_list: list


def load_races():
    races.clear()
    for parts in data_records('races'):
        race_name = parts[0]
        side = parts[1]
        ship = parts[2]
        soi_pos = helpers.coords_to_pos((float(parts[3]), float(parts[4])))
        soi_radius = constants.hyperspace_coord_scale * float(parts[5])

        races[race_name] = RaceData(race_name, side, ship, soi_pos, soi_radius)

    global race_list
    race_list = list(races.values())


@dataclass
class ShipData:
    name: str
    captains: int
    first_officers: int
    helm_officers: int
    weapons_officers: int
    medical_officers: int
    security_officers: int
    xenotech_experts: int
    systems_engineers: int
    maintenance_engineers: int
    mass: float
    moi: float
    area: float
    thrust: float
    ang_thrust: float
    battery: float
    battery_regen: float


ships = {}


def load_ships():
    ships.clear()
    for parts in data_records('ships'):
        name = parts[0]
        crew = map(int, parts[1].split('??'))
        stats = map(float, parts[2:9])
        ships[name] = ShipData(name, *crew, *stats)


thrusters = {}


def load_thrusters():
    thrusters.clear()
    for parts in data_records('thrusters'):
        name = parts[0]
        thrusters[name] = Thruster(name, *map(float, parts[1:5]))


def load():
    load_mineral_types()
    load_lifeform_types()
    load_planet_types()
    load_systems()
    load_races()
    load_ships()
    load_thrusters()
