import math
import numpy as np


def normalize(vec):
    return norm_tuple(vec)[0]


def norm_tuple(vec):
    norm = math.hypot(vec[0], vec[1])
    return (vec if norm == 0.0 else vec / norm), norm


def rotate(vec, angle):
    x, y = vec[0], vec[1]
    cos, sin = np.cos(angle), np.sin(angle)
    return np.array([x * cos - y * sin, x * sin + y * cos])
