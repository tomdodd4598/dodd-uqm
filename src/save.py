import numpy as np

import assets
import data
import game
import modes

from collections import Counter

from maps import SolarSystemMap, PlanetarySystemMap
from player import Player


save_dir = assets.root_dir / 'saves'


def read_thrusters(line):
    thrusters = []
    for group in line.split(';;'):
        if group.strip():
            count, name = group.strip().split('..')
            thrusters.extend([data.thrusters[name]] * int(count))
    return thrusters


def load_solar_system_mode(system):
    return modes.SolarSystemMode(SolarSystemMap(system, game.instance.time))


def load_mode(line):
    parts = line.split(';;')
    if line == 'hyperspace':
        return modes.HyperSpaceMode()
    if parts[0] == 'solar_system':
        _, name = parts
        return load_solar_system_mode(data.systems[name])
    if parts[0] != 'planetary_system':
        raise ValueError(f'Unknown saved mode {parts[0]!r}')

    _, name, number = parts
    system = data.systems[name]
    number = int(number)
    planet = next((p for p in system.planets if p.number == number), None)
    if planet is None:
        raise ValueError(f'Unknown planet {number} in {name}')

    solar_mode = load_solar_system_mode(system)
    system_map = PlanetarySystemMap(system, planet, game.instance.time)
    return modes.PlanetarySystemMode(solar_mode, system_map)


def load_game(name):
    game.instance.name = name
    player = Player()
    game.instance.player = player

    try:
        lines = (save_dir / f'{name}.txt').read_text().splitlines()
    except FileNotFoundError:
        player.ship_name = 'Cruiser'
        thrusters = read_thrusters('16..Thermonuclear Thruster;;'
                                   '2..Thermonuclear Retro-Thruster;;'
                                   '2..Thermonuclear Lateral Stabiliser;;'
                                   '12..Thermonuclear Turning Jet')
        player.engine.set_thrusters(thrusters)
        player.engine.set_damp_factors(0.05, 0.05)
        player.set_pos_vel(np.zeros(2), np.zeros(2), 0.0, 0.0)
        player.visited_systems = {'SOL'}
        game.instance.time = 0
        game.instance.mode = load_solar_system_mode(data.systems['Sol'])
    else:
        player.ship_name = lines[0]
        player.engine.set_thrusters(read_thrusters(lines[1]))
        player.engine.set_damp_factors(*map(float, lines[2].split(';;')))
        pos = np.array(lines[3].split(';;'), dtype=float)
        vel = np.array(lines[4].split(';;'), dtype=float)
        player.set_pos_vel(pos, vel, float(lines[5]), float(lines[6]))
        player.visited_systems = set(lines[9].split(';;')) - {''}
        game.instance.time = int(lines[7])
        mode = load_mode(lines[8])
        if isinstance(mode, modes.TrueSpaceMode):
            player.pos *= mode.space_map.half_size
            mode.player_ship.set_rect()
            mode.restore_position()
        mode.ignored_element = next(mode.colliding_elements(), None)
        game.instance.mode = mode

    game.instance.mode.paused = True


def save_mode(mode):
    if isinstance(mode, modes.SolarSystemMode):
        return f'solar_system;;{mode.system.name}'
    if isinstance(mode, modes.PlanetarySystemMode):
        return f'planetary_system;;{mode.system.name};;{mode.planet.number}'
    if isinstance(mode, modes.HyperSpaceMode):
        return 'hyperspace'
    raise ValueError(f'Cannot save mode {type(mode).__name__}')


def save_game():
    player = game.instance.player
    mode = game.instance.mode
    pos = player.pos
    if isinstance(mode, modes.TrueSpaceMode):
        pos = pos / mode.space_map.half_size
    counts = Counter(player.engine.thrusters)
    lines = [
        player.ship_name,
        ';;'.join(f'{count}..{thruster.name}' for thruster, count in counts.items()),
        f'{player.engine.damp_factor};;{player.engine.ang_damp_factor}',
        f'{pos[0]};;{pos[1]}',
        f'{player.vel[0]};;{player.vel[1]}',
        str(player.angle),
        str(player.ang_vel),
        str(game.instance.time),
        save_mode(mode),
        ';;'.join(sorted(player.visited_systems)),
    ]
    save_dir.mkdir(exist_ok=True)
    (save_dir / f'{game.instance.name}.txt').write_text('\n'.join(lines) + '\n')
