"""下坠期间伤害：所有角色统一写作 ``low_plunge[collision=1]`` / ``high_plunge[collision=1]``（skills/plunge.py）。"""
import pytest

from gi_simulator import (ActionCommand, BattleRequest, PartyMember, Rotation, Wait, calculate_action, load_character,
                          simulate_battle)
from gi_simulator.battle.timing import load_battle_timings
from gi_simulator.extensions.registry import characters
from gi_simulator.skills.plunge import collision_key
from gi_simulator.skills.sucrose.actions import cast_low_plunge


def run(char, *actions):
    steps = [ActionCommand(action=a) for a in actions] + [Wait(frames=60)]
    return simulate_battle(BattleRequest(party=[PartyMember(character=load_character(char))],
                                         rotations=[Rotation(steps=steps)], log_mode='full'))


def hits(result):
    return [(e.frame, e.details['skill'], e.details['action']) for e in result.logs if e.kind == 'damage']


def test_collision_key():
    assert collision_key('low_plunge') == 'plunge_collision'
    assert collision_key('fiery_high_plunge') == 'fiery_plunge_collision'
    assert collision_key('normal') is None and collision_key('xlow_plunge') is None


def test_collision_is_the_first_hit_of_the_same_plunge():
    plain, collision = run('sucrose', 'low_plunge'), run('sucrose', 'low_plunge[collision=1]')
    assert collision.completed, collision.error
    assert [h[0] for h in hits(collision)] == [39, 45]
    assert {h[2] for h in hits(collision)} == {'low_plunge'}
    assert '下坠期间伤害' in hits(collision)[0][1]
    assert hits(collision)[1:] == hits(plain)
    assert collision.duration_frames == plain.duration_frames
    # gcsim 的碰撞元素量为 0：不在敌人身上留下风元素（扩散无从谈起，只看附着日志）。
    auras = [e for e in collision.logs if e.kind == 'aura' and e.frame == 39]
    assert not auras


def test_legacy_standalone_collision_merges_into_the_plunge():
    assert hits(run('sucrose', 'plunge_collision', 'low_plunge')) == hits(run('sucrose', 'low_plunge[collision=1]'))
    alone = run('sucrose', 'plunge_collision', 'normal')
    assert not alone.completed and 'low_plunge[collision=1]' in alone.error


@pytest.mark.parametrize('action, message', [
    ('low_plunge[collision=2]', 'collision must be 0 or 1'),
    ('normal[collision=1]', 'does not accept parameters: collision'),
])
def test_invalid_collision(action, message):
    result = run('sucrose', action)
    assert not result.completed and message in result.error


def test_calculate_action_prepends_collision():
    from gi_simulator import ActionRequest
    request = ActionRequest(party=[PartyMember(character=load_character('sucrose'))], action=cast_low_plunge())
    plain = calculate_action(request)
    action = cast_low_plunge().model_copy(update={'params': {'collision': 1}})
    collision = calculate_action(request.model_copy(update={'action': action}))
    assert len(collision.damages) == len(plain.damages) + 1
    assert collision.damages[1].expected == pytest.approx(plain.damages[0].expected)


def _plunging_characters():
    timings = load_battle_timings().actions
    for key in sorted(characters()):
        for plunge in ('low_plunge', 'high_plunge'):
            if f'{key}.{plunge}' in timings and f'{key}.{collision_key(plunge)}' in timings:
                yield key, plunge


@pytest.mark.parametrize('char, plunge', list(_plunging_characters()))
def test_every_character_adds_one_hit_without_moving_the_plunge(char, plunge):
    plain = run(char, plunge, 'normal')
    if not plain.completed:
        pytest.skip(f'{char}.{plunge} needs a setup: {plain.error}')
    collision = run(char, f'{plunge}[collision=1]', 'normal')
    if not collision.completed:
        # 少数下落在 gcsim 里没有碰撞（艾尔海森长按战技后的低空下落等），要明确报错而不是悄悄忽略。
        assert 'collision' in collision.error
        return
    # 只比下落本身的命中：碰撞也是下落攻击伤害，可能提前触发角色的追加攻击（如艾尔海森的光幕，gcsim 同）。
    before = [h for h in hits(plain) if h[2] == plunge]
    after = [h for h in hits(collision) if h[2] == plunge]
    assert after[1:] == before
    assert '下坠期间伤害' in after[0][1] and after[0][0] <= before[0][0]
    assert collision.duration_frames == plain.duration_frames
