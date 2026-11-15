"""Readable normal and ranked-reaction logs, using custom engine-demo attacks.

Run: python -m examples.attack_logs
These elemental attacks are examples, not the characters' actual skill kits.
"""
from gi_simulator import (BattleRequest, Buff, ReactionContext, Reaction, Rotation,
                         Swap, Wait, simulate_battle)
from examples.reactions import application


def requests():
    yield '普通攻击', BattleRequest(party=[dict(character='escoffier',
        buffs=[Buff(name='演示攻击增益', attack_percent=20)])],
        rotations=[Rotation(steps=[application('cryo', 0)])], log_mode='attacks', seed=42)
    yield '多人月感电', BattleRequest(party=[
        dict(character='escoffier', buffs=[Buff(name='演示精通增益 A', elemental_mastery=200)]),
        dict(character='furina', buffs=[Buff(name='演示精通增益 B', elemental_mastery=300)])],
        rotations=[Rotation(steps=[application('hydro'), Swap(actor='furina', frames=0),
                                   application('electro'), Wait(frames=9)])],
        reaction_context=ReactionContext(enabled_variants={Reaction.LUNAR_CHARGED}),
        log_mode='attacks', seed=42)


def main():
    for name, request in requests():
        result = simulate_battle(request)
        if not result.completed:
            raise RuntimeError(result.error)
        print(f'[{name}]')
        print(result.format_attacks())


if __name__ == '__main__':
    main()
