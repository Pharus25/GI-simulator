"""Run the configured four-character, 30-roll, two-round example.

python -m examples.battle
For one configured run, open scripts/run_battle.py in your IDE and run it.
"""
from pathlib import Path
from gi_simulator import load_battle_config, simulate_battle


def make_request(constellations=None):
    request = load_battle_config(Path(__file__).with_name('battle.run.json'))
    if constellations is None:
        return request
    if len(constellations) != len(request.party):
        raise ValueError('Provide one constellation level per party member')
    for member, constellation in zip(request.party, constellations):
        member.constellation = constellation
    return request


def main():
    request = make_request()
    result = simulate_battle(request)
    print(tuple(member.constellation for member in request.party), 'completed=', result.completed,
          'frames=', result.duration_frames, 'damage=', round(result.total_damage, 2), 'DPS=', round(result.dps, 2))
    if not result.completed: raise RuntimeError(f'{result.error_path}: {result.error}')


if __name__=='__main__':main()
