import numpy as np

from datetime import date


max_frame_rate = 1000
min_tick_rate = 100
animation_frame_rate = 24

start_date = date(2134, 3, 15)

hyperspace_coord_scale = 500.0

inv_3 = 1.0 / 3.0
inv_6 = 1.0 / 6.0

sqrt2 = np.sqrt(2.0)
inv_sqrt2 = 1.0 / np.sqrt(2.0)

two_pi = 2.0 * np.pi
pi_2 = np.pi / 2.0

rads = np.pi / 180.0
degs = 180.0 / np.pi

G_M3_KG_S2 = 6.67430e-11
STEFAN_BOLTZMANN_W_M2_K4 = 5.670374419e-8

SECONDS_PER_DAY = 86400.0
AU_M = 149597870700.0
KG_M3_PER_G_CM3 = 1000.0

EARTH_RADIUS_M = 6371000.0
EARTH_MASS_KG = 5.9722e24

SOLAR_RADIUS_M = 695700000.0
SOLAR_MASS_KG = 1.9884e30
SOLAR_LUMINOSITY_W = 3.828e26

EARTH_DENSITY_G_CM3 = EARTH_MASS_KG / ((4.0 / 3.0) * np.pi * EARTH_RADIUS_M ** 3) / KG_M3_PER_G_CM3
EARTH_SURFACE_GRAVITY_M_S2 = G_M3_KG_S2 * EARTH_MASS_KG / EARTH_RADIUS_M ** 2

PLANET_ORBIT_RAD_PER_DAY = SECONDS_PER_DAY * np.sqrt(G_M3_KG_S2 * SOLAR_MASS_KG / AU_M ** 3)
MOON_ORBIT_RAD_PER_DAY = SECONDS_PER_DAY * np.sqrt(G_M3_KG_S2 * EARTH_MASS_KG / EARTH_RADIUS_M ** 3)
