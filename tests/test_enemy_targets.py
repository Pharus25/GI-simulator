"""Optional enemy HP, defeat, incoming aura, and swirl spreading to extra enemies."""
from gi_simulator import (
    ActionCommand, ActionTiming, BattleRequest, Enemy, Rotation, Skill, simulate_battle,
)
def _hit(element, **command):
    return ActionCommand(
        action=Skill(name=element, multiplier=500, element=element),
        timing=ActionTiming(duration_frames=0, hit_frames=[0], icd_frames=0),
        **command,
    )


def test_unset_hp_does_not_record_a_defeat():
    out = simulate_battle(BattleRequest(
        party=[dict(character='kaeya')],
        rotations=[Rotation(steps=[_hit('none')])],
    ))
    assert out.completed, out.error
    assert not any(event.kind == 'enemy_defeat' for event in out.logs)


def test_hp_reaching_zero_defeats_once_and_stacks_blackcliff():
    out = simulate_battle(BattleRequest(
        party=[dict(character='kaeya', weapon='blackclifflongsword')],
        enemy=Enemy(level=1, hp=1),
        rotations=[Rotation(steps=[_hit('none'), _hit('none')])],
    ))
    assert out.completed, out.error
    defeats = [event for event in out.logs if event.kind == 'enemy_defeat']
    assert len(defeats) == 1
    owner = next(iter(out.character_names))
    stacks = out.final_state['equipment'][str(owner)]['effects']['weapon:blackclifflongsword']['slots']
    assert sum(stacks) == 1


def test_elemental_hit_applies_a_self_aura():
    out = simulate_battle(BattleRequest(
        party=[dict(character='kaeya')],
        rotations=[Rotation(steps=[_hit('none', incoming_damage=100, incoming_element='pyro')])],
    ))
    assert out.completed, out.error
    assert any(event.kind == 'self_aura' and event.details.get('source') == 'enemy'
               and event.details['element'] == 'pyro' for event in out.logs)


def test_swirl_spreads_the_absorbed_element_to_extra_enemies():
    out = simulate_battle(BattleRequest(
        party=[dict(character='sucrose')],
        extra_enemies=[Enemy()],
        rotations=[Rotation(steps=[_hit('pyro'), _hit('anemo')])],
    ))
    assert out.completed, out.error
    spread = [event for event in out.logs if event.kind == 'aura' and event.details.get('target') == 1]
    assert spread and 'pyro' in spread[-1].details['auras']
