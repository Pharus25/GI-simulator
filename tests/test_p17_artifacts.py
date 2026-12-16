"""P17 三、四星圣遗物：常驻属性、条件效果与按帧战斗的触发。"""
import importlib

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Skill, Swap, Wait,
    artifacts_from_stats, load_character, simulate_battle,
)
from gi_simulator.data.artifacts import normalize_sets, read_artifact_set
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.equipment.artifacts.stats import artifact_buffs
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.health import HealthState

SETS = {
    'resolutionofsojourner': (10001, '行者之心'), 'braveheart': (10002, '勇士之心'),
    'berserker': (10005, '战狂'), 'martialartist': (10006, '武人'), 'gambler': (10008, '赌徒'),
    'theexile': (10009, '流放者'), 'adventurer': (10010, '冒险家'), 'luckydog': (10011, '幸运儿'),
    'scholar': (10012, '学士'), 'travelingdoctor': (10013, '游医'),
    'defenderswill': (10003, '守护之心'), 'tinymiracle': (10004, '奇迹'),
}


def _artifacts(key=None, count=4):
    return artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'attack_percent', 'circlet': 'crit_rate'},
        substats={}, sets={key: count} if key else {})


def _member(name, key=None, count=4):
    return PartyMember(character=load_character(name), artifacts=_artifacts(key, count))


def _request(party, **kwargs):
    return ActionRequest(action=Skill(name='hit', element=Element.NONE, multiplier=100, damage_type='normal'),
                         party=party, **kwargs)


def _static(key, count, name='xingqiu'):
    """该套装在 ``count`` 件时自动收集的属性（不含主副词条）。"""
    buffs = artifact_buffs(_artifacts(key, count), load_character(name))[1:]
    return [(b.damage_types, {k: v for k, v in b.model_dump().items()
                              if isinstance(v, (int, float)) and not isinstance(v, bool) and v}) for b in buffs]


@pytest.mark.parametrize('key', SETS)
def test_registration_and_record(key):
    identity, name = SETS[key]
    registration = equipment_registration(f'artifact:{key}')
    assert registration.identity == identity
    assert normalize_sets({name: 4}) == {key: 4} and normalize_sets({identity: 2}) == {key: 2}
    record = read_artifact_set(key)
    validator = resolve(registration.passive_validator)
    validator(record)
    with pytest.raises(ValueError, match='Artifact description changed'):
        validator({**record, 'effect4Pc': '描述已修改'})
    for item in resolve(registration.mechanisms_loader):
        module, attr = item['implementation'].split(':')
        assert callable(getattr(importlib.import_module(module), attr))


def test_static_bonuses():
    assert _static('resolutionofsojourner', 1) == []
    # Buff 内部把百分数存为小数比例。
    assert _static('resolutionofsojourner', 2) == [([], {'attack_percent': 0.18})]
    assert _static('resolutionofsojourner', 4) == [([], {'attack_percent': 0.18}), (['charged'], {'crit_rate': 0.30})]
    assert _static('gambler', 4) == [(['skill'], {'damage_bonus': 0.20})]
    assert _static('adventurer', 4) == [([], {'flat_hp': 1000})]
    assert _static('luckydog', 2) == [([], {'flat_defense': 100})]
    assert _static('travelingdoctor', 4) == [([], {'incoming_healing_bonus': 0.20})]
    assert _static('scholar', 2) == _static('theexile', 2) == [([], {'energy_recharge': 0.20})]
    assert _static('berserker', 4) == [([], {'crit_rate': 0.12})]
    assert _static('braveheart', 4) == [([], {'attack_percent': 0.18})]
    assert _static('martialartist', 4) == [(['normal', 'charged'], {'damage_bonus': 0.15})]


def test_berserker_low_hp_crit_rate():
    party = [_member('xingqiu', 'berserker', 4), _member('bennett', 'berserker', 2)]
    ids = [m.character.id for m in party]

    def crit(index, ratio):
        health = {ids[index]: HealthState(current=10000 * ratio, maximum=10000)}
        return resolve_member_stats(_request(party, health_states=health), index)['crit_rate']

    full = crit(0, 1.0)
    assert crit(0, 0.7) == pytest.approx(full)        # 恰好 70% 不算「低于」
    assert crit(0, 0.69) == pytest.approx(full + 0.24)
    assert crit(1, 0.5) == pytest.approx(crit(1, 1.0))  # 2 件没有四件套效果
    # 只看装备者自己的生命值
    low_other = {ids[1]: HealthState(current=1000, maximum=10000)}
    assert resolve_member_stats(_request(party, health_states=low_other), 0)['crit_rate'] == pytest.approx(full)


def _usages(out, mechanism):
    return [any(u['origin']['mechanism_id'] == mechanism for u in e.details.get('buff_usages', ()))
            for e in out.logs if e.kind == 'damage']


def test_braveheart_declared_enemy_hp():
    steps = [ActionCommand(action='normal_attack_1')]
    default = _battle([_member('xingqiu', 'braveheart', 4)], steps)
    assert not any(_usages(default, 'artifact:braveheart.enemy_above_half'))
    party = [_member('xingqiu', 'braveheart', 4)]
    state = EquipmentState(effects={'artifact:braveheart': {'enemy_above_half_hp': True}})
    declared = _battle(party, steps, equipment_states={party[0].character.id: state})
    assert all(_usages(declared, 'artifact:braveheart.enemy_above_half'))
    ratio = declared.total_damage / default.total_damage
    usage = next(u for e in declared.logs if e.kind == 'damage' for u in e.details['buff_usages']
                 if u['origin']['mechanism_id'] == 'artifact:braveheart.enemy_above_half')
    assert usage['values'] == {'damage_bonus': pytest.approx(0.30)} and ratio > 1.1


def _battle(party, steps, **kwargs):
    out = simulate_battle(BattleRequest(party=party, log_mode='full', rotations=[Rotation(steps=steps)], **kwargs))
    assert out.completed, out.error
    return out


def _bonus_on(out, actor, action):
    """该角色每次 ``action`` 命中是否带有武人四件套增伤。"""
    return [(e.frame, any(u['origin']['mechanism_id'] == 'artifact:martialartist.skill_window'
                          for u in e.details.get('buff_usages', ())))
            for e in out.logs if e.kind == 'damage' and e.actor == actor and e.details.get('action') == action]


def test_martial_artist_skill_window():
    party = [_member('keqing', 'martialartist', 4)]
    keqing = party[0].character.id
    out = _battle(party, [
        ActionCommand(action='normal_attack_1'), Wait(frames=60),
        ActionCommand(action='skill'), Wait(frames=60),
        ActionCommand(action='normal_attack_1'), Wait(frames=500),
        ActionCommand(action='normal_attack_1'),
    ])
    flags = [flag for _, flag in _bonus_on(out, keqing, 'normal_attack_1')]
    assert flags[0] is False and flags[-1] is False
    assert any(flags)
    two = _battle([_member('keqing', 'martialartist', 2)], [
        ActionCommand(action='skill'), Wait(frames=60), ActionCommand(action='normal_attack_1')])
    assert not any(flag for _, flag in _bonus_on(two, keqing, 'normal_attack_1'))


def test_traveling_doctor_burst_heal():
    party = [_member('bennett', 'travelingdoctor', 4)]
    bennett = party[0].character.id
    out = _battle(party, [ActionCommand(action='burst')],
                  health_states={bennett: HealthState(current=1000, maximum=load_max_hp(party))})
    heals = [e for e in out.logs if e.kind == 'healing' and e.details.get('target') == bennett]
    assert heals, 'burst should heal the holder'
    first = heals[0]
    assert first.frame == min(e.frame for e in out.logs if e.kind == 'action_start' and e.actor == bennett)


def load_max_hp(party):
    return resolve_member_stats(_request(party), 0)['hp']


def _energy(out, reason):
    return [(e.frame, e.actor, round(e.details['after'] - e.details.get('before', e.details['after']), 3))
            for e in out.logs if e.kind == 'energy' and e.details.get('reason') == reason]


def test_scholar_party_energy_for_bows_and_catalysts():
    party = [_member('bennett', 'scholar', 4), _member('fischl'), _member('mona'), _member('xingqiu')]
    ids = [m.character.id for m in party]
    empty = {identity: EquipmentState(energy=0) for identity in ids}
    out = _battle(party, [ActionCommand(action='skill'), Wait(frames=400)], equipment_states=empty)
    gains = _energy(out, '学士·回能')
    assert gains, 'particle pickup should trigger Scholar'
    first = gains[0][0]
    assert sorted(actor for frame, actor, _ in gains if frame == first) == sorted(ids[1:3])
    assert all(amount == 3 for _, _, amount in gains)
    assert all(frame - first >= 180 or frame == first for frame, _, _ in gains)


def test_exile_party_energy_and_no_stacking():
    party = [_member('bennett', 'theexile', 4), _member('fischl'), _member('xingqiu')]
    ids = [m.character.id for m in party]
    empty = {identity: EquipmentState(energy=0 if identity != ids[0] else 60) for identity in ids}
    out = _battle(party, [ActionCommand(action='burst'), Wait(frames=500)], equipment_states=empty)
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.actor == ids[0])
    gains = _energy(out, '流放者·回能')
    assert sorted(gains) == sorted((start + n * 120, actor, 2) for n in (1, 2, 3) for actor in ids[1:])


# --- 角色元素抗性：守护之心、奇迹、渡过烈火的贤人二件套 ---

def _taken(party, element, damage=1000.0, **kwargs):
    from gi_simulator import calculate_action
    result = calculate_action(_request(party, incoming_damage=damage, incoming_element=element, **kwargs))
    return result.incoming_damage_after_reduction


def test_defenders_will_party_elements():
    party = [_member('xingqiu', 'defenderswill', 4), _member('xiangling'), _member('bennett')]
    assert _taken(party, 'pyro') == pytest.approx(700)
    assert _taken(party, 'hydro') == pytest.approx(700)
    assert _taken(party, 'electro') == pytest.approx(1000)
    assert _taken(party, None) == pytest.approx(1000)
    assert _taken([_member('xingqiu', 'defenderswill', 2), _member('xiangling')], 'pyro') == pytest.approx(1000)


def test_resistances_add_up_before_the_curve():
    tiny = [_member('xingqiu', 'tinymiracle', 2)]
    assert _taken(tiny, 'cryo') == pytest.approx(800)
    assert _taken(tiny, 'physical') == pytest.approx(1000)
    lava = [_member('xingqiu', 'lavawalker', 2)]
    assert _taken(lava, 'pyro') == pytest.approx(600)
    assert _taken(lava, 'hydro') == pytest.approx(1000)
    both = PartyMember(character=load_character('xingqiu'), artifacts=artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'attack_percent', 'circlet': 'crit_rate'},
        substats={}, sets={'lavawalker': 2, 'tinymiracle': 2}))
    assert _taken([both], 'pyro') == pytest.approx(400)   # 40% + 20% 相加
    # 达到 75% 后按 1 / (4 × 抗性 + 1) 换算
    state = EquipmentState(effects={'artifact:tinymiracle': {'element': 'pyro'}})
    four = PartyMember(character=load_character('xingqiu'), artifacts=artifacts_from_stats(
        main_stats={'sands': 'attack_percent', 'goblet': 'attack_percent', 'circlet': 'crit_rate'},
        substats={}, sets={'tinymiracle': 4}))
    assert _taken([four], 'pyro', equipment_states={four.character.id: state}) == pytest.approx(500)


def test_tiny_miracle_hit_window_in_battle():
    party = [_member('xingqiu', 'tinymiracle', 4)]
    identity = party[0].character.id
    hit = lambda element, wait=60: [ActionCommand(action='normal_attack_1', incoming_damage=1000.0,
                                                  incoming_element=element), Wait(frames=wait)]
    out = _battle(party, [*hit('pyro'), *hit('pyro'), *hit('electro', 600), *hit('electro'), *hit('electro')])
    taken = [round(e.details['before'] - e.details['after']) for e in out.logs
             if e.kind == 'health' and e.details.get('target_id') == identity and e.details.get('reason') == 'damage']
    # 第一下 20% 后才触发；第二下火 50%；窗口内的雷不触发；10 秒后雷触发，之后雷 50%
    assert taken == [800, 500, 800, 800, 500]


PRAYERS = {
    'prayersforillumination': (15009, '祭火之人', 'pyro'), 'prayersfordestiny': (15010, '祭水之人', 'hydro'),
    'prayersforwisdom': (15011, '祭雷之人', 'electro'), 'prayerstospringtime': (15013, '祭冰之人', 'cryo'),
}


@pytest.mark.parametrize('key', PRAYERS)
def test_prayers_one_piece_sets(key):
    identity, name, element = PRAYERS[key]
    registration = equipment_registration(f'artifact:{key}')
    assert registration.identity == identity and registration.min_pieces == 1
    assert normalize_sets({name: 1}) == {key: 1} and normalize_sets({identity: 1, 'gladiatorsfinale': 4})[key] == 1
    with pytest.raises(ValueError, match='only 1 piece'):
        normalize_sets({key: 2})
    record = read_artifact_set(key)
    assert set(record) & {'flower', 'plume', 'sands', 'goblet'} == set() and 'effect2Pc' not in record
    validator = resolve(registration.passive_validator)
    validator(record)
    with pytest.raises(ValueError, match='Artifact description changed'):
        validator({**record, 'effect1Pc': '描述已修改'})
    adapter = resolve(registration.battle_adapter_loader)()
    assert adapter.self_aura_duration(None, element) == pytest.approx(0.6)
    assert adapter.self_aura_duration(None, 'dendro') == 1.0
    assert _static(key, 1) == []


def _first_aura_frames(party):
    out = _battle(party, [ActionCommand(actor='bennett', action='burst'), Wait(frames=120)])
    first = next(e for e in out.logs if e.kind == 'self_aura')
    return first.details['end_frame'] - first.frame


def test_prayers_shorten_fresh_self_aura_of_the_active_holder():
    # 鼓舞领域每次给在场角色附着 126 帧的火元素（班尼特在场）
    assert _first_aura_frames([_member('bennett'), _member('diluc')]) == pytest.approx(126)
    assert _first_aura_frames([_member('bennett', 'prayersforillumination', 1), _member('diluc')]) == pytest.approx(75.6)
    # 不在场的装备者、其他元素的祭礼套不影响
    assert _first_aura_frames([_member('bennett'), _member('diluc', 'prayersforillumination', 1)]) == pytest.approx(126)
    assert _first_aura_frames([_member('bennett', 'prayersfordestiny', 1), _member('diluc')]) == pytest.approx(126)
