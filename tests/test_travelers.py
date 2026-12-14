"""旅行者的共用部分：元素形态身份与面板、空 / 荧版本、共用帧表、队伍唯一、展柜匹配。"""
import json
from dataclasses import replace

import pytest
from enka.enums.gi import Element
from enka.models.gi import Character

from gi_simulator import ActionRequest, PartyMember, Skill, load_character
from gi_simulator.battle import timing as battle_timings
from gi_simulator.battle.timing import load_battle_timings, resolve_timing
from gi_simulator.catalog.travelers import FORMS, TRAVELERS, is_traveler, record_key
from gi_simulator.data.upstream import read_character_weapon_type, read_json
from gi_simulator.engine.stats import resolve_stats
from gi_simulator.integrations.enka import select_enka_character


@pytest.mark.parametrize('identity', TRAVELERS, ids=lambda identity: identity.key)
def test_form_identity_matches_upstream(identity):
    element, label = FORMS[identity.key]
    for kind in ('talents', 'constellations'):
        record = read_json(f'ChineseSimplified/{kind}/{identity.key}.json')
        assert record['id'] == identity.character_id
        assert record['name'] == f'旅行者 ({label}元素)'
    character = load_character(identity.key)
    assert (character.id, character.name) == (identity.character_id, f'旅行者（{label}）')
    assert character.element == Element[element.upper()]
    assert read_character_weapon_type(identity.character_id) == 'WEAPON_SWORD_ONE_HAND'
    assert is_traveler(character) and record_key(identity.key) == 'lumine'


def test_story_stats_are_part_of_the_panel():
    plain = resolve_stats(load_character('lumine'), {})
    form = resolve_stats(load_character('traveleranemo'), {})
    # 基础攻击力 +10、基础生命值 +50，再乘 20% 与突破的 24% 攻击力。
    base_attack = plain['attack'] / 1.24
    assert form['attack'] == pytest.approx((base_attack + 10) * 1.44)
    assert form['hp'] == pytest.approx((plain['hp'] + 50) * 1.2)
    assert form['defense'] == pytest.approx(plain['defense'] * 1.2)
    assert form['elemental_mastery'] == 75
    assert form['crit_rate'] == pytest.approx(.15) and form['crit_damage'] == pytest.approx(.7)
    assert form['energy_recharge'] == pytest.approx(1.2)


def test_party_accepts_one_traveler_only():
    members = [PartyMember(character=load_character(key)) for key in ('traveleranemo', 'travelergeo')]
    with pytest.raises(ValueError, match='more than one Traveler'):
        ActionRequest(party=members, action=Skill(name='probe', multiplier=0, element='none'))


def test_variant_requires_a_declaring_registration(monkeypatch):
    import gi_simulator.extensions.registry as registry
    character = load_character('furina')
    with pytest.raises(ValueError, match="no variant 'aether'"):
        PartyMember(character=character, variant='aether')
    registrations = dict(registry.characters())
    registrations['furina'] = replace(registrations['furina'], variants=('lumine', 'aether'))
    monkeypatch.setattr(registry, 'CHARACTERS', registrations)
    assert PartyMember(character=character, variant='aether').variant == 'aether'
    with pytest.raises(ValueError, match='available: lumine, aether'):
        PartyMember(character=character, variant='paimon')


@pytest.fixture
def form_timings(tmp_path, monkeypatch):
    """只含一个引入共用帧表的旅行者帧表文件。"""
    root = battle_timings.files('gi_simulator.data')
    for name in ('battle_timings.json', 'traveler_timings.json'):
        (tmp_path / name).write_text(root.joinpath(name).read_text(encoding='utf-8'), encoding='utf-8')
    (tmp_path / 'traveler_anemo').mkdir()
    (tmp_path / 'traveler_anemo' / 'timings.json').write_text(json.dumps({
        'character': 'traveleranemo', 'include': 'traveler_timings.json',
        'actions': {'skill': {'duration_frames': 74, 'hit_frames': [30]},
                    'high_plunge': {'duration_frames': 99, 'hit_frames': [50]}},
        'variants': {'aether': {'actions': {'skill': {'duration_frames': 70, 'hit_frames': [31]}}}},
    }), encoding='utf-8')
    monkeypatch.setattr(battle_timings, 'files', lambda package: tmp_path)
    load_battle_timings.cache_clear()
    yield load_battle_timings()
    load_battle_timings.cache_clear()


def test_shared_timings_and_variants(form_timings):
    def frames(key, variant=None, **options):
        timing = resolve_timing('traveleranemo', key, {}, variant=variant, **options)[0]
        return timing.duration_frames, timing.hit_frames

    assert frames('normal_attack_1') == frames('normal_attack_1', 'lumine') == (32, [16])
    assert frames('normal_attack_1', 'aether') == (28, [13])
    assert frames('charged_attack') == (58, [14, 25]) and frames('charged_attack', 'aether') == (55, [9, 20])
    # 版本没有专属帧的动作沿用默认版本；角色自己的条目优先于共用帧表。
    assert frames('low_plunge', 'aether') == frames('low_plunge') == (74, [47])
    assert frames('high_plunge') == (99, [50])
    assert frames('skill') == (74, [30]) and frames('skill', 'aether') == (70, [31])
    # 荧为 BODY_GIRL，空为 BODY_BOY。
    assert frames('dash')[0] == frames('dash', 'lumine')[0] == 20 and frames('dash', 'aether')[0] == 21
    assert form_timings.coordinated_delays == {'traveleranemo': {'xingqiu': 7}, 'traveleranemo@aether': {'xingqiu': 8}}


def test_enka_showcase_matches_the_element():
    entries = [Character.model_construct(id=10000005, element=Element.GEO),
               Character.model_construct(id=10000007, element=Element.ANEMO)]
    assert select_enka_character(entries, 'traveleranemo') is entries[1]
    assert select_enka_character(entries, 'travelergeo') is entries[0]
    with pytest.raises(ValueError, match='not visible'):
        select_enka_character(entries, 'travelerpyro')
