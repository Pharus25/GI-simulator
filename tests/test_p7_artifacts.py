"""P7 圣遗物：描述校验、二件套与四件套效果、到期与按帧战斗。"""
import importlib
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.health import HealthState
from gi_simulator.skills.hutao import actions as ht

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
HUTAO = 10000046
MAIN = dict(sands='hp_percent', goblet='pyro_damage_bonus', circlet='crit_damage')
SETS = {'marechausseehunter': 'marechaussee_hunter', 'obsidiancodex': 'obsidian_codex'}


def build(key, pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={key: pieces} if pieces else {})


def request(key, pieces=4):
    r = ActionRequest(action=ht.cast_skill(), party=[
        PartyMember(character=load_character('hutao'), artifacts=build(key, pieces)),
        PartyMember(character=load_character('xingqiu'))])
    for i, m in enumerate(r.party):
        hp = resolve_member_stats(r, i)['hp']
        r.health_states[m.character.id] = HealthState(current=hp, maximum=hp)
    return r


@pytest.mark.parametrize('key', SETS)
def test_registration_records_and_mechanisms(key):
    registration = equipment_registration(f'artifact:{key}')
    package = importlib.import_module(f'gi_simulator.equipment.artifacts.{SETS[key]}.validation')
    package.validate_record(read_json(f'ChineseSimplified/artifacts/{key}.json', FIXTURES))
    with pytest.raises(ValueError):
        package.validate_record({'effect2Pc': 'changed', 'effect4Pc': 'changed'})
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


def test_marechaussee_two_piece_normal_and_charged():
    r = request('marechausseehunter', 2).model_copy(update={'action': ht.cast_normal(1), 'caster_index': 0})
    usages = calculate_action(r).damages[0].buff_usages
    assert any('marechausseehunter' in u.name and u.values.get('damage_bonus') == pytest.approx(.15) for u in usages)


def test_marechaussee_stacks_on_hp_change():
    r = request('marechausseehunter').model_copy(update={'caster_index': 0, 'active_index': 0})
    before = resolve_member_stats(r, 0)['crit_rate']
    r = apply_action_result(r, calculate_action(r))  # 彼岸蝶舞扣血
    assert resolve_member_stats(r, 0)['crit_rate'] - before == pytest.approx(.12)
    from gi_simulator.equipment.artifacts.marechaussee_hunter.mechanics import expire_in_place
    from gi_simulator.equipment.artifacts.marechaussee_hunter.models import MarechausseeHunterState
    s = MarechausseeHunterState(stacks=3)
    expire_in_place(s, 'marechausseehunter.stacks')
    assert s.stacks == 0


def test_battle_marechaussee_expires_after_five_seconds():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('hutao'), artifacts=build('marechausseehunter', 4)),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=400)])], log_mode='full'))
    assert out.completed, out.error
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'marechausseehunter.stacks']
    assert expiry == [300]


def test_obsidian_codex_blessing_bonus_and_consumption_crit():
    from gi_simulator.models.events import NightsoulConsumeEvent
    from gi_simulator import record_combat_events
    from gi_simulator.skills.mavuika.models import MavuikaState
    from gi_simulator.skills.mavuika import actions as mv
    r = ActionRequest(action=mv.cast_skill(), party=[
        PartyMember(character=load_character('mavuika'), artifacts=build('obsidiancodex', 4)),
        PartyMember(character=load_character('xingqiu'))])
    r.character_states[10000106] = MavuikaState(blessing=True, nightsoul=80)
    names = {b.name: b for b in resolve_member_snapshot(r, 0).buffs}
    assert names['黑曜秘典·2件套'].damage_bonus == pytest.approx(.15) and '黑曜秘典·4件套' not in names
    event = NightsoulConsumeEvent(source_id=10000106, amount=.5)
    r = apply_action_result(r, record_combat_events(r, [event]))
    assert '黑曜秘典·4件套' not in {b.name for b in resolve_member_snapshot(r, 0).buffs}
    r = apply_action_result(r, record_combat_events(r, [event]))
    assert {b.name: b for b in resolve_member_snapshot(r, 0).buffs}['黑曜秘典·4件套'].crit_rate == pytest.approx(.4)
    off = r.model_copy(update={'active_index': 1})
    assert '黑曜秘典·2件套' not in {b.name for b in resolve_member_snapshot(off, 0).buffs}
