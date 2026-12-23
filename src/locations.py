from dataclasses import dataclass


@dataclass(frozen=True)
class Location:
    name: str
    coords: tuple[float, float]


@dataclass(frozen=True)
class Portal(Location):
    destination_coords: tuple[float, float]


@dataclass(frozen=True)
class Homeworld(Location):
    inhabitants: tuple[str, ...]
    encounters: tuple[str, ...]
