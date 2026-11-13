"""User-authored C0, C6 and mixed-constellation two-round examples.

python -m examples.battle
python -m gi_simulator.battle examples/battle.json --output result.json --csv events.csv
"""
from gi_simulator import (BattleRequest,Rotation,ActionCommand,Combo,Repeat,Wait,Swap,
    PartyMember,load_character,load_weapon,artifacts_from_stats,simulate_battle)


def make_request(constellations=(0,0,0,0)):
    keys=('furina','escoffier','vodyanitsa','skirk')
    weapons=('splendoroftranquilwaters','symphonistofscents','thrillingtalesofdragonslayers','azurelight')
    sets=('goldentroupe','tenacityofthemillelith','scrolloftheheroofcindercity','finaleofthedeepgalleries')
    party=[PartyMember(character=load_character(key),constellation=cons,weapon=load_weapon(weapon),
        artifacts=artifacts_from_stats(main_stats=dict(sands='energy_recharge',goblet='hp_percent',circlet='crit_rate'),
            substats={'energy_recharge':150},sets={artifact:4}))
        for key,weapon,artifact,cons in zip(keys,weapons,sets,constellations)]
    steps=[]
    for actor in keys[:3]:
        steps.extend([Swap(actor=actor),ActionCommand(action='skill'),ActionCommand(action='burst')])
    steps.extend([Swap(actor='skirk'),ActionCommand(action='skill'),ActionCommand(action='burst'),
        Repeat(count=5,steps=[Combo(name='n2d')]),Wait(frames=1600)])
    return BattleRequest(party=party,combos={'n2d':Combo(name='n2d',steps=[ActionCommand(action='normal'),
        ActionCommand(action='normal'),ActionCommand(action='dash')],total_frames=90)},
        rotations=[Rotation(name='user rotation',steps=steps,repeat=2)])


def main():
    for cons in ((0,0,0,0),(6,6,6,6),(2,1,4,6)):
        result=simulate_battle(make_request(cons))
        print(cons,'completed=',result.completed,'frames=',result.duration_frames,'damage=',round(result.total_damage,2),'DPS=',round(result.dps,2))
        if not result.completed:raise RuntimeError(f'{result.error_path}: {result.error}')


if __name__=='__main__':main()
