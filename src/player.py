import numpy as np

import assets
import data

from engines import PlayerEngine
from ships import PlayerShip


class Player:
    def __init__(self):
        self.engine = PlayerEngine()
        self.ship_name = None
        self.visited_systems = set()

    def get_ship(self, scale, space):
        image = assets.get_ship(self.ship_name, space)
        return PlayerShip(image, scale, np.zeros(2), space, self.engine, data.ships[self.ship_name], 0.0)
