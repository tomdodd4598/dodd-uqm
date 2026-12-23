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

up = (pg.K_UP, pg.K_w)
left = (pg.K_LEFT, pg.K_a)
down = (pg.K_DOWN, pg.K_s)
right = (pg.K_RIGHT, pg.K_d)
shift = (pg.K_RSHIFT, pg.K_LSHIFT)
ctrl = (pg.K_RCTRL, pg.K_LCTRL)
manual_controls = up + left + down + right + ctrl


def contains(pressed, pair):
    first, second = pair
    return pressed[first] or pressed[second]


def contains_number(pressed, number):
    return contains(pressed, number_keys[number])
