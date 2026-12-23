import helpers
import spaces

from dataclasses import dataclass
from os.path import commonprefix
from typing import Optional, Union

from data import PlanetData, SystemData
from locations import Homeworld


@dataclass(frozen=True)
class Destination:
    location: Union[SystemData, Homeworld, spaces.Space]
    planet: Optional[PlanetData] = None
    moon: Optional[PlanetData] = None

    def next_body(self, space, system, planet):
        if self.location is space:
            return None
        if self.location is not system:
            return self.location
        if self.planet is not planet:
            return self.planet
        return self.moon


def get_body_names(system):
    names = {}
    for planet in system.planets:
        roman = planet.name.upper()
        numeric = f'{system.name.upper()} {planet.number}'
        names[roman] = names[numeric] = Destination(system, planet)
        for moon in planet.moons:
            destination = Destination(system, planet, moon)
            letter = helpers.to_letter(moon.number)
            for prefix in (roman, numeric):
                names[f'{prefix}-{letter}'] = names[f'{prefix}-{moon.number}'] = destination
    return names


def search(text, locations, visited=(), current_system=None, current_planet=None):
    if not text:
        return '', None

    if current_system is not None:
        locations = locations | {'HYPERSPACE': spaces.hyperspace}

    if text in locations:
        return text, Destination(locations[text])

    system_name, separator, _ = text.rpartition(' ')
    if separator:
        system = locations.get(system_name) if system_name in visited else None
    else:
        system = current_system

    if system is not None:
        names = get_body_names(system)
        query = text if separator else f'{system.name.upper()} {text}'
        if query in names:
            return query, names[query]
        if current_planet is not None and len(text) == 1 and text.isalpha():
            moon_name = f'{current_planet.name.upper()}-{text}'
            if moon_name in names:
                return moon_name, names[moon_name]

    completion = commonprefix([name for name in locations if name.startswith(text)])
    if not completion and system is not None:
        completion = commonprefix([
            name for name, dest in names.items() if name.startswith(query) and (dest.moon is None or name[-1].isalpha())
        ])
    return completion, None
