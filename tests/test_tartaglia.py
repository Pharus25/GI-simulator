"""达达利亚：固定数据、远程 / 近战状态、断流与断流·闪 / 斩 / 爆、诸武精通、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.tartaglia import actions as tg
from gi_simulator.skills.tartaglia import mechanics
from gi_simulator.skills.tartaglia.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.tartaglia.validation import validate_data

ID = 10000033
FIXTURES = Path(__file__).with_name('fixtures') / 'tartaglia'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['tartaglia']
TEAM = ('xiangling', 'bennett', 'kaedeharakazuha')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, team=TEAM):
    return ActionRequest(action=tg.cast('skill'), party=[
        PartyMember(character=load_character('tartaglia'), constellation=cons),
        *(PartyMember(character=load_character(k)) for k in team)])


def step(r, action, *, critical=None, count=None):
    update = {'action': action, 'caster_index': 0, 'active_index': 0}
    if critical is not None:
        update['hit_contexts'] = [HitContext(critical=critical) for _ in range(count or 1)]
    r = r.model_copy(deep=True, update=update)
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def ratio(result, index=0):
    b = result.damages[index].breakdown
    return b.skill_multiplier * b.talent_multiplier


def followup_keys(result):
    return [f.skill.source.key for f in result.followups]


def events(result):
    return [(e.key.removeprefix('tartaglia.'), e.operation) for e in result.state_events]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('tartaglia')
    assert registration.energy_max == 60 and registration.constellation_id == 3301
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert tg.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_damage_types_follow_talent_text():
    types = {key: tg.damage(key, level=10) for key in ('riptide_flash', 'riptide_slash', 'riptide_blast',
                                                        'melee_normal_attack_1', 'melee_charged_attack_hit_1')}
    assert types['riptide_flash'].damage_type == 'normal'
    assert types['riptide_slash'].damage_type == 'skill'
    assert types['riptide_blast'].damage_type == 'burst'
    assert types['melee_normal_attack_1'].damage_type == 'normal'
    assert types['melee_charged_attack_hit_1'].damage_type == 'charged'


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/tartaglia.json'
    data = json.loads(path.read_text())
    data['c1']['description'] = data['c1']['description'].replace('20%', '25%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c1'):
        validate_data(tmp_path)


def test_master_of_weaponry_raises_party_normal_attack_level():
    # 诸武精通：普攻 10 级按 11 级结算，队友同样受益；战技倍率不受影响。
    _, shot = step(request(), tg.cast('normal_attack_1'))
    assert ratio(shot) == pytest.approx(param('combat1', 'param1', 11))
    party = request()
    xiangling = party.model_copy(deep=True, update={'caster_index': 1, 'active_index': 1, 'action': DEFINITION.action(
        'normal_attack_1', 10).model_copy(update={'character_key': 'xiangling', 'character_id': 10000023})})
    hit = calculate_action(xiangling)
    xiangling_alone = ActionRequest(action=xiangling.action, party=[PartyMember(character=load_character('xiangling'))])
    alone = calculate_action(xiangling_alone)
    assert ratio(hit) / ratio(alone) == pytest.approx(
        json.loads(Path('assets/genshindb/stats/talents.json').read_text())['xiangling']['combat1']['param1'][10]
        / json.loads(Path('assets/genshindb/stats/talents.json').read_text())['xiangling']['combat1']['param1'][9])
    _, skill = step(request(), tg.cast('skill'))
    assert ratio(skill) == pytest.approx(param('combat2', 'param1'))


def test_charged_shot_applies_riptide_then_flashes():
    r, first = step(request(), tg.cast('charged_attack'))
    # 第一发只施加断流（断流·闪先于施加判定），持续 10 秒（未突破）或 18 秒（突破一）。
    assert state(r).riptide and followup_keys(first) == []
    assert ('riptide', 'activate') in events(first)
    duration = next(e.duration for e in first.state_events if e.key == 'tartaglia.riptide')
    assert duration == (18 if r.party[0].character.ascension >= 1 else 10)
    r, second = step(r, tg.cast('charged_attack'))
    assert followup_keys(second) == ['riptide_flash'] * 3 and state(r).flash_icd
    assert ('riptide', 'refresh') in events(second) and ('flash_icd', 'refresh') in events(second)
    flash = second.followups[0].skill
    assert flash.multiplier == pytest.approx(param('combat1', 'param9', 11))
    r, third = step(r, tg.cast('charged_attack'))
    assert followup_keys(third) == []
    r = mechanics.expire_tartaglia(r, 'flash_icd')
    _, fourth = step(r, tg.cast('charged_attack'))
    assert followup_keys(fourth) == ['riptide_flash'] * 3
    # 非满蓄力瞄准射击在远程状态不施加断流。
    plain, _ = step(request(), tg.cast('aimed_shot'))
    assert not state(plain).riptide


def test_melee_stance_attacks_use_skill_level_and_slash():
    r, _ = step(request(), tg.cast('charged_attack'))
    with pytest.raises(ValueError, match='Melee Stance'):
        step(r, tg.cast('melee_normal_attack_1'))
    r, _ = step(r, tg.cast('skill', level=8))
    assert state(r).melee and state(r).skill_level == 8
    with pytest.raises(ValueError, match='Ranged Stance'):
        step(r, tg.cast('normal_attack_1'))
    r, n6 = step(r, tg.cast('melee_normal_attack_6'), critical=False, count=2)
    assert [ratio(n6, i) for i in range(2)] == pytest.approx([param('combat2', 'param7', 8), param('combat2', 'param8', 8)])
    # 两段命中只引发一次断流·斩（1.5 秒一次），倍率按战技等级。
    assert followup_keys(n6) == ['riptide_slash'] and state(r).slash_icd
    assert n6.followups[0].skill.multiplier == pytest.approx(param('combat2', 'param11', 8))
    r = mechanics.expire_tartaglia(r, 'slash_icd')
    r, charged = step(r, tg.cast('melee_charged_attack'), critical=False, count=2)
    assert [ratio(charged, i) for i in range(2)] == pytest.approx([param('combat2', 'param9', 8),
                                                                   param('combat2', 'param10', 8)])
    assert followup_keys(charged) == ['riptide_slash']
    r, exit_ = step(r, tg.cast('skill_exit'))
    assert not state(r).melee and ('melee', 'clear') in events(exit_)


def test_a4_crit_applies_riptide_and_slashes_on_same_hit():
    r, _ = step(request(), tg.cast('skill'))
    r, miss = step(r, tg.cast('melee_normal_attack_1'), critical=False)
    assert not state(r).riptide and followup_keys(miss) == []
    r, crit = step(r, tg.cast('melee_normal_attack_1'), critical=True)
    ascended = r.party[0].character.ascension >= 4
    assert state(r).riptide == ascended
    assert followup_keys(crit) == (['riptide_slash'] if ascended else [])


def test_bursts_apply_riptide_refund_and_blast():
    r, ranged = step(request(), tg.cast('burst'))
    assert state(r).riptide and ratio(ranged) == pytest.approx(param('combat3', 'param3'))
    assert [(e.kind, e.amount) for e in ranged.energy_events] == [('direct_energy', param('combat3', 'param4'))]
    r, _ = step(r, tg.cast('skill'))
    with pytest.raises(ValueError, match='burst_melee'):
        step(r, tg.cast('burst'))
    # 断流·斩间隔中尽灭水光不引发断流·爆（gcsim 同）。
    state(r).slash_icd = True
    r, blocked = step(r, tg.cast('burst_melee'))
    assert followup_keys(blocked) == [] and state(r).riptide
    state(r).slash_icd = False
    r, melee = step(r, tg.cast('burst_melee'))
    assert ratio(melee) == pytest.approx(param('combat3', 'param1'))
    assert followup_keys(melee) == ['riptide_blast'] and not state(r).riptide
    assert melee.followups[0].skill.multiplier == pytest.approx(param('combat3', 'param2'))
    assert ('riptide', 'clear') in events(melee)


def test_constellation_levels():
    r, skill = step(request(3), tg.cast('skill'))
    assert ratio(skill) == pytest.approx(param('combat2', 'param1', 13)) and state(r).skill_level == 13
    _, burst = step(request(5), tg.cast('burst'))
    assert ratio(burst) == pytest.approx(param('combat3', 'param3', 13))


@pytest.mark.parametrize('elapsed,cons,expected', [
    (60, 0, 420), (119, 0, 420), (120, 0, 480), (240, 0, 540), (300, 0, 600), (479, 0, 779), (480, 0, 840),
    (1799, 0, 2159), (90, 1, 336), (600, 1, 768)])
def test_skill_cooldown_table(elapsed, cons, expected):
    assert mechanics.skill_cooldown_frames(elapsed, cons) == expected


def test_timeout_cooldown():
    assert mechanics.skill_cooldown_frames(1800, 0, timeout=True) == 2700
    assert mechanics.skill_cooldown_frames(1800, 1, timeout=True) == 2160


# ---- 按帧战斗 ---------------------------------------------------------------------------------

def act(action, actor=None):
    return ActionCommand(action=action, actor=actor)


def battle(steps, cons=0, energy=60, team=TEAM):
    party = [PartyMember(character=load_character('tartaglia'), constellation=cons),
             *(PartyMember(character=load_character(k)) for k in team)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full',
                                        damage_mode='expected', equipment_states={'tartaglia': {'energy': energy}}))
    assert out.completed, out.error
    return out


def damages(out, action=None):
    return [(e.frame, e.details['action']) for e in out.logs
            if e.kind == 'damage' and (action is None or e.details['action'] == action)]


def cooldowns(out):
    return [(e.frame, e.details['ready_frame']) for e in out.logs
            if e.kind == 'cooldown' and e.actor == ID and e.details.get('action') == 'skill']


def test_battle_melee_mapping_and_riptide_followups():
    out = battle([act('charged_attack'), act('skill'), act('normal_attack_1'), Wait(frames=90), act('normal_attack_2'),
                  Wait(frames=30)])
    # 满蓄力瞄准射击第 96 帧命中：此时第 94 帧施放的战技已进入近战状态，同一箭施加断流并引发断流·斩（gcsim 同）。
    assert damages(out, 'charged_attack') == [(96, 'charged_attack')]
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'melee_normal_attack_1')
    assert damages(out, 'melee_normal_attack_1') == [(start + 8, 'melee_normal_attack_1')]
    second = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'melee_normal_attack_2')
    # 近战普攻 1 在断流·斩间隔中；间隔结束后普攻 2 命中 1 帧后再次引发。
    assert damages(out, 'riptide_slash') == [(97, 'riptide_slash'), (second + 7, 'riptide_slash')]
    # 断流·斩命中产 1 个水元素微粒，3 秒一次。
    assert [e.details['count'] for e in out.logs if e.kind == 'particles_spawn' and e.actor == ID] == [1]


def test_battle_skill_cooldown_by_melee_duration():
    out = battle([act('skill'), Wait(frames=60), act('skill'), Wait(frames=30)])
    enter, exit_ = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] in ('skill', 'skill_exit')]
    # 进入时 14 帧后进入 60 帧防连按冷却；近战 <2 秒，回到远程状态后 11 帧开始 7 秒冷却。
    assert cooldowns(out)[0] == (enter + 14, enter + 74)
    assert cooldowns(out)[-1] == (exit_, exit_ + 11 + 420)


def test_battle_swap_ends_melee_and_c6_resets_cooldown():
    out = battle([act('skill'), Wait(frames=200), Swap(actor='xiangling'), Wait(frames=10)])
    swap = next(e.frame for e in out.logs if e.kind == 'swap')
    enter = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill')
    elapsed = swap - enter
    assert cooldowns(out)[-1] == (swap, swap + mechanics.skill_cooldown_frames(elapsed, 0))
    c6 = battle([act('skill'), Wait(frames=60), act('burst'), Wait(frames=10), act('skill'), Wait(frames=10)], cons=6)
    exit_ = next(e for e in c6.logs if e.kind == 'action_start' and e.details['action'] == 'skill_exit')
    assert any(e.kind == 'action_start' and e.details['action'] == 'burst_melee' for e in c6.logs)
    reset = [e for e in c6.logs if e.kind == 'cooldown' and e.details.get('reset') and e.frame == exit_.frame]
    assert reset


def test_battle_melee_timeout():
    out = battle([act('skill'), Wait(frames=1900)])
    enter = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill')
    assert cooldowns(out)[-1] == (enter + 1800, enter + 1800 + 2700)
    assert any(e.kind == 'state_expire' and e.details['key'] == 'tartaglia.melee' for e in out.logs)


def test_battle_dash_skill_variant():
    out = battle([act('dash'), act('skill'), Wait(frames=30)])
    dash = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'dash')
    skill = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill')
    # 冲刺 3 帧后可施放战技；冲刺中施放时第 3 帧命中，冷却立即开始。
    assert skill == dash + 3
    assert damages(out, 'skill') == [(skill + 3, 'skill')]
    assert cooldowns(out)[0] == (skill, skill + 60)


def test_battle_ranged_burst_refund_and_c4():
    out = battle([act('burst'), Wait(frames=700)], cons=4)
    burst = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    energy = [(e.frame, e.details['reason']) for e in out.logs if e.kind == 'energy' and e.actor == ID]
    assert energy[:2] == [(burst + 3, 'burst_cost'), (burst + 4, '魔弹一闪')]
    # 魔弹一闪第 70 帧施加断流；四命每 234 帧触发一次断流·闪（远程状态，三段在 1 帧后命中）。
    applied = burst + 70
    assert damages(out, 'c4_flash') == [(applied + 234 * k + 1, 'c4_flash') for k in (1, 2) for _ in range(3)]


def test_battle_coordinated_delay_variant():
    from gi_simulator.skills.tartaglia.battle import coordinated_variant
    from gi_simulator.skills.tartaglia.models import TartagliaState
    from gi_simulator.battle.timing import load_battle_timings
    delays = load_battle_timings().coordinated_delays
    assert delays['tartaglia'] == {'xingqiu': 9} and delays['tartaglia.melee'] == {'xingqiu': 12}
    assert coordinated_variant(TartagliaState(melee=True)) == 'melee'
    assert coordinated_variant(TartagliaState()) is None


def test_battle_deterministic():
    steps = [act('charged_attack'), act('burst'), act('skill'), *[act(f'normal_attack_{i}') for i in range(1, 7)],
             act('charged_attack'), Wait(frames=60)]
    assert battle(steps).total_damage == battle(steps).total_damage
