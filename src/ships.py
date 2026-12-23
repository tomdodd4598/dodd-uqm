import math
import numpy as np
import pygame as pg
import time as pt

import assets
import constants
import game
import keys
import vecs

from sprites import Animation, RotatingSprite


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
        target_dir, distance = vecs.norm_tuple(target_pos - self.pos)
        if distance == 0.0:
            self.move(0.0, 0.0, False, True, dt)
            return

        closing_speed = np.dot(self.vel, target_dir)
        lateral_vel = self.vel - closing_speed * target_dir
        accel = self.engine.forward_thrust / self.mass
        arrival_speed = math.sqrt(closing_speed ** 2 + 2.0 * accel * distance / self.scale)
        aim = (arrival_speed - closing_speed) * target_dir - 2.0 * lateral_vel
        angle_diff = math.remainder(math.atan2(aim[1], aim[0]) - self.angle, constants.two_pi)

        turn_accel = self.engine.ang_thrust / self.moi
        turn_step = turn_accel * dt
        turn_rate = math.sqrt(2.0 * turn_accel * abs(angle_diff) + 0.25 * turn_step ** 2) - 0.5 * turn_step
        rate_change = math.copysign(turn_rate, angle_diff) - self.ang_vel
        lat_mult = max(-1.0, min(1.0, rate_change / turn_step)) if turn_step else 0.0
        long_mult = (0.5 + 0.5 * math.cos(angle_diff)) ** 24.0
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
        if not rotate:
            self.animation = Animation((image,), assets.get_encounter_opening())
            self.mask = pg.mask.from_surface(self.base_image)

    def set_rect(self):
        if self.rotate:
            super().set_rect()
        else:
            self.rect = self.base_image.get_rect(center=np.rint(self.pos))

    def animate(self, dt, active):
        if not self.rotate:
            self.animation.update(dt, active)
            self.animation.apply(self)

    def draw(self, camera):
        if self.rotate or self.animation.frame is not None:
            super().draw(camera)
