"""玛拉妮：固定数据、夜魂加持与鲨鲨撕咬、浪势充能、豚豚球、爆瀑飞弹、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import NightsoulBurstEvent
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.mualani import actions as ml
from gi_simulator.skills.mualani import mechanics
from gi_simulator.skills.mualani.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.mualani.models import MualaniState
from gi_simulator.skills.mualani.validation import validate_data

ID = 10000102
FIXTURES = Path(__file__).with_name('fixtures') / 'mualani'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['mualani']
TEAM = ('xilonen', 'bennett', 'kaedeharakazuha')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0):
    return ActionRequest(action=ml.cast_skill(), party=[
        PartyMember(character=load_character('mualani'), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in TEAM)])


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def bite_ratio(result):
    b = result.damages[0].breakdown
    return b.skill_multiplier * b.talent_multiplier


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('mualani')
    assert registration.energy_max == 60 and registration.constellation_id == 10201
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert ml.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/mualani.json'
    data = json.loads(path.read_text())
    data['c1']['description'] = data['c1']['description'].replace('66%', '60%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c1'):
        validate_data(tmp_path)


def test_blessing_bite_and_momentum():
    r, _ = step(request(), ml.cast_skill())
    assert state(r).blessing and state(r).nightsoul == 60 and state(r).momentum == 0
    with pytest.raises(ValueError, match='shark_bite'):
        step(r, ml.cast_normal(1))
    mechanics.gain_momentum(state(r))
    mechanics.gain_momentum(state(r))
    r, bite = step(r, ml.cast_bite())
    assert bite.damages[0].breakdown.scaling_stat.value == 'hp'
    assert bite_ratio(bite) == pytest.approx(param('combat2', 'param1') + 2 * param('combat2', 'param2'))
    assert state(r).momentum == 0
    with pytest.raises(ValueError, match='Wave Momentum'):
        step(r, ml.cast_bite(surging=True))
    for _ in range(4):
        mechanics.gain_momentum(state(r))
    assert state(r).momentum == 3
    r, surging = step(r, ml.cast_bite(surging=True))
    assert bite_ratio(surging) == pytest.approx(param('combat2', 'param1') + 3 * param('combat2', 'param2')
                                                + param('combat2', 'param3'))
    # 突破一：巨浪鲨鲨撕咬产生豚豚球，拾取时恢复 20 点夜魂值。
    assert state(r).puffers == 1 and state(r).puffer_pending == 1
    state(r).nightsoul = 30
    r = mechanics.expire_mualani(r, 'puffer')
    assert state(r).nightsoul == 50 and state(r).puffer_pending == 0
    with pytest.raises(ValueError, match='Sharky'):
        step(request(), ml.cast_bite())


def test_bite_locks_momentum_at_cast():
    # gcsim：出手时锁定浪势充能层数，出手后到命中前获得的层数不计入倍率，并在命中时一并清除。
    r, _ = step(request(), ml.cast_skill())
    state(r).momentum = 2
    cast = r.model_copy(deep=True, update={'action': ml.cast_bite(), 'caster_index': 0, 'active_index': 0})
    mechanics.build_effects(cast)
    s = state(cast)
    assert s.bite_momentum == 2
    mechanics.gain_momentum(s)
    assert mechanics.bite_multiplier(s, cast.party[0], 10, False) == pytest.approx(
        param('combat2', 'param1') + 2 * param('combat2', 'param2'))


def test_surf_costs_and_exit():
    r, _ = step(request(), ml.cast_skill())
    r, _ = step(r, ml.cast_surf('dash'))
    assert state(r).nightsoul == 50 and state(r).after_dash
    r, _ = step(r, ml.cast_surf('jump'))
    assert state(r).nightsoul == 36 and not state(r).after_dash
    r, _ = step(r, ml.cast_surf('jump'))
    assert state(r).nightsoul == 34
    state(r).nightsoul = 5
    r, empty = step(r, ml.cast_surf('dash'))
    assert [(e.key, e.operation) for e in empty.state_events] == [('mualani.blessing', 'clear')]
    r, _ = step(r, ml.cast_skill_exit())
    assert not state(r).blessing


def test_c1_c2_c6():
    r, _ = step(request(2), ml.cast_skill())
    assert state(r).momentum == 2
    r, _ = step(request(1), ml.cast_skill())
    def base(level=10):
        return param('combat2', 'param1', level) + 3 * param('combat2', 'param2', level) + param('combat2', 'param3', level)
    state(r).momentum = 3
    r, first = step(r, ml.cast_bite(surging=True))
    state(r).momentum = 3
    r, second = step(r, ml.cast_bite(surging=True))
    assert bite_ratio(first) == pytest.approx(base() + .66) and bite_ratio(second) == pytest.approx(base())
    r, _ = step(request(6), ml.cast_skill())
    for _ in range(2):
        state(r).momentum = 3
        r, bite = step(r, ml.cast_bite(surging=True))
        assert bite_ratio(bite) == pytest.approx(base(13) + .66)  # 三命提升三级


def test_c2_second_puffer():
    r, _ = step(request(2), ml.cast_skill())
    s = state(r)
    s.puffers, s.puffer_pending, s.nightsoul, s.momentum = 2, 1, 10, 0
    r = mechanics.expire_mualani(r, 'puffer')
    assert state(r).nightsoul == 42 and state(r).momentum == 1


def test_burst_missile_a4_and_c4():
    r = request(4)
    mechanics.initialize_state(r)
    effects = ActionEffects()
    for _ in range(4):
        mechanics.on_event(r, NightsoulBurstEvent(source_id=10000103), effects)
    assert state(r).a4_stacks == 3
    r, burst = step(r, ml.cast_burst())
    assert not burst.damages and burst.periodic_effects[0].effect_id == 'mualani.missile'
    assert burst.periodic_effects[0].snapshot and state(r).a4_stacks == 0 and state(r).burst_stacks == 3
    r, missile = step(r, burst.periodic_effects[0].action)
    assert bite_ratio(missile) == pytest.approx(param('combat3', 'param1') + .45)
    assert [b.damage_bonus for b in collect_character_buffs(r, 0)] == [pytest.approx(.75)]


def test_state_roundtrip():
    s = MualaniState(blessing=True, nightsoul=33.5, momentum=2, puffers=1, puffer_pending=1, c1_ready=False,
                     a4_stacks=2, burst_stacks=1, bite_momentum=3, after_dash=True, skill_level=13)
    assert MualaniState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps, cons=0):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('mualani'), constellation=cons),
               *(PartyMember(character=load_character(k)) for k in TEAM)],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1, auto_nightsoul_burst=False))


def actions(out):
    return [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start' and e.actor == ID]


def momentum_frames(out):
    return [e.frame for e in out.logs if e.kind == 'mechanism'
            and e.details['trace']['mechanism_id'] == 'character:mualani.momentum']


def test_battle_walk_momentum_and_surging_bite():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='walk_90'), ActionCommand(action='normal'),
                  Wait(frames=200)])
    assert out.completed, out.error
    # 战技第 19 帧可衔接行走；接触后下一帧叠层，同一敌人两次接触相隔 44 帧。
    assert actions(out) == [(0, 'skill'), (19, 'surf_walk_90'), (109, 'surging_bite')]
    assert momentum_frames(out) == [21, 65, 109]
    particles = [e for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID]
    assert len(particles) == 1 and particles[0].details['count'] in (4, 5)


def test_battle_bite_cooldown_and_depletion():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal')])
    # 鲨鲨撕咬命中后 1.8 秒冷却，衔接帧取冷却结束（第 5 + 115 帧）。
    assert out.completed, out.error
    assert actions(out)[1:] == [(5, 'shark_bite'), (120, 'shark_bite')]
    out = battle([ActionCommand(action='skill'), Wait(frames=400), ActionCommand(action='skill')])
    # 60 点夜魂值从第 8 帧起每 6 帧消耗 1 点，第 362 帧耗尽；战技冷却从结束时起算 6 秒。
    assert not out.completed and out.error == 'mualani.skill cooldown: ready at frame 722'


def test_battle_swap_ends_blessing():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='dash'), Swap(actor='bennett'), Wait(frames=30)])
    assert out.completed, out.error
    assert ('surf_dash' in [a for _, a in actions(out)])
    assert not out.final_state['characters'][str(ID)]['blessing']


def test_generic_walk_for_other_characters():
    out = simulate_battle(BattleRequest(party=[PartyMember(character=load_character('bennett'))],
                                        rotations=[Rotation(steps=[ActionCommand(action='walk_45'),
                                                                   ActionCommand(action='skill')])],
                                        log_mode='full'))
    assert out.completed, out.error
    starts = [(e.frame, e.details['action']) for e in out.logs if e.kind == 'action_start']
    assert starts == [(0, 'walk_45'), (45, 'skill')]


def test_hooks_ignore_raw_skill_actions():
    """反应、挂载效果等以原始 ``Skill`` 结算的命中没有 ``character_id``，玛拉妮的钩子不应报错。"""
    from gi_simulator.models.skill import Skill
    raw = Skill(name='外部伤害', multiplier=100, element='hydro')
    result = calculate_action(request(cons=6).model_copy(update={'action': raw, 'caster_index': 1}))
    assert result.damages
