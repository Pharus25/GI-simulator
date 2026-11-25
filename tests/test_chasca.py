"""恰斯卡：固定数据、夜魂加持、追影弹装填与元素转化、索魂命袭、突破与命座、按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.events import NightsoulConsumeEvent
from gi_simulator.skills.chasca import actions as ch
from gi_simulator.skills.chasca import mechanics
from gi_simulator.skills.chasca.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.chasca.models import ChascaInputs, ChascaState
from gi_simulator.skills.chasca.validation import validate_data

ID = 10000104
BENNETT = 10000032
FIXTURES = Path(__file__).with_name('fixtures') / 'chasca'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['chasca']
TEAM = ('bennett', 'furina', 'citlali')          # 火、水、冰各一名
SINGLE = ('bennett', 'sucrose', 'kaedeharakazuha')  # 只有一名火元素角色


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


LEVELS = (20, 40, 50, 60, 70, 80, 90)  # 各突破阶段的最高等级


def party(cons=0, team=TEAM, ascension=6):
    chasca = load_character('chasca', level=LEVELS[ascension], ascension=ascension)
    return [PartyMember(character=chasca, constellation=cons),
            *(PartyMember(character=load_character(k)) for k in team)]


def request(cons=0, team=TEAM, ascension=6):
    return ActionRequest(action=ch.cast_skill(), party=party(cons, team, ascension))


def step(r, action, inputs=None):
    update = {'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True}
    if inputs is not None:
        update['character_inputs'] = {ID: inputs}
    r = r.model_copy(deep=True, update=update)
    result = calculate_action(r)
    return apply_action_result(r, result), result


def blessed(cons=0, team=TEAM, ascension=6):
    r, _ = step(request(cons, team, ascension), ch.cast_skill())
    return r


def battle(steps, cons=0, team=TEAM, ascension=6, seed=7):
    return simulate_battle(BattleRequest(party=party(cons, team, ascension), damage_mode='expected', seed=seed,
                                         rotations=[Rotation(steps=steps)]))


def starts(result, action):
    return [log for log in result.logs if log.kind == 'action_start' and log.actor == ID
            and log.details.get('action') == action]


# ---- 数据 ------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('chasca')
    assert registration.energy_max == 60 and registration.constellation_id == 10401
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    component = DEFINITION.components[key]
    combat, name, _, _ = component.rule
    assert ch.damage(key, level=10).multiplier == pytest.approx(param(combat, name) * component.ratio)


def test_component_damage_types():
    assert ch.damage('multitarget_tap').damage_type == 'normal'
    assert {ch.damage(k).damage_type for k in ('shadowhunt_shell', 'shining_shell', 'burning_shell', 'c2_blast')} == {'charged'}
    assert ch.damage('burning_shining_shell').multiplier == pytest.approx(param('combat2', 'param4') * 1.5)
    assert ch.damage('c4_blast').multiplier == pytest.approx(4.0)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/chasca.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('120%', '100%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


# ---- 装填 ------------------------------------------------------------------------------------

def test_deterministic_magazine():
    r = request()
    # 三种元素：附灵转化 100% 取第一种；第六、五、四枚依次为班尼特、芙宁娜、茜特菈莉。
    assert mechanics.load_magazine(r) == ['anemo', 'anemo', 'pyro', 'cryo', 'hydro', 'pyro']
    assert mechanics.load_magazine(request(cons=1)) == ['anemo', 'pyro', 'pyro', 'cryo', 'hydro', 'pyro']
    # 一名火元素角色：附灵转化不足 100%，只有第六枚转化；未突破一时同样只转化第六枚。
    assert mechanics.load_magazine(request(team=SINGLE)) == ['anemo'] * 5 + ['pyro']
    assert mechanics.load_magazine(request(ascension=0)) == ['anemo', 'anemo', 'anemo', 'cryo', 'hydro', 'pyro']
    assert mechanics.conversion_chance(request(team=SINGLE)) == pytest.approx(.333)
    assert mechanics.conversion_chance(request(cons=1, team=SINGLE)) == pytest.approx(.666)


def test_random_magazine_draws_members_without_replacement():
    r = request()
    for seed in range(20):
        values = iter([(seed * 0.137 + i * 0.29) % 1 for i in range(10)])
        magazine = mechanics.load_magazine(r, lambda: next(values))
        assert magazine[:2] == ['anemo', 'anemo'] and magazine[2] in ('pyro', 'hydro', 'cryo')
        assert sorted(magazine[3:]) == ['cryo', 'hydro', 'pyro']
    # 一名角色：几率判定失败时第三枚保持风元素，第六枚为火元素。
    assert mechanics.load_magazine(request(team=SINGLE), lambda: .9) == ['anemo'] * 5 + ['pyro']


def test_burst_and_burning_elements():
    r = request()
    assert mechanics.burst_elements(r) == ['pyro', 'hydro', 'cryo'] * 2
    shuffled = mechanics.burst_elements(r, lambda: .5)
    assert sorted(shuffled) == sorted(['pyro', 'hydro', 'cryo'] * 2)
    assert mechanics.burning_element(request(team=('sucrose', 'kaedeharakazuha', 'xilonen'))) is None
    assert mechanics.burning_element(r, lambda: .99) == 'cryo'


# ---- 显式动作 --------------------------------------------------------------------------------

def test_blessing_actions_and_errors():
    r = blessed()
    state = r.character_states[ID]
    assert state.blessing and state.nightsoul == 80
    with pytest.raises(ValueError, match='multitarget_normal'):
        step(r, ch.cast_normal(1))
    with pytest.raises(ValueError, match='skill_exit'):
        step(r, ch.cast_skill())
    with pytest.raises(ValueError, match="Nightsoul's Blessing"):
        step(request(), ch.cast_volley())
    r, result = step(r, ch.cast_blessing_dash())
    assert r.character_states[ID].nightsoul == pytest.approx(80 - 13.3)
    r, result = step(r, ch.cast_tap())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param2'))
    assert any(s.key == 'nightsoul_blessing' for s in result.combat_statuses)
    r, _ = step(r, ch.cast_skill_exit())
    assert not r.character_states[ID].blessing and r.character_states[ID].nightsoul == 0


def test_dash_emits_nightsoul_consumption():
    r = blessed()
    effects = mechanics.build_effects(r.model_copy(deep=True, update={'action': ch.cast_blessing_dash()}))
    assert [type(e) for e in effects.emitted_events] == [NightsoulConsumeEvent]
    assert effects.emitted_events[0].amount == pytest.approx(13.3)


def test_volley_order_elements_and_a1_bonus():
    r = blessed()
    _, result = step(r, ch.cast_volley())
    multipliers = [d.breakdown.skill_multiplier for d in result.damages]
    shining, shell = param('combat2', 'param4'), param('combat2', 'param3')
    # 后装填的先发射：火（第六枚）、水、冰、火（附灵转化），最后两枚风元素。
    assert multipliers == pytest.approx([shining] * 4 + [shell] * 2)
    assert [d.breakdown.damage_bonus_multiplier for d in result.damages][:4] == pytest.approx([1.65] * 4)
    assert result.damages[4].breakdown.damage_bonus_multiplier == pytest.approx(1)
    # 装填 3 枚：只发射前三枚（第三枚附灵转化），先发射第三枚。
    _, result = step(r, ch.cast_volley(3))
    assert [d.breakdown.skill_multiplier for d in result.damages] == pytest.approx([shining, shell, shell])
    # 突破一的增伤按种类：一名火元素角色 15%。
    _, result = step(blessed(team=SINGLE), ch.cast_volley())
    assert result.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.15)


def test_explicit_magazine_and_loaded_inputs():
    r = blessed()
    inputs = ChascaInputs(magazine=['anemo'] * 5 + ['cryo'], loaded=2)
    _, result = step(r, ch.cast_volley(), inputs)
    assert [d.breakdown.skill_multiplier for d in result.damages] == pytest.approx([param('combat2', 'param3')] * 2)
    with pytest.raises(ValueError, match='cannot load'):
        step(r, ch.cast_volley(2), ChascaInputs(loaded=3))


def test_c2_followup_once_per_volley_and_c6_crit_damage():
    r = blessed(cons=6)
    r, result = step(r, ch.cast_volley(), ChascaInputs(c6_instant=True))
    assert [f.reason for f in result.followups] == ['枪口，灼烧的轻烟']
    assert result.followups[0].skill.element.name == 'PYRO'
    assert all(d.effective_crit_damage == pytest.approx(.5 + 1.2) for d in result.damages)
    _, plain = step(r, ch.cast_volley())
    assert all(d.effective_crit_damage == pytest.approx(.5) for d in plain.damages)
    with pytest.raises(ValueError, match='C6'):
        step(blessed(cons=5), ch.cast_volley(), ChascaInputs(c6_instant=True))
    with pytest.raises(ValueError, match='C6'):
        step(r, ch.cast_volley(4), ChascaInputs(c6_instant=True))


def test_burst_shells_and_c4():
    r = blessed(cons=4)
    _, result = step(r, ch.cast_burst())
    multipliers = [d.breakdown.skill_multiplier for d in result.damages]
    assert multipliers == pytest.approx([param('combat3', 'param1')] + [param('combat3', 'param3')] * 6)
    assert [e.amount for e in result.energy_events if e.reason == '星火，瞬息的击发'] == [1.5] * 6
    assert [f.reason for f in result.followups] == ['星火，瞬息的击发']
    _, result = step(blessed(team=SINGLE), ch.cast_burst())
    multipliers = [d.breakdown.skill_multiplier for d in result.damages]
    assert multipliers[1:] == pytest.approx([param('combat3', 'param3')] * 2 + [param('combat3', 'param2')] * 4)
    with pytest.raises(ValueError, match='burst_elements'):
        step(r, ch.cast_burst(), ChascaInputs(burst_elements=['pyro'] * 6))


def test_burning_shell_requires_a4():
    r = request()
    _, result = step(r, ch.cast_burning_shell(), ChascaInputs(burning_element='hydro'))
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param4') * 1.5)
    _, result = step(r, ch.cast_burning_shell())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param3') * 1.5)
    with pytest.raises(ValueError, match='burning_element'):
        step(request(team=SINGLE), ch.cast_burning_shell(), ChascaInputs(burning_element='hydro'))
    with pytest.raises(ValueError, match='ascension 4'):
        step(request(ascension=3), ch.cast_burning_shell())


def test_state_and_inputs_roundtrip():
    state = ChascaState(blessing=True, nightsoul=12.5, magazine=['anemo'] * 5 + ['pyro'])
    assert ChascaState.model_validate(state.model_dump()) == state
    inputs = ChascaInputs(magazine=['anemo'] * 6, loaded=3, c6_instant=True, burst_elements=['cryo', 'cryo'])
    assert ChascaInputs.model_validate_json(inputs.model_dump_json()) == inputs
    with pytest.raises(ValueError):
        ChascaInputs(magazine=['anemo'] * 5)


# ---- 按帧战斗 --------------------------------------------------------------------------------

def test_battle_blessing_drain_cooldown_and_particles():
    result = battle([ActionCommand(action='skill'), Wait(frames=700)])
    assert result.completed, result.error
    state = result.final_state['characters'][str(ID)]
    assert not state['blessing']
    # 夜魂值 80 点、每 6 帧 0.8 点：第 600 帧结束，战技冷却 6.5 秒从结束时起算。
    assert result.final_state['cooldowns'][f'{ID}.skill'] == 600 + 390
    ends = [log.frame for log in result.logs if log.kind == 'resource' and log.actor == ID]
    assert ends == [600]


def test_battle_volleys_truncate_when_blessing_ends():
    result = battle([ActionCommand(action='skill'), *[ActionCommand(action='charged_attack') for _ in range(5)],
                     ActionCommand(action='burst')])
    assert result.completed, result.error
    volleys = starts(result, 'charged_shadowhunt_6')
    assert [log.frame for log in volleys] == [17, 143, 269, 395, 521]
    assert volleys[0].details['timing']['hit_frames'] == [112, 115, 118, 121, 124, 127]
    # 第五次在第 600 帧加持结束：结束后 10 帧内装填了 4 枚，下坠后另需 29 + 39 帧才能施放爆发。
    assert volleys[-1].details['timing']['hit_frames'] == [93, 96, 99, 102]
    assert starts(result, 'burst')[0].frame == 600 + 29 + 39
    particles = [log for log in result.logs if log.kind == 'particles_spawn' and log.actor == ID]
    assert len(particles) == 1 and particles[0].details.get('count') == 5


def test_battle_tap_windup_dash_exit_and_plunge():
    result = battle([ActionCommand(action='skill'), ActionCommand(action='normal'), ActionCommand(action='normal'),
                     ActionCommand(action='dash'), ActionCommand(action='charged_attack'), ActionCommand(action='skill'),
                     ActionCommand(action='low_plunge')])
    assert result.completed, result.error
    taps = starts(result, 'multitarget_normal')
    assert [t.details['timing']['hit_frames'] for t in taps] == [[18], [11]]
    # 冲刺之后长按有 11 帧前摇。
    assert starts(result, 'charged_shadowhunt_6')[0].details['timing']['hit_frames'][0] == 11 + 108 + 4
    assert starts(result, 'skill_exit') and starts(result, 'low_plunge')
    late = battle([ActionCommand(action='low_plunge')])
    assert not late.completed and 'low_plunge' in late.error


def test_battle_rejects_swap_and_jump_during_blessing():
    result = battle([ActionCommand(action='skill'), Swap(actor=BENNETT)])
    assert not result.completed and "Nightsoul's Blessing" in result.error
    result = battle([ActionCommand(action='skill'), ActionCommand(action='jump')])
    assert not result.completed and 'jump' in result.error
    ok = battle([ActionCommand(action='skill'), ActionCommand(action='skill'), Swap(actor=BENNETT)])
    assert ok.completed, ok.error


def test_battle_a4_on_nightsoul_burst():
    result = battle([ActionCommand(action='skill'), Wait(frames=80)])
    assert any(name.startswith('流焰追影弹') for name in result.damage_by_skill)
    shells = starts(result, 'burning_shell')
    assert shells and shells[0].frame == 3  # 共鸣伤害触发夜魂迸发，60 帧后命中
    early = battle([ActionCommand(action='skill'), Wait(frames=80)], ascension=3)
    assert not any(name.startswith('流焰追影弹') for name in early.damage_by_skill)


def test_battle_c6_instant_charge_and_gate():
    steps = [ActionCommand(action='skill'), *[ActionCommand(action='charged_attack') for _ in range(3)]]
    result = battle(steps, cons=6)
    assert result.completed, result.error
    hits = [v.details['timing']['hit_frames'][0] for v in starts(result, 'charged_shadowhunt_6')]
    # 六命蓄力 83 帧；第一次装填转化子弹后获得命袭，第二次立即完成（4 帧），第三次命袭仍在 3 秒限制内。
    assert hits == [83 + 4, 4 + 4, 83 + 4]
    assert '枪口，灼烧的轻烟' in result.damage_by_skill


def test_battle_is_deterministic_per_seed():
    steps = [ActionCommand(action='skill'), *[ActionCommand(action='charged_attack') for _ in range(4)],
             ActionCommand(action='burst')]
    assert battle(steps, seed=3).total_damage == battle(steps, seed=3).total_damage
