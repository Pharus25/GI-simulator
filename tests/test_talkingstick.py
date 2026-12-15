"""聊聊棒：承受元素附着（SelfAuraEvent）触发的攻击力与全元素伤害加成，各自 12 秒限频、15 秒持续。"""
import copy

import pytest
from enka.enums.gi import Element

from gi_simulator import (
    ActionCommand,
    ActionRequest,
    BattleRequest,
    HitContext,
    PartyMember,
    Rotation,
    SelfAuraEvent,
    Skill,
    Swap,
    Wait,
    apply_action_result,
    calculate_action,
    load_character,
    record_combat_events,
    simulate_battle,
)
from gi_simulator.data.upstream import read_json
from gi_simulator.equipment.weapons.talking_stick.mechanics import expire_talking_stick
from gi_simulator.equipment.weapons.talking_stick.validation import validate_passive
from gi_simulator.models.weapons import WeaponBuild

SOURCE = 'weapon:talkingstick'


def _member(char_key, weapon_key, refinement=1):
    return PartyMember(character=load_character(char_key),
                       weapon=WeaponBuild(key=weapon_key, refinement=refinement))


def _request(party, active_index=0, element=Element.PYRO):
    return ActionRequest(party=party, caster_index=0, active_index=active_index,
                         action=Skill(name='hit', multiplier=100.0, element=element, damage_type='normal'),
                         hit_contexts=[HitContext(hit=True)])


def _aura(request, source, target, element):
    return apply_action_result(request, record_combat_events(
        request, [SelfAuraEvent(source_id=source, target_id=target, element=element)]))


def _state(request, holder):
    return request.equipment_states[holder].effect(SOURCE)


def _usages(request):
    return {u.name: u.values for u in calculate_action(request).damages[0].buff_usages if u.name.startswith('聊聊棒')}


def test_refinement_parameters_and_description_check():
    record = read_json('ChineseSimplified/weapons/talkingstick.json')
    assert [validate_passive(record[f'r{r}'], r) for r in range(1, 6)] == [
        [16.0, 12.0], [20.0, 15.0], [24.0, 18.0], [28.0, 21.0], [32.0, 24.0]]
    broken = copy.deepcopy(record['r1'])
    broken['description'] = broken['description'].replace('15秒', '10秒')
    with pytest.raises(ValueError):
        validate_passive(broken, 1)


def test_pyro_aura_raises_attack_and_respects_icd():
    party = [_member('diluc', 'talkingstick', 5), _member('bennett', 'mistsplitterreforged')]
    diluc, bennett = (m.character.id for m in party)
    request = _request(party)
    snapshot = request.model_dump()
    events = [SelfAuraEvent(source_id=bennett, target_id=diluc, element='pyro')]
    result = record_combat_events(request, events)
    assert request.model_dump() == snapshot  # 输入请求不被修改

    after = apply_action_result(request, result)
    assert _state(after, diluc).model_dump() == {
        'attack_active': True, 'attack_ready': False, 'elemental_active': False, 'elemental_ready': True}
    assert [(e.key, e.duration) for e in result.state_events] == [
        ('talkingstick.attack', 15), ('talkingstick.attack_icd', 12)]
    assert _usages(after) == {'聊聊棒·火元素': {'attack_percent': pytest.approx(0.32)}}

    # 限频内再次承受火元素附着：不刷新、不发出新的窗口
    again = record_combat_events(after, events)
    assert again.state_events == []

    # 限频结束后可再次触发；增益到期后攻击力加成消失
    ready = expire_talking_stick(after, diluc, 'attack_icd')
    assert _state(ready, diluc).attack_ready is True
    assert [e.key for e in record_combat_events(ready, events).state_events] == [
        'talkingstick.attack', 'talkingstick.attack_icd']
    expired = expire_talking_stick(after, diluc, 'attack')
    assert _state(expired, diluc).attack_active is False
    assert _usages(expired) == {}


@pytest.mark.parametrize('element', ['hydro', 'cryo', 'electro', 'dendro'])
def test_other_elements_share_one_elemental_bonus_window(element):
    party = [_member('diluc', 'talkingstick', 1), _member('bennett', 'mistsplitterreforged')]
    diluc, bennett = (m.character.id for m in party)
    after = _aura(_request(party), bennett, diluc, element)
    assert _state(after, diluc).model_dump() == {
        'attack_active': False, 'attack_ready': True, 'elemental_active': True, 'elemental_ready': False}
    assert _usages(after) == {'聊聊棒·水冰雷草元素': {'all_elemental_damage_bonus': pytest.approx(0.12)}}
    # 四种元素共用限频；火元素是另一个效果，不受影响
    other = 'cryo' if element != 'cryo' else 'hydro'
    assert record_combat_events(after, [SelfAuraEvent(source_id=bennett, target_id=diluc, element=other)]).state_events == []
    both = _aura(after, bennett, diluc, 'pyro')
    assert _usages(both) == {'聊聊棒·火元素': {'attack_percent': pytest.approx(0.16)},
                             '聊聊棒·水冰雷草元素': {'all_elemental_damage_bonus': pytest.approx(0.12)}}


def test_physical_hit_does_not_use_elemental_bonus_value():
    party = [_member('diluc', 'talkingstick', 1), _member('bennett', 'mistsplitterreforged')]
    diluc, bennett = (m.character.id for m in party)
    after = _aura(_request(party, element=Element.NONE), bennett, diluc, 'hydro')
    damage = calculate_action(after).damages[0]
    baseline = calculate_action(_request(party, element=Element.NONE)).damages[0]
    assert damage.expected == pytest.approx(baseline.expected)


def test_only_the_affected_holder_triggers():
    party = [_member('diluc', 'talkingstick', 1), _member('beidou', 'talkingstick', 1)]
    diluc, beidou = (m.character.id for m in party)
    after = _aura(_request(party), diluc, beidou, 'pyro')
    assert _state(after, beidou).attack_active is True
    assert diluc not in after.equipment_states or _state(after, diluc).attack_active is False


def _battle(party, steps):
    return simulate_battle(BattleRequest(party=party, log_mode='full', rotations=[Rotation(steps=steps)]))


def test_battle_bennett_field_triggers_on_field_holder_once_per_icd():
    party = [_member('bennett', 'mistsplitterreforged'), _member('diluc', 'talkingstick', 1)]
    bennett, diluc = (m.character.id for m in party)
    out = _battle(party, [
        ActionCommand(actor='bennett', action='burst'),
        Swap(actor='diluc'),
        Wait(frames=1200),
    ])
    # 鼓舞领域第 34 帧起每 60 帧附着一次火元素（13 次），第 63 帧切到迪卢克
    assert [e.frame for e in out.logs if e.kind == 'self_aura' and e.actor == bennett] == list(range(34, 755, 60))
    windows = [(e.frame, e.kind, e.details['key']) for e in out.logs
               if e.kind in ('state', 'state_expire') and e.actor == diluc]
    # 第 34 帧附着在班尼特身上，不触发；第 94 帧是迪卢克第一次承受火元素附着，其后 720 帧限频内的 11 次附着不触发
    assert windows == [
        (94, 'state', 'talkingstick.attack'),
        (94, 'state', 'talkingstick.attack_icd'),
        (94 + 720, 'state_expire', 'talkingstick.attack_icd'),
        (94 + 900, 'state_expire', 'talkingstick.attack'),
    ]
    assert out.final_state['equipment'][str(diluc)]['effects'][SOURCE] == {
        'attack_active': False, 'attack_ready': True, 'elemental_active': False, 'elemental_ready': True}
