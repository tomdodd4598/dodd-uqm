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
        numeric = f'{system.name.upper()} {planet.number}'
        names[planet.name.upper()] = names[numeric] = Destination(system, planet)
        for moon in planet.moons:
            suffix = moon.name[len(planet.name):]
            names[moon.name.upper()] = names[numeric + suffix] = Destination(system, planet, moon)
    return names


def search(text, systems, visited, current_system=None):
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

    completion = commonprefix([name for name in systems if name.startswith(text)])
    if not completion and system is not None:
        completion = commonprefix([name for name in names if name.startswith(query)])
    return completion, None
