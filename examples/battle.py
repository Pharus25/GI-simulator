"""User-authored C0, C6 and mixed-constellation two-round examples.

python -m examples.battle
For one configured run, open scripts/run_battle.py in your IDE and run it.
"""
from pathlib import Path
from gi_simulator import load_battle_config, simulate_battle


def make_request(constellations=(0,0,0,0)):
    request = load_battle_config(Path(__file__).with_name('battle.run.json'))
    if len(constellations) != len(request.party):
        raise ValueError('Provide one constellation level per party member')
    for member, constellation in zip(request.party, constellations):
        member.constellation = constellation
    return request


def main():
    for cons in ((0,0,0,0),(6,6,6,6),(2,1,4,6)):
        result=simulate_battle(make_request(cons))
        print(cons,'completed=',result.completed,'frames=',result.duration_frames,'damage=',round(result.total_damage,2),'DPS=',round(result.dps,2))
        if not result.completed:raise RuntimeError(f'{result.error_path}: {result.error}')


if __name__=='__main__':main()
