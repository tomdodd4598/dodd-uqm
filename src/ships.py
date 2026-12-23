import math
import numpy as np
import pygame as pg
import time as pt

import constants
import game
import keys
import vecs

from sprites import Sprite, RotatingSprite


class Ship(RotatingSprite):
    def __init__(self, image, scale, pos, space, engine, ship_data, angle):
        super().__init__(image, scale, pos, angle)
        self.space = space
        self.engine = engine
        self.mass = ship_data.mass
        self.moi = ship_data.moi
        self.area = ship_data.area
        self.vel = np.zeros(2)
        self.ang_vel = 0.0
        self.update_dir()

    def get_collision_radius(self):
        return constants.inv_sqrt2 * super().get_collision_radius()

    def move(self, lat_mult, long_mult, strafe, damp, dt):
        self.engine.update_ship(self, lat_mult, long_mult, strafe, damp, dt)
        self.update_dir()
        self.set_rect()

    def autopilot_update(self, target_pos, dt):
        target_dir = vecs.normalize(target_pos - self.pos)
        lateral_vel = self.vel - np.dot(self.vel, target_dir) * target_dir
        target_dir = vecs.normalize(target_dir * (self.engine.forward_thrust / self.mass) - lateral_vel)
        long_mult = (0.5 + 0.5 * np.dot(target_dir, self.dir)) ** 24.0
        angle_diff = (math.atan2(target_dir[1], target_dir[0]) - self.angle) % constants.two_pi
        lat_mult = 1.0 - long_mult if angle_diff < math.pi else long_mult - 1.0
        self.move(lat_mult, long_mult, False, True, dt)

    def update_dir(self):
        self.dir = np.array([np.cos(self.angle), np.sin(self.angle)])

    def minimap_draw(self, space_map):
        color = (255, 255, int(128.0 + 127.5 * math.sin(16.0 * pt.time())))
        radius = max(2, round(space_map.minimap_scale * self.radius))
        marker = pg.Rect(0, 0, 2 * radius, 2 * radius)
        marker.center = space_map.minimap_pos(self.pos)
        marker.clamp_ip(game.screen.minimap_rect)
        pg.draw.circle(game.screen.display, color, marker.center, radius)


class PlayerShip(Ship):
    def set_pos_vel(self, pos, vel, angle, ang_vel):
        self.pos = pos
        self.vel = vel
        self.angle = angle
        self.ang_vel = ang_vel
        self.update_dir()
        self.set_rect()

    def update(self, pressed, target_pos, dt):
        if target_pos is not None:
            self.autopilot_update(target_pos, dt)
        elif pressed is None:
            self.move(0.0, 0.0, False, False, dt)
        else:
            lat_mult = keys.contains(pressed, keys.right) - keys.contains(pressed, keys.left)
            long_mult = keys.contains(pressed, keys.up) - keys.contains(pressed, keys.down)
            self.move(lat_mult, long_mult, keys.contains(pressed, keys.shift), keys.contains(pressed, keys.ctrl), dt)


class InterceptShip(Ship):
    def __init__(self, image, scale, pos, space, engine, ship_data, angle, rotate):
        self.rotate = rotate
        super().__init__(image, scale, pos, space, engine, ship_data, angle)

    def set_rect(self):
        if self.rotate:
            super().set_rect()
        else:
            Sprite.set_rect(self)
