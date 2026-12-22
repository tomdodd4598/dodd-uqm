import helpers

from dataclasses import dataclass
from os.path import commonprefix
from typing import Optional

from data import PlanetData, SystemData


@dataclass(frozen=True)
class Destination:
    system: SystemData
    planet: Optional[PlanetData] = None
    moon: Optional[PlanetData] = None

    def next_body(self, system, planet):
        if self.system is not system:
            return self.system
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


def search(text, systems, visited, current_system=None, current_planet=None):
    if not text:
        return '', None

    if text in systems:
        return text, Destination(systems[text])

    system_name, separator, _ = text.rpartition(' ')
    if separator:
        system = systems.get(system_name) if system_name in visited else None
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

    completion = commonprefix([name for name in systems if name.startswith(text)])
    if not completion and system is not None:
        completion = commonprefix([
            name for name, dest in names.items() if name.startswith(query) and (dest.moon is None or name[-1].isalpha())
        ])
    return completion, None
