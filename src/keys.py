import pygame as pg


number_keys = [
    (pg.K_0, pg.K_KP_0),
    (pg.K_1, pg.K_KP_1),
    (pg.K_2, pg.K_KP_2),
    (pg.K_3, pg.K_KP_3),
    (pg.K_4, pg.K_KP_4),
    (pg.K_5, pg.K_KP_5),
    (pg.K_6, pg.K_KP_6),
    (pg.K_7, pg.K_KP_7),
    (pg.K_8, pg.K_KP_8),
    (pg.K_9, pg.K_KP_9),
]


def contains_number(keys, number):
    key, keypad = number_keys[number]
    return keys[key] or keys[keypad]


def contains_up(keys):
    return keys[pg.K_UP] or keys[pg.K_w]


def contains_left(keys):
    return keys[pg.K_LEFT] or keys[pg.K_a]


def contains_down(keys):
    return keys[pg.K_DOWN] or keys[pg.K_s]


def contains_right(keys):
    return keys[pg.K_RIGHT] or keys[pg.K_d]


def contains_shift(keys):
    return keys[pg.K_RSHIFT] or keys[pg.K_LSHIFT]


def contains_ctrl(keys):
    return keys[pg.K_RCTRL] or keys[pg.K_LCTRL]
