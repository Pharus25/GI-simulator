"""Executable engine examples; custom hits illustrate rules, not character kits.

python -m examples.reactions --case ordinary
python -m examples.reactions --case dendro
python -m examples.reactions --case lunar
python -m examples.reactions --case stellar
"""
import argparse
from gi_simulator import (ActionCommand, ActionTiming, BattleRequest, Buff, Reaction,
    ReactionContext, Rotation, Skill, Swap, Wait, VodyanitsaState, simulate_battle)


def application(element, units=1, *, name=None, reaction=None, dew=0):
    return ActionCommand(action=Skill(name=name or f'demo.{element}', multiplier=100,
        element=element, reaction_damage=reaction, verdant_dew_cost=dew),
        timing=ActionTiming(duration_frames=0, hit_frames=[0], aura_units=units, icd_frames=0))


def requests():
    ordinary = [application('hydro', 4), application('pyro'), application('cryo'),
        ActionCommand(action=Skill(name='demo.blunt', element='none', multiplier=100),
            timing=ActionTiming(duration_frames=0, hit_frames=[0], blunt=True)),
        application('electro'), application('cryo'), application('cryo'),
        application('anemo'), application('geo'), Wait(frames=60)]
    dendro = [application('dendro', 4), application('hydro'), application('electro'),
        application('dendro'), application('electro'), application('dendro'),
        application('pyro'), Wait(frames=240), application('dendro', 4),
        application('hydro'), application('pyro'), Wait(frames=400)]
    lunar = [application('hydro', 4), Swap(actor='furina', frames=0), application('electro', 4),
        Wait(frames=330), application('pyro', 8), application('hydro', 4),
        application('geo'), application('geo'), application('geo'), Wait(frames=60),
        application('dendro'), Wait(frames=150),
        application('dendro', 0, name='demo.direct_lunar_bloom', reaction=Reaction.LUNAR_BLOOM, dew=1),
        Wait(frames=400)]
    stellar = [application('cryo', 4), Swap(actor='furina', frames=0), application('anemo'),
        Wait(frames=30), application('anemo'), Wait(frames=30), application('anemo'), Wait(frames=121),
        application('electro'), Wait(frames=6), application('cryo'), Wait(frames=6), application('electro'),
        Wait(frames=240), application('cryo', 0, name='demo.direct_stellar_conduct', reaction=Reaction.STELLAR_CONDUCT),
        Wait(frames=600)]
    for case, steps, variants in (
        ('ordinary', ordinary, set()), ('dendro', dendro, set()),
        ('lunar', lunar, {Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE}),
        ('stellar', stellar, {Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL}),
    ):
        party = [dict(character='escoffier', buffs=[Buff(name='demo EM', elemental_mastery=200)]),
                 dict(character='furina')]
        state = {}
        if case == 'stellar':
            party.append(dict(character='vodyanitsa', buffs=[Buff(name='demo HP', flat_hp=50000)]))
            state['vodyanitsa'] = VodyanitsaState(song_active=True, lead_remaining=25, chorus_remaining=10)
        yield case, BattleRequest(party=party, character_states=state,
            reaction_context=ReactionContext(enabled_variants=variants),
            rotations=[Rotation(name=case, steps=steps)], seed=42)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=['all', 'ordinary', 'dendro', 'lunar', 'stellar'], default='all')
    selected = parser.parse_args().case
    for name, request in requests():
        if selected not in ('all', name):
            continue
        result = simulate_battle(request)
        if not result.completed:
            raise RuntimeError(f'{name}: {result.error_path}: {result.error}')
        reactions = sorted({entry.details['reaction'] for entry in result.logs if entry.kind == 'reaction'})
        print(f'{name}: frames={result.duration_frames}, damage={result.total_damage:.2f}, reactions={reactions}')
        print('  attribution:', {k: round(v, 2) for k, v in result.damage_by_character.items()})
        print('  resources:', result.final_state['reactions']['context']['verdant_dew'])


if __name__ == '__main__':
    main()
