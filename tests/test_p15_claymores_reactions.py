"""五把四星双手剑（爆发、元素战技与反应类）验收测试。"""
import copy
import json
from pathlib import Path

import pytest

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    Enemy,
    HitContext,
    PartyMember,
    Rotation,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.catalog.characters import (
    BEIDOU,
    BENNETT,
    CHONGYUN,
    DEHYA,
    DILUC,
    EULA,
    FISCHL,
    KAEDEHARAKAZUHA,
    KAVEH,
    MAVUIKA,
    NAHIDA,
    RAZOR,
    XIANGLING,
    XINGQIU,
)
from gi_simulator.catalog.mechanisms import live_mechanism_ids
from gi_simulator.data.weapons import read_weapon_data
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.engine.snapshots import capture_stat_snapshot, member_inputs
from gi_simulator.equipment.weapons.earthshaker.mechanics import (
    SOURCE as EARTHSHAKER_SOURCE,
    expire_earthshaker,
)
from gi_simulator.equipment.weapons.leaf_of_consciousness.definition import (
    FOREST_REGALIA_MECHANISMS,
    LEAF_PICKUP_FRAMES,
    MECHANISMS as SAPWOOD_MECHANISMS,
)
from gi_simulator.equipment.weapons.luxurious_sea_lord.mechanics import (
    SOURCE as SEALORD_SOURCE,
    expire_luxurious_sea_lord,
)
from gi_simulator.equipment.weapons.mailed_flower.mechanics import (
    SOURCE as MAILED_FLOWER_SOURCE,
    expire_mailed_flower,
)
from gi_simulator.equipment.weapons.wavebreaker.definition import (
    mechanisms_for as wavebreaker_mechanisms_for,
)
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.weapons import WeaponBuild

_REACTION_ELEMENTS = {
    Reaction.VAPORIZE: ['pyro', 'hydro'],
    Reaction.MELT: ['pyro', 'cryo'],
    Reaction.OVERLOADED: ['pyro', 'electro'],
    Reaction.BURNING: ['pyro', 'dendro'],
    Reaction.BLOOM: ['hydro', 'dendro'],
    Reaction.HYPERBLOOM: ['electro', 'hydro', 'dendro'],
    Reaction.BURGEON: ['pyro', 'hydro', 'dendro'],
    Reaction.QUICKEN: ['electro', 'dendro'],
    Reaction.AGGRAVATE: ['electro', 'dendro'],
    Reaction.SPREAD: ['electro', 'dendro'],
    Reaction.LUNAR_BLOOM: ['hydro', 'dendro'],
    Reaction.SHATTER: ['cryo', 'hydro'],
}


def _member(character, weapon_key=None, refinement=1):
    char_key = character.key if hasattr(character, 'key') else character
    weapon = WeaponBuild(key=weapon_key, refinement=refinement) if weapon_key else None
    return PartyMember(character=load_character(char_key), weapon=weapon)


def _enemy():
    return Enemy(level=90)


# ---------------------------------------------------------------------------
# 1. R1～R5 参数与描述模板校验
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('key,expected_r1,expected_r5', [
    ('luxurioussealord', [12.0, 100.0], [24.0, 200.0]),
    ('akuoumaru', [0.12, 40.0], [0.24, 80.0]),
    ('forestregalia', [60.0], [120.0]),
    ('mailedflower', [12.0, 48.0], [24.0, 96.0]),
    ('earthshaker', [16.0], [32.0]),
])
def test_refinement_parameters_and_description_validation(tmp_path, key, expected_r1, expected_r5):
    _, _, _, ranks = read_weapon_data(key)
    assert ranks[0] == expected_r1
    assert ranks[4] == expected_r5

    fixture_root = Path(__file__).parent / 'fixtures' / 'weapons'
    bad_dir = tmp_path / 'genshindb'
    (bad_dir / 'ChineseSimplified' / 'weapons').mkdir(parents=True)
    (bad_dir / 'stats').mkdir(parents=True)
    (bad_dir / 'curve').mkdir(parents=True)
    for sub in ('stats/weapons.json', 'curve/weapons.json'):
        (bad_dir / sub).write_text((fixture_root / sub).read_text(encoding='utf-8'), encoding='utf-8')
    record = json.loads((fixture_root / 'ChineseSimplified' / 'weapons' / f'{key}.json').read_text(encoding='utf-8'))
    record['r1']['description'] += '（被篡改）'
    (bad_dir / 'ChineseSimplified' / 'weapons' / f'{key}.json').write_text(
        json.dumps(record, ensure_ascii=False), encoding='utf-8'
    )
    with pytest.raises(ValueError):
        read_weapon_data(key, directory=bad_dir)


# ---------------------------------------------------------------------------
# 2. 衔珠海皇 luxurioussealord
# ---------------------------------------------------------------------------


def test_luxurioussealord_burst_bonus_is_live_and_burst_only():
    assert 'weapon:luxurioussealord.burst_damage' in live_mechanism_ids()
    party = [_member(BEIDOU, 'luxurioussealord', refinement=5)]

    req = ActionRequest(party=party, action=Skill(name='burst_hit', multiplier=100, element='electro', damage_type='burst'), enemy=_enemy())
    assert resolve_member_snapshot(req, 0, damage_type='burst').totals.get('damage_bonus', 0.0) == pytest.approx(0.24)
    assert resolve_member_snapshot(req, 0, damage_type='skill').totals.get('damage_bonus', 0.0) == pytest.approx(0.0)

    # 锁面板不冻结 live 爆发增伤：即使传入快照，仍按实时武器精炼读取爆发增伤
    snap = capture_stat_snapshot(req, 0)
    assert not any(b.origin.mechanism_id == 'weapon:luxurioussealord.burst_damage' for b in snap.buffs)
    snap_req = req.model_copy(update={'stat_snapshot': snap})
    assert resolve_member_snapshot(snap_req, 0, damage_type='burst').totals.get('damage_bonus', 0.0) == pytest.approx(0.24)


def test_luxurioussealord_proc_triggers_and_cooldown_and_isolation():
    party = [
        _member(BEIDOU, 'luxurioussealord', refinement=5),
        _member(RAZOR, 'luxurioussealord', refinement=1),
    ]
    # 元素战技不触发
    skill_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=Skill(name='e', multiplier=100, element='electro', damage_type='skill'),
        enemy=_enemy(), hit_contexts=[HitContext(hit=True)],
    )
    skill_res = calculate_action(skill_req)
    assert skill_res.state_events == []

    # 未命中不触发
    miss_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=Skill(name='q', multiplier=100, element='electro', damage_type='burst'),
        enemy=_enemy(), hit_contexts=[HitContext(hit=False)],
    )
    assert calculate_action(miss_req).state_events == []

    # 后台不触发
    off_req = ActionRequest(
        party=party, active_index=1, caster_index=0,
        action=Skill(name='q', multiplier=100, element='electro', damage_type='burst'),
        enemy=_enemy(), hit_contexts=[HitContext(hit=True)],
    )
    assert calculate_action(off_req).state_events == []

    # 前台爆发命中触发，且不修改输入请求
    burst_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=Skill(name='q', multiplier=100, element='electro', damage_type='burst'),
        enemy=_enemy(), hit_contexts=[HitContext(hit=True)],
    )
    snapshot = copy.deepcopy(burst_req)
    res = calculate_action(burst_req)
    assert burst_req == snapshot
    assert len(res.state_events) == 1
    assert res.state_events[0].key == 'luxurioussealord.cooldown'
    assert res.state_events[0].duration == 15

    # 冷却中不触发，但 1 号位雷泽独立可触发
    next_req = apply_action_result(burst_req, res)
    assert not next_req.equipment_states[BEIDOU.character_id].effect(SEALORD_SOURCE).ready
    assert RAZOR.character_id not in next_req.equipment_states
    res_cd = calculate_action(next_req)
    assert res_cd.state_events == []

    razor_req = next_req.model_copy(update={'active_index': 1, 'caster_index': 1})
    res_razor = calculate_action(razor_req)
    assert len(res_razor.state_events) == 1
    assert res_razor.state_events[0].source_id == RAZOR.character_id

    # 显式到期恢复 ready
    expired = expire_luxurious_sea_lord(next_req, BEIDOU.character_id)
    assert expired.equipment_states[BEIDOU.character_id].effect(SEALORD_SOURCE).ready


def test_luxurioussealord_battle_delay_and_15s_cooldown_boundary():
    party = [_member(DILUC, 'luxurioussealord', refinement=5)]
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        ignore_burst_energy=True,
        rotations=[Rotation(steps=[
            ActionCommand(actor='diluc', action='burst'),
            Wait(frames=600),
            ActionCommand(actor='diluc', action='burst'),
            Wait(frames=650),
            ActionCommand(actor='diluc', action='burst'),
            Wait(frames=30),
        ])],
    ))
    assert out.completed, out.error
    procs = [e for e in out.logs if e.kind == 'damage' and e.details.get('skill') == '衔珠海皇·海洋的胜利']
    bursts = [e for e in out.logs if e.kind == 'damage' and e.details.get('action') == 'burst']
    # 第 1 次爆发触发大鲔；第 2 次在 15s (900帧) 内不触发；第 3 次在 900 帧后触发
    cast_frames = sorted({e.details['cast_frame'] for e in bursts})
    assert len(cast_frames) == 3
    first_hits = [next(e for e in bursts if e.details['cast_frame'] == cf) for cf in cast_frames]
    assert len(procs) == 2
    assert procs[0].frame == first_hits[0].frame + 1
    assert procs[1].frame == first_hits[2].frame + 1
    # 大鲔是物理武器技，不吃 24% 爆发增伤
    assert procs[0].details['breakdown']['damage_bonus_multiplier'] == pytest.approx(1.0)


# ---------------------------------------------------------------------------
# 3. 恶王丸 akuoumaru
# ---------------------------------------------------------------------------


def test_akuoumaru_shared_mechanisms_and_energy_sum():
    assert 'weapon:akuoumaru.burst_damage' in live_mechanism_ids()
    mouun = wavebreaker_mechanisms_for('mouunsmoon', '曚云之月')
    assert mouun[0]['id'] == 'weapon:mouunsmoon.burst_damage'
    assert mouun[0]['name'] == '曚云之月'
    assert mouun[0]['snapshot'] == 'live'

    # 北斗(80) + 菲谢尔(60) + 行秋(80) + 玛薇卡(0, energy_resource='none') = 220
    party = [
        _member(BEIDOU, 'akuoumaru', refinement=5),
        _member(FISCHL, 'thestringless'),
        _member(XINGQIU, 'sacrificialsword'),
        _member(MAVUIKA, 'wolfsgravestone'),
    ]
    req = ActionRequest(party=party, action=Skill(name='q', multiplier=100, element='electro', damage_type='burst'), enemy=_enemy())
    snapshot = copy.deepcopy(req)
    expected_bonus = min(0.80, 220 * 0.0024)  # 0.528
    assert resolve_member_snapshot(req, 0, damage_type='burst').totals.get('damage_bonus', 0.0) == pytest.approx(expected_bonus)
    assert resolve_member_snapshot(req, 0, damage_type='skill').totals.get('damage_bonus', 0.0) == pytest.approx(0.0)
    assert req == snapshot

    # 80 + 80 + 80 + 80 = 320 -> R1 = 0.384
    high_party_r1 = [
        _member(BEIDOU, 'akuoumaru', refinement=1),
        _member(EULA, 'wolfsgravestone'),   # 80
        _member(XIANGLING),                 # 80
        _member(XINGQIU),                   # 80
    ]
    assert resolve_member_snapshot(
        ActionRequest(party=high_party_r1, action=Skill(name='p', multiplier=0, element='none')), 0, damage_type='burst'
    ).totals['damage_bonus'] == pytest.approx(320 * 0.0012)

    # 验证上限封顶：80 + 90 + 90 + 80 = 340 -> 340 * 0.0012 = 0.408 -> capped at 0.40
    from gi_simulator.catalog.characters import RAIDENSHOGUN, YAEMIKO
    cap_party = [
        _member(BEIDOU, 'akuoumaru', refinement=1),
        _member(RAIDENSHOGUN),  # 90
        _member(YAEMIKO),       # 90
        _member(EULA),           # 80
    ]
    assert resolve_member_snapshot(
        ActionRequest(party=cap_party, action=Skill(name='p', multiplier=0, element='none')), 0, damage_type='burst'
    ).totals['damage_bonus'] == pytest.approx(0.40)


# ---------------------------------------------------------------------------
# 4. 森林王器 forestregalia
# ---------------------------------------------------------------------------


def test_forestregalia_shared_mechanisms_and_sapwood_unchanged():
    assert SAPWOOD_MECHANISMS[0]['id'] == 'weapon:sapwoodblade.leaf'
    assert SAPWOOD_MECHANISMS[0]['name'] == '原木刀·种识之叶'
    assert FOREST_REGALIA_MECHANISMS[0]['id'] == 'weapon:forestregalia.leaf'
    assert FOREST_REGALIA_MECHANISMS[0]['name'] == '森林王器·种识之叶'
    assert FOREST_REGALIA_MECHANISMS[1]['id'] == 'weapon:forestregalia.icd'


@pytest.mark.parametrize('reaction,ongoing,expected_em', [
    (Reaction.BLOOM, False, 120.0),
    (Reaction.BURNING, False, 120.0),
    (Reaction.BURNING, True, 0.0),
    (Reaction.VAPORIZE, False, 0.0),
])
def test_forestregalia_explicit_reactions_and_icd(reaction, ongoing, expected_em):
    # 后台卡维持森林王器触发反应，前台纳西妲拾取
    party = [_member(NAHIDA, 'athousandfloatingdreams'), _member(KAVEH, 'forestregalia', refinement=5)]
    base_em = resolve_member_stats(ActionRequest(party=party, action=Skill(name='p', multiplier=0, element='none')), 0)[
        'elemental_mastery'
    ]
    req = ActionRequest(
        party=party, active_index=0, caster_index=1,
        action=Skill(name='bloom', multiplier=100, element='dendro'),
        enemy=_enemy(),
    )
    event = ReactionEvent(
        source_id=KAVEH.character_id,
        reaction=reaction,
        elements=_REACTION_ELEMENTS[reaction],
        ongoing=ongoing,
    )
    snapshot = copy.deepcopy(req)
    res = record_combat_events(req, [event])
    assert req == snapshot
    next_req = apply_action_result(req, res)
    assert resolve_member_stats(next_req, 0)['elemental_mastery'] == pytest.approx(base_em + expected_em)
    triggered = next_req.equipment_states.get(KAVEH.character_id)
    ready = triggered.effect('weapon:forestregalia').ready if triggered else True
    assert ready is (expected_em == 0)


def test_forestregalia_battle_pickup_delay_and_expiry():
    party = [
        _member(KAVEH, 'forestregalia', refinement=5),
        _member(NAHIDA, 'athousandfloatingdreams'),
        _member(XINGQIU, 'sacrificialsword'),
    ]
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        ignore_burst_energy=True,
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(actor='xingqiu', action='skill'),
            Swap(actor='kaveh'),
            ActionCommand(actor='kaveh', action='skill'),
            Swap(actor='nahida'),
            Wait(frames=800),
        ])],
    ))
    assert out.completed, out.error
    reaction_frame = next(
        e.frame for e in out.logs
        if e.kind == 'reaction' and e.actor == KAVEH.character_id and e.details['reaction'] == 'bloom'
    )
    buff_events = [e for e in out.logs if e.kind == 'buff' and e.details.get('effect') == 'leafofconsciousness.leaf']
    assert len(buff_events) == 2
    assert buff_events[0].frame == reaction_frame + LEAF_PICKUP_FRAMES
    assert buff_events[0].details['operation'] == 'refresh'
    assert buff_events[1].frame == reaction_frame + LEAF_PICKUP_FRAMES + 12 * 60
    assert buff_events[1].details['operation'] == 'expire'


# ---------------------------------------------------------------------------
# 5. 饰铁之花 mailedflower
# ---------------------------------------------------------------------------


def test_mailedflower_skill_hit_and_reaction_and_off_field_and_snapshot():
    assert 'weapon:mailedflower.buff' not in live_mechanism_ids()
    party = [
        _member(DILUC, 'mailedflower', refinement=5),
        _member(KAVEH, 'mailedflower', refinement=1),
    ]
    base_stats = resolve_member_stats(ActionRequest(party=party, action=Skill(name='p', multiplier=0, element='none')), 0)
    base_em = base_stats['elemental_mastery']

    # 普攻命中不触发
    na_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=Skill(name='na', multiplier=100, element='none', damage_type='normal'),
        enemy=_enemy(), hit_contexts=[HitContext(hit=True)],
    )
    assert calculate_action(na_req).state_events == []

    # 战技未命中不触发
    miss_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=Skill(name='e', multiplier=100, element='pyro', damage_type='skill'),
        enemy=_enemy(), hit_contexts=[HitContext(hit=False)],
    )
    assert calculate_action(miss_req).state_events == []

    # 战技在后台不触发
    off_req = ActionRequest(
        party=party, active_index=1, caster_index=0,
        action=Skill(name='e', multiplier=100, element='pyro', damage_type='skill'),
        enemy=_enemy(), hit_contexts=[HitContext(hit=True)],
    )
    assert calculate_action(off_req).state_events == []

    # 战技在前台命中触发 R5 (+24% ATK, +96 EM)
    skill_req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=Skill(name='e', multiplier=100, element='pyro', damage_type='skill'),
        enemy=_enemy(), hit_contexts=[HitContext(hit=True)],
    )
    snapshot = copy.deepcopy(skill_req)
    res = calculate_action(skill_req)
    assert skill_req == snapshot
    assert len(res.state_events) == 1
    assert res.state_events[0].duration == 8
    next_req = apply_action_result(skill_req, res)
    assert next_req.equipment_states[DILUC.character_id].effect(MAILED_FLOWER_SOURCE).active
    assert KAVEH.character_id not in next_req.equipment_states

    buffed_stats = resolve_member_stats(next_req, 0)
    assert buffed_stats['elemental_mastery'] == pytest.approx(base_em + 96.0)
    base_snap = resolve_member_snapshot(skill_req, 0)
    buffed_snap = resolve_member_snapshot(next_req, 0)
    assert buffed_snap.totals.get('attack_percent', 0.0) == pytest.approx(base_snap.totals.get('attack_percent', 0.0) + 0.24)

    # StatMod 随快照冻结：到期后使用冻结快照仍保留攻击力与元素精通加成
    snap = capture_stat_snapshot(next_req, 0)
    expired = expire_mailed_flower(next_req, DILUC.character_id)
    assert not expired.equipment_states[DILUC.character_id].effect(MAILED_FLOWER_SOURCE).active
    assert resolve_member_stats(expired, 0)['elemental_mastery'] == pytest.approx(base_em)
    assert resolve_member_stats(expired.model_copy(update={'stat_snapshot': snap}), 0)['elemental_mastery'] == pytest.approx(
        base_em + 96.0
    )

    # 反应触发：碎冰可触发，后台反应与 ongoing 燃烧不触发
    shatter_res = record_combat_events(
        expired,
        [ReactionEvent(source_id=DILUC.character_id, reaction=Reaction.SHATTER, elements=['cryo'])],
    )
    assert len(shatter_res.state_events) == 1

    ongoing_res = record_combat_events(
        expired,
        [ReactionEvent(source_id=DILUC.character_id, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=True)],
    )
    assert ongoing_res.state_events == []

    off_react_req = expired.model_copy(update={'active_index': 1})
    off_react_res = record_combat_events(
        off_react_req,
        [ReactionEvent(source_id=DILUC.character_id, reaction=Reaction.VAPORIZE, elements=['pyro', 'hydro'])],
    )
    assert off_react_res.state_events == []


def test_mailedflower_battle_refresh_and_expiry():
    party = [_member(DILUC, 'mailedflower', refinement=5)]
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        ignore_burst_energy=True,
        rotations=[Rotation(steps=[
            ActionCommand(actor='diluc', action='skill'),
            Wait(frames=200),
            ActionCommand(actor='diluc', action='skill'),
            Wait(frames=500),
        ])],
    ))
    assert out.completed, out.error
    state_logs = [e for e in out.logs if e.kind == 'state' and e.details.get('key') == 'mailedflower.buff']
    expire_logs = [e for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'mailedflower.buff']
    assert len(state_logs) == 2
    assert len(expire_logs) == 1
    assert expire_logs[0].frame == state_logs[1].frame + 8 * 60


# ---------------------------------------------------------------------------
# 6. 撼地者 earthshaker
# ---------------------------------------------------------------------------


@pytest.mark.parametrize('reaction,elements,ongoing,should_trigger', [
    (Reaction.OVERLOADED, ['pyro', 'electro'], False, True),
    (Reaction.VAPORIZE, ['pyro', 'hydro'], False, True),
    (Reaction.MELT, ['pyro', 'cryo'], False, True),
    (Reaction.SWIRL, ['anemo', 'pyro'], False, True),
    (Reaction.CRYSTALLIZE, ['geo', 'pyro'], False, True),
    (Reaction.BURNING, ['pyro', 'dendro'], False, True),
    (Reaction.BURGEON, ['pyro', 'hydro', 'dendro'], False, True),
    (Reaction.BURNING, ['pyro', 'dendro'], True, False),
    (Reaction.SWIRL, ['anemo', 'hydro'], False, False),
    (Reaction.CRYSTALLIZE, ['geo', 'cryo'], False, False),
    (Reaction.BLOOM, ['hydro', 'dendro'], False, False),
    (Reaction.HYPERBLOOM, ['electro', 'hydro', 'dendro'], False, False),
])
def test_earthshaker_pyro_reactions_and_teammate_trigger(reaction, elements, ongoing, should_trigger):
    assert 'weapon:earthshaker.skill_damage' in live_mechanism_ids()
    # 迪希雅在后台持撼地者，队友万叶/香菱在前台或后台触发反应
    party = [
        _member(KAEDEHARAKAZUHA, 'ironsting'),
        _member(DEHYA, 'earthshaker', refinement=5),
        _member(CHONGYUN, 'earthshaker', refinement=1),
    ]
    req = ActionRequest(
        party=party, active_index=0, caster_index=0,
        action=Skill(name='e', multiplier=100, element='pyro', damage_type='skill'),
        enemy=_enemy(),
    )
    event = ReactionEvent(
        source_id=KAEDEHARAKAZUHA.character_id,
        reaction=reaction,
        elements=elements,
        ongoing=ongoing,
    )
    snapshot = copy.deepcopy(req)
    res = record_combat_events(req, [event])
    assert req == snapshot
    next_req = apply_action_result(req, res)
    if should_trigger:
        assert next_req.equipment_states[DEHYA.character_id].effect(EARTHSHAKER_SOURCE).active
        assert next_req.equipment_states[CHONGYUN.character_id].effect(EARTHSHAKER_SOURCE).active
        assert resolve_member_snapshot(next_req, 1, damage_type='skill').totals.get('damage_bonus', 0.0) == pytest.approx(0.32)
        assert resolve_member_snapshot(next_req, 1, damage_type='burst').totals.get('damage_bonus', 0.0) == pytest.approx(0.0)
        assert resolve_member_snapshot(next_req, 2, damage_type='skill').totals.get('damage_bonus', 0.0) == pytest.approx(0.16)
        expired = expire_earthshaker(next_req, DEHYA.character_id)
        assert not expired.equipment_states[DEHYA.character_id].effect(EARTHSHAKER_SOURCE).active
        assert expired.equipment_states[CHONGYUN.character_id].effect(EARTHSHAKER_SOURCE).active
    else:
        assert res.state_events == []
        assert DEHYA.character_id not in next_req.equipment_states


def test_earthshaker_battle_refresh_and_expiry():
    party = [
        _member(BENNETT, 'sapwoodblade'),
        _member(XINGQIU, 'sacrificialsword'),
        _member(CHONGYUN, 'earthshaker', refinement=5),
    ]
    out = simulate_battle(BattleRequest(
        party=party,
        enemy=_enemy(),
        log_mode='full',
        ignore_burst_energy=True,
        rotations=[Rotation(steps=[
            Swap(actor='xingqiu'),
            ActionCommand(actor='xingqiu', action='skill'),
            Swap(actor='bennett'),
            ActionCommand(actor='bennett', action='skill'),
            Wait(frames=500),
        ])],
    ))
    assert out.completed, out.error
    state_logs = [e for e in out.logs if e.kind == 'state' and e.details.get('key') == 'earthshaker.buff']
    expire_logs = [e for e in out.logs if e.kind == 'state_expire' and e.details.get('key') == 'earthshaker.buff']
    # 第 107 帧班尼特的战技在行秋的水附着上触发蒸发，8 秒后到期
    assert [e.frame for e in state_logs] == [107]
    assert [e.frame for e in expire_logs] == [107 + 8 * 60]
