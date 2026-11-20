"""影中沉凝的幻灭：描述校验、二件套攻击力、四件套超导与星超导增伤、超导影响下的命中暴击率与按帧战斗。"""
from pathlib import Path

import pytest

from gi_simulator import ActionRequest, PartyMember, artifacts_from_stats, calculate_action, load_character
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.disenchantment_in_deep_shadow.definition import MECHANISMS
from gi_simulator.equipment.artifacts.disenchantment_in_deep_shadow.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.sandrone import actions as sandrone

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
SANDRONE = 10000133
SOURCE = 'artifact:disenchantmentindeepshadow'
SHRED = AppliedEffect(effect_id='reaction.superconduct', exclusive_group='reaction.physical_shred', strength=40,
                      source_id=SANDRONE, target='enemy', duration=12,
                      buff=Buff(name='Superconduct', elemental_resistance_shred={'none': 40}))


def build(pieces):
    return artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='cryo_damage_bonus', circlet='crit_rate'),
                                substats={}, sets={'disenchantmentindeepshadow': pieces} if pieces else {})


def request(pieces=4, shred=False):
    return ActionRequest(action=sandrone.cast_skill(), enemy_buffs=[SHRED] if shred else [], party=[
        PartyMember(character=load_character('sandrone'), artifacts=build(pieces)),
        PartyMember(character=load_character('xingqiu'))])


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15046
    validate_record(read_json('ChineseSimplified/artifacts/disenchantmentindeepshadow.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '攻击力提高18%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_reaction_modifiers():
    buff = next(b for b in collect_member_buffs(request(), 0) if b.name == '影中沉凝的幻灭·超导反应')
    bonuses = {tuple(m.reactions): m.damage_bonus for m in buff.reaction_modifiers}
    assert bonuses == {(Reaction.SUPERCONDUCT,): pytest.approx(.8), (Reaction.STELLAR_CONDUCT,): pytest.approx(.4)}
    assert not [b for b in collect_member_buffs(request(2), 0) if b.name == '影中沉凝的幻灭·超导反应']


def test_crit_rate_against_superconducted_enemy():
    def crit(r):
        return calculate_action(r).damages[0].effective_crit_rate
    assert crit(request(shred=True)) - crit(request()) == pytest.approx(.16)
    assert crit(request(2, shred=True)) == pytest.approx(crit(request(2)))

