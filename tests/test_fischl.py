"""菲谢尔：固定数据、奥兹召唤与攻击、突破四、命座、锁面板与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, ReactionEvent, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.fischl import actions as fs
from gi_simulator.skills.fischl import mechanics
from gi_simulator.skills.fischl.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.fischl.models import FischlState
from gi_simulator.skills.fischl.validation import validate_data

ID = 10000031
RAIDEN = 10000052
FIXTURES = Path(__file__).with_name('fixtures') / 'fischl'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['fischl']
TEAM = ('raidenshogun', 'nahida', 'kukishinobu')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, active=0):
    r = ActionRequest(action=fs.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('fischl'), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in TEAM)])
    mechanics.initialize_state(r)
    return r


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('fischl')
    assert registration.energy_max == 60 and registration.constellation_id == 3101
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert fs.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/fischl.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('30%', '20%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


def test_skill_summons_oz_and_c1_c2():
    r, skill = step(request(2), fs.cast_skill())
    b = skill.damages[0].breakdown
    assert b.skill_multiplier * b.talent_multiplier == pytest.approx(param('combat2', 'param2') + 2)
    assert state(r).oz and [(e.key, e.duration) for e in skill.state_events] == [('fischl.oz', pytest.approx(618 / 60))]
    _, tick = step(r, fs.cast_oz_tick())
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1'))
    # 一命：奥兹不在场时普攻追加 22% 攻击力协同攻击。
    _, normal = step(request(1), fs.cast_normal(1))
    assert [d.breakdown.skill_multiplier for d in normal.damages] == [pytest.approx(param('combat1', 'param1')),
                                                                      pytest.approx(.22)]
    _, with_oz = step(r.model_copy(update={'party': request(1).party}), fs.cast_normal(1))
    assert len(with_oz.damages) == 1


def test_burst_c4_and_a4_conditions():
    _, burst = step(request(4), fs.cast_burst())
    assert [d.breakdown.skill_multiplier for d in burst.damages] == [pytest.approx(2.22), pytest.approx(param('combat3', 'param1'))]
    r, _ = step(request(active=1), fs.cast_skill())
    on = ReactionEvent(source_id=RAIDEN, reaction='aggravate', elements=['electro', 'dendro'])
    assert mechanics.a4_triggered(r, on)
    assert not mechanics.a4_triggered(r, on.model_copy(update={'source_id': 10000073}))  # 非场上角色
    assert mechanics.a4_triggered(r, ReactionEvent(source_id=RAIDEN, reaction='swirl', elements=['anemo', 'electro']))
    assert not mechanics.a4_triggered(r, ReactionEvent(source_id=RAIDEN, reaction='swirl', elements=['anemo', 'hydro']))
    assert not mechanics.a4_triggered(request(active=1), on)
    assert not state(mechanics.expire_fischl(r, 'oz')).oz


def test_state_roundtrip():
    s = FischlState(oz=True, oz_level=13)
    assert FischlState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps, cons=0):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('fischl'), constellation=cons),
               *(PartyMember(character=load_character(k)) for k in TEAM)],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


def starts(out, action):
    return [e.frame for e in out.logs if e.kind == 'action_start' and e.actor == ID and e.details['action'] == action]


def test_battle_skill_oz_ticks_and_snapshot():
    out = battle([ActionCommand(action='skill'), Wait(frames=700)])
    assert out.completed, out.error
    # 第 18 帧召唤，64 帧后首次攻击，之后每 59 帧，共 10 次；召唤时锁定面板。
    assert starts(out, 'oz_tick') == [82 + 59 * k for k in range(10)]
    assert any(e.kind == 'stat_snapshot' and e.actor == ID for e in out.logs)
    assert not out.final_state['characters'][str(ID)]['oz']


def test_battle_burst_spawn_full_and_after_swap():
    full = battle([ActionCommand(action='burst'), Wait(frames=200)])
    assert full.completed, full.error
    assert starts(full, 'oz_summon') == [113] and starts(full, 'oz_tick')[0] == 113 + 69
    early = battle([ActionCommand(action='burst'), Swap(actor='raidenshogun'), Wait(frames=200)])
    assert early.completed, early.error
    swap_end = 24 + 12
    assert starts(early, 'oz_summon') == [swap_end + 1] and starts(early, 'oz_tick')[0] == swap_end + 1 + 75


def test_battle_c6_coordinated_and_recast():
    out = battle([ActionCommand(action='skill'), Swap(actor='raidenshogun'), ActionCommand(action='normal'),
                  ActionCommand(action='normal'), Wait(frames=30)], cons=6)
    assert out.completed, out.error
    assert len(starts(out, 'c6')) == 2
    out = battle([ActionCommand(action='skill'), Wait(frames=100), ActionCommand(action='skill_recast'),
                  Wait(frames=100)])
    assert out.completed, out.error
    recast = starts(out, 'skill_recast')[0]
    assert recast + 2 + 60 in starts(out, 'oz_tick')
