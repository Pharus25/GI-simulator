"""炉火融炼之心：描述校验、二件套攻击力、四件套星烁触发（装备者攻击力、全队星烁反应增伤、多名装备者不叠加）。"""
import json
from pathlib import Path

import pytest

from gi_simulator import ActionRequest, PartyMember, artifacts_from_stats, load_character
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.heartofthefurnace.definition import MECHANISMS
from gi_simulator.equipment.artifacts.heartofthefurnace.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing
from scripts.compare_gcsim import ours

ROOT = Path(__file__).parents[1]
FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
SOURCE = 'artifact:heartofthefurnace'
STELLAR = ('stellar_conduct', 'stellar_swirl')


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15048
    validate_record(read_json('ChineseSimplified/artifacts/heartofthefurnace.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '攻击力提高18%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces,bonus', [(1, 0), (2, .18), (4, .18)])
def test_two_piece_attack(pieces, bonus):
    artifacts = artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus',
                                                     circlet='crit_damage'), substats={},
                                     sets={'heartofthefurnace': pieces})
    r = ActionRequest(action=keqing.cast_normal_attack(1), party=[
        PartyMember(character=load_character('keqing'), artifacts=artifacts)])
    assert sum(b.attack_percent for b in collect_member_buffs(r, 0) if b.name.startswith('炉火融炼之心')) == \
        pytest.approx(bonus)


def run(tmp_path, holders=('alyosha',)):
    spec = json.loads((ROOT / 'examples/gcsim/heartofthefurnace_alyosha_team.json').read_text())
    for m in spec['party']:
        m['sets'] = {'heartofthefurnace': 4} if m['key'] in holders else {'gladiatorsfinale': 2}
    result = ours(spec, tmp_path)
    assert result.completed, result.error
    return result


def stellar_bonus(entry):
    return [(u['recipient_id'], u['values']['reaction.damage_bonus']) for u in entry.details['buff_usages']
            if u['name'] == '炉火融炼之心·星烁反应增伤']


def test_holder_trigger_buffs_holder_attack_and_party_stellar_damage(tmp_path):
    result = run(tmp_path)
    alyosha = resolve_character_id('alyosha')
    first = min(e.frame for e in result.logs if e.kind == 'reaction' and e.actor == alyosha
                and e.details['reaction'] in STELLAR)
    stellar = [e for e in result.logs if e.kind == 'damage' and e.details.get('reaction') in STELLAR]
    # 装备者第一次触发星烁反应之前（队友触发的）没有增益；之后队友造成的星烁伤害也吃到 50%。
    assert all(not stellar_bonus(e) for e in stellar if e.frame < first)
    boosted = {r for e in stellar for r, v in stellar_bonus(e)}
    assert len(boosted) >= 3  # 阿罗夏本人在这套轮换里不直接造成星烁伤害
    assert {v for e in stellar for _, v in stellar_bonus(e)} == {.5}
    attack = [u['values'] for e in result.logs if e.kind == 'damage' and e.actor == alyosha
              for u in e.details['buff_usages'] if u['name'] == '炉火融炼之心']
    assert attack and all(v == {'attack_percent': .12} for v in attack)


def test_multiple_holders_do_not_stack_stellar_bonus(tmp_path):
    result = run(tmp_path, holders=('alyosha', 'odette'))
    stellar = [e for e in result.logs if e.kind == 'damage' and e.details.get('reaction') in STELLAR]
    per = [stellar_bonus(e) for e in stellar]
    assert any(per)
    for usages in per:
        recipients = [r for r, _ in usages]
        assert len(recipients) == len(set(recipients))  # 每名贡献者至多一份 50%
