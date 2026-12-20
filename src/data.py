import numpy as np

import assets
import helpers
import spaces

from dataclasses import dataclass

from thrusters import Thruster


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
    tilt: int
    fuel_use: float
    minerals: list
    lifeforms: list
    moons: list
    direction: int
    initial_angle: float


@dataclass
class MineralDepositData:
    name: str
    quality: int
    latitude: int
    longitude: int


@dataclass
class LifeformInstanceData:
    name: str


def parse_planet_data(data, system_name, is_moon):
    parts = data.split('::' if is_moon else '??')
    number = int(parts[0])
    suffix = f'-{helpers.to_letter(number)}' if is_moon else f' {helpers.roman_numeral_map[number]}'
    name = f'{system_name}{suffix}'
    type_name = parts[1]
    surface = parts[2]
    orbit = float(parts[3])
    atmosphere = float(parts[4])
    temperature = float(parts[5])
    weather = int(parts[6])
    tectonics = int(parts[7])
    mass = float(parts[8])
    radius = float(parts[9])
    gravity = float(parts[10])
    day = float(parts[11])
    tilt = int(parts[12])
    fuel_use = float(parts[13])
    minerals = []
    mineral_data = parts[14]
    if mineral_data:
        for part in mineral_data.split(';;'):
            info = part.split(',')
            mineral_name = info[0]
            quality = int(info[1])
            latitude = int(info[2])
            longitude = int(info[3])
            minerals.append(MineralDepositData(mineral_name, quality, latitude, longitude))
    lifeforms = []
    lifeform_data = parts[15]
    if lifeform_data:
        for part in lifeform_data.split(';;'):
            lifeforms.append(LifeformInstanceData(part))
    moon_data = parts[16]
    moons = []
    if not is_moon and moon_data:
        moons = [parse_planet_data(part, name, True) for part in moon_data.split('^^')]
    direction = int(parts[17])
    initial_angle = float(parts[18])

    return PlanetData(
        name,
        is_moon,
        number,
        type_name,
        surface,
        orbit,
        atmosphere,
        temperature,
        weather,
        tectonics,
        mass,
        radius,
        gravity,
        day,
        tilt,
        fuel_use,
        minerals,
        lifeforms,
        moons,
        direction,
        initial_angle,
    )


def data_records(name):
    with assets.get_data(name).open() as file:
        for line in file:
            line = line.rstrip()
            if line:
                yield line.split('&&')


systems = {}
systems_by_upper_name = {}


def load_systems():
    systems.clear()
    systems_by_upper_name.clear()
    for parts in data_records('systems'):
        name = parts[0]
        coords = np.array([float(parts[1]), float(parts[2])])
        color = parts[3]
        temperature = float(parts[4])
        size = parts[5]
        radius = float(parts[6])
        luminosity = float(parts[7])
        mass = float(parts[8])
        planet_data = parts[9]
        planets = []
        if planet_data:
            planets = [parse_planet_data(part, name, False) for part in planet_data.split('||')]

        systems[name] = SystemData(
            name,
            coords,
            color,
            temperature,
            size,
            radius,
            luminosity,
            mass,
            planets,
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
        soi_radius = 500.0 * float(parts[5])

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


def load_dynamos():
    pass


def load():
    load_systems()
    load_races()
    load_ships()
    load_thrusters()
    load_dynamos()
