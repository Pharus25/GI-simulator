"""按上游「月兆祝赐」被动自动推导月兆身份、月兆等级与开启的月反应；可关闭。"""
import pytest

from gi_simulator import ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Skill, Wait, load_character, simulate_battle
from gi_simulator.models.enums import Reaction
from gi_simulator.skills import lunar


def request(keys, **kwargs):
    return ActionRequest(party=[PartyMember(character=load_character(k)) for k in keys],
                         action=Skill(name='查询', multiplier=0, element='none'), **kwargs)


@pytest.mark.parametrize('key,enabled', [
    ('ineffa', {Reaction.LUNAR_CHARGED}), ('lauma', {Reaction.LUNAR_BLOOM}), ('aino', set()), ('jahoda', set()),
    ('columbina', {Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE}),
    ('zibai', {Reaction.LUNAR_CRYSTALLIZE}), ('xingqiu', None)])
def test_upstream_benediction(key, enabled):
    result = lunar.upstream_benediction(key)
    assert (set(result) if result is not None else None) == enabled


def test_upstream_matches_implemented_declarations():
    from gi_simulator.skills.runtime import collect_party_values
    r = request(('ineffa', 'flins', 'lauma', 'columbina'))
    declared = collect_party_values(r, 'reaction_capabilities')
    derived = lunar.upstream_capabilities(r.party)
    merge = lambda contexts: ({m for c in contexts for m in c.moonsign_members},
                              {v for c in contexts for v in c.enabled_variants})
    assert merge(derived) == merge(declared)


def test_unimplemented_benediction_counts_and_switch(monkeypatch):
    # 行秋本身没有月兆被动：模拟一名机制未实现、但上游有「月兆祝赐」的角色。
    monkeypatch.setattr(lunar, 'upstream_benediction', lambda key: frozenset() if key == 'xingqiu' else None)
    assert lunar.moonsign_level(request(('ineffa', 'xingqiu'))) == 2
    assert lunar.moonsign_level(request(('ineffa', 'xingqiu'), auto_moonsign=False)) == 1


@pytest.mark.parametrize('auto', [True, False])
def test_battle_assumption_and_switch(auto):
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character(k)) for k in ('ineffa', 'xingqiu')], auto_moonsign=auto,
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=30)])]))
    assert out.completed, out.error
    assert any('月兆祝赐' in a for a in out.assumptions) == auto
