"""奥黛塔：固定数据、独舞倒影、破晓终奏、雪鹄之梦、华彩、星烁修正、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.models.reactions import ReactionDamageResult
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.odette import actions as o
from gi_simulator.skills.odette import mechanics
from gi_simulator.skills.odette.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.odette.mechanics import expire_odette, transfer_splendor
from gi_simulator.skills.odette.models import OdetteState
from gi_simulator.skills.odette.validation import validate_data

ID = 10000150
KAZUHA = 10000047
FIXTURES = Path(__file__).with_name('fixtures') / 'odette'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['odette']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, ascension=6, level=None, attack=None):
    level = level or {6: 90, 4: 70, 3: 60, 0: 20}[ascension]
    r = ActionRequest(action=o.cast_skill(), party=[
        PartyMember(character=load_character('odette', level=level, ascension=ascension), constellation=cons),
        PartyMember(character=load_character('kaedeharakazuha'))])
    if attack is not None:
        r.party[0].buffs.append(Buff(name='test ATK', flat_attack=attack - resolve_member_stats(r, 0)['attack']))
    return r


def step(r, action, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True, **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def with_radiance(r, value):
    r = r.model_copy(deep=True)
    state(r).radiance = value
    return r


# ---- 数据与定义 -------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('odette')
    assert registration.energy_max == 60 and registration.constellation_id == 15001
    resolve(registration.validate_data)(None)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, v in DEFINITION.components.items() if v.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = o.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level))
    assert skill.damage_type == component.damage_type
    assert skill.element == (Element.NONE if element == 'none' else Element.CRYO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/odette.json'
    data = json.loads(path.read_text())
    data['passive3']['description'] = data['passive3']['description'].replace('14%', '20%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive3'):
        validate_data(tmp_path)


def test_reaction_capabilities_enable_stellar_variants():
    context, = mechanics.reaction_capabilities(request())
    assert context.enabled_variants == {Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL}


# ---- 战技、倒影与华彩 -----------------------------------------------------------------

@pytest.mark.parametrize('cons,stacks', [(0, 4), (1, 6)])
def test_skill_summons_double_with_splendor(cons, stacks):
    r, result = step(request(cons), o.cast_skill())
    s = state(r)
    assert s.double_active and s.recast_ready and s.splendor_self == stacks and s.splendor_others == 0
    assert {(e.key, e.duration) for e in result.state_events} >= {('odette.double', 20), ('odette.recast', 6)}
    low, _ = step(request(ascension=0), o.cast_skill())
    assert state(low).splendor_self == 0


def test_splendor_transfer_rates_and_c6():
    r, _ = step(request(0), o.cast_skill())
    moved = state(transfer_splendor(r, 3))
    assert (moved.splendor_self, moved.splendor_others) == (1, 3)
    assert (state(transfer_splendor(r, 10)).splendor_self, state(transfer_splendor(r, 10)).splendor_others) == (0, 4)
    r1, _ = step(request(1), o.cast_skill())
    assert (state(transfer_splendor(r1, 2)).splendor_self, state(transfer_splendor(r1, 2)).splendor_others) == (2, 4)
    r6, _ = step(request(6), o.cast_skill())
    after = state(transfer_splendor(r6, 5))
    assert after.splendor_self == 6 and after.splendor_others == 6


def test_double_moves_alternate_and_gain_stellar_after_coda():
    r, _ = step(request(), o.cast_skill())
    r, plume = step(r, o.cast_double_tick())
    r, wing = step(r, o.cast_double_tick())
    assert [d.breakdown.skill_multiplier for d in (plume.damages[0], wing.damages[0])] == [
        pytest.approx(param('combat2', 'param5')), pytest.approx(param('combat2', 'param8'))]
    assert len(plume.damages) == len(wing.damages) == 1
    r, _ = step(r, o.cast_skill_recast())
    assert state(r).upgraded and state(r).next_move == 'plume'
    _, no_radiance = step(r, o.cast_double_tick())
    assert len(no_radiance.damages) == 1
    _, stellar = step(with_radiance(r, 'stellar_conduct'), o.cast_double_tick())
    assert isinstance(stellar.damages[1], ReactionDamageResult)
    assert stellar.damages[1].breakdown.reaction == Reaction.STELLAR_CONDUCT
    with pytest.raises(ValueError, match='Dance Double'):
        step(expire_odette(r, 'double'), o.cast_double_tick())


@pytest.mark.parametrize('radiance,reaction', [('none', Reaction.STELLAR_CONDUCT),
                                               ('stellar_conduct', Reaction.STELLAR_CONDUCT),
                                               ('stellar_swirl', Reaction.STELLAR_SWIRL)])
def test_coda_final_follows_radiance(radiance, reaction):
    r, _ = step(request(), o.cast_skill())
    r, coda = step(with_radiance(r, radiance), o.cast_skill_recast())
    assert [isinstance(d, ReactionDamageResult) for d in coda.damages] == [False, False, False, True]
    assert coda.damages[-1].breakdown.reaction == reaction
    assert not state(r).recast_ready
    with pytest.raises(ValueError, match='Coda'):
        step(r, o.cast_skill_recast())


def test_c1_adds_extra_stellar_hit():
    r, _ = step(request(1), o.cast_skill())
    _, coda = step(with_radiance(r, 'stellar_swirl'), o.cast_skill_recast())
    assert len(coda.damages) == 5 and coda.damages[-1].breakdown.reaction == Reaction.STELLAR_SWIRL


def test_a4_scales_direct_stellar_damage_with_attack():
    def coda(attack):
        r, _ = step(request(attack=attack), o.cast_skill())
        return step(r, o.cast_skill_recast())[1].damages[-1].non_critical
    low, high = coda(1000), coda(2000)
    # 攻击力 2000：超出部分 1000 点 → +15%；基础伤害与攻击力成正比（2 倍），星耀祝礼基础加成 7%→14%。
    assert high / low == pytest.approx(2 * 1.15 * 1.14 / 1.07, rel=1e-6)
    r, _ = step(request(ascension=3, attack=2000), o.cast_skill())
    # 未暴击伤害不受突破阶段的暴伤副属性影响。
    c1 = step(r, o.cast_skill_recast())[1].damages[-1].non_critical
    assert c1 == pytest.approx(high / 1.15, rel=1e-6)


# ---- 爆发与雪鹄之梦 ---------------------------------------------------------------------

def test_burst_grants_dream_and_refreshes_double():
    r, _ = step(request(), o.cast_skill())
    r = transfer_splendor(r, 2)
    r, burst = step(r, o.cast_burst())
    assert len(burst.damages) == 4 and state(r).dream_active
    assert state(r).dream_bonus == pytest.approx(param('combat3', 'param3') * 100)
    # 倒影已在场：刷新而不重置华彩。
    assert (state(r).splendor_self, state(r).splendor_others) == (2, 2) and state(r).recast_ready
    assert not state(expire_odette(r, 'dream')).dream_active


# ---- 星烁反应修正 -------------------------------------------------------------------------

def modifiers(r, reaction=Reaction.STELLAR_SWIRL):
    damage = ReactionDamageRequest(reaction=reaction, element='cryo', origin='indirect', contributors=[
        ReactionContributor(source_id=ID), ReactionContributor(source_id=KAZUHA)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    return {c.source_id: c.modifiers[-1] for c in damage.contributors if c.modifiers}


@pytest.mark.parametrize('cons', [0, 4, 6])
def test_stellar_modifiers(cons):
    r, _ = step(request(cons, attack=1500), o.cast_skill())
    r = transfer_splendor(r, 2)
    r, _ = step(r, o.cast_burst())
    s = state(r)
    mods = modifiers(r)
    # 星耀祝礼按奥黛塔当前攻击力（四命、六命含二命华彩攻击力）计算。
    base = min(14, resolve_member_stats(r, 0)['attack'] / 100 * .7) / 100
    assert mods[ID].base_damage_bonus == pytest.approx(base) and mods[KAZUHA].base_damage_bonus == pytest.approx(base)
    dream = s.dream_bonus / 100
    assert mods[ID].damage_bonus == pytest.approx(.15 * s.splendor_self + dream)
    assert mods[KAZUHA].damage_bonus == pytest.approx(.15 * s.splendor_others + (dream / 2 if cons >= 4 else 0))
    assert mods[ID].elevation == pytest.approx(.45 if cons >= 6 else 0)
    assert mods[KAZUHA].elevation == pytest.approx(.25 if cons >= 6 else 0)


def test_non_stellar_reactions_untouched():
    r, _ = step(request(), o.cast_skill())
    damage = ReactionDamageRequest(reaction=Reaction.SWIRL, element='hydro', contributors=[ReactionContributor(source_id=ID)])
    mechanics.prepare_reaction_damage(r, damage, ActionEffects())
    assert not damage.contributors[0].modifiers


# ---- 二命与四命 ---------------------------------------------------------------------------

def test_c2_attack_per_splendor_and_radiance_shred():
    r, _ = step(request(2), o.cast_skill())
    r = transfer_splendor(r, 1)
    names = lambda req, i: {b.name: b for b in collect_character_buffs(req, i)}
    # 二命含一命：6 层，每秒转移 2 层。
    assert names(r, 0)['华彩·攻击力'].attack_percent == pytest.approx(.07 * 4)
    assert names(r, 1)['华彩·攻击力'].attack_percent == pytest.approx(.07 * 2)
    assert '独舞倒影·减抗' not in names(r, 0)
    swirl = names(with_radiance(r, 'stellar_swirl'), 1)['独舞倒影·减抗']
    assert swirl.elemental_resistance_shred == {Element.CRYO: pytest.approx(.2), Element.ANEMO: pytest.approx(.2)}
    conduct = names(with_radiance(r, 'stellar_conduct'), 0)['独舞倒影·减抗']
    assert set(conduct.elemental_resistance_shred) == {Element.CRYO, Element.ELECTRO}
    assert not collect_character_buffs(step(request(1), o.cast_skill())[0], 0)


def test_c4_coordinated_attack_and_interval():
    r, _ = step(request(4), o.cast_skill())
    r, coda = step(with_radiance(r, 'stellar_swirl'), o.cast_skill_recast())
    assert [f.skill.source.key for f in coda.followups] == ['c4_swirl']
    assert ('odette.c4_icd', 3.5) in {(e.key, e.duration) for e in coda.state_events}
    r, _ = step(r, o.cast_skill())
    _, again = step(with_radiance(r, 'stellar_swirl'), o.cast_skill_recast())
    assert not again.followups
    r3, _ = step(request(3), o.cast_skill())
    assert not step(r3, o.cast_skill_recast())[1].followups


def test_state_validation_and_roundtrip():
    bad = request(0)
    bad.character_states[ID] = OdetteState(double_active=True, splendor_self=6)
    with pytest.raises(ValueError, match='Splendor'):
        calculate_action(bad.model_copy(update={'action': o.cast_double_tick()}))
    s = OdetteState(radiance='stellar_swirl', double_active=True, splendor_self=3, dream_active=True, dream_bonus=50)
    assert OdetteState.model_validate_json(s.model_dump_json()) == s


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(cons, steps, party=('odette', 'kaedeharakazuha')):
    r = BattleRequest(party=[PartyMember(character=load_character(k), constellation=cons) for k in party],
                      rotations=[Rotation(steps=steps)], log_mode='full')
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def frames(out, fragment):
    return [e.frame for e in out.logs if e.kind == 'damage' and fragment in e.details['skill']]


def test_battle_double_cadence_and_expiry():
    out = battle(0, [act('skill'), Wait(frames=1300)])
    assert out.completed, out.error
    plume, wing = frames(out, '拂羽舞步伤害'), frames(out, '旋翼舞步伤害')
    assert plume[0] == 23 + 134 and wing[0] == plume[0] + 109 and plume[1] == wing[0] + 125
    expiry = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'odette.double']
    assert expiry == [1200] and all(f < 1200 for f in plume + wing)


def test_battle_skill_becomes_coda_and_follows_swirl_radiance():
    out = battle(0, [act('skill'), Swap(actor='kaedeharakazuha'), act('skill'), Swap(actor='odette'), act('skill'),
                     Wait(frames=300)])
    assert out.completed, out.error
    starts = [e.details['action'] for e in out.logs if e.kind == 'action_start' and e.actor == ID and not e.details['background']]
    assert starts == ['skill', 'skill_recast']
    finals = [e for e in out.logs if e.kind == 'damage' and '破晓终奏星超导/星扩散' in e.details['skill']]
    assert finals and finals[0].details['reaction'] == 'stellar_swirl'
    assert frames(out, '拂羽舞步星超导/星扩散')


def test_battle_splendor_transfers_only_while_off_field():
    out = battle(0, [act('skill'), Wait(frames=200), Swap(actor='kaedeharakazuha'), Wait(frames=200)])
    assert out.completed, out.error
    final = out.final_state['characters'][str(ID)]
    assert final['splendor_self'] + final['splendor_others'] == 4 and 2 <= final['splendor_others'] <= 4
