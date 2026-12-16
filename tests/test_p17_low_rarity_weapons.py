"""一、二星武器：没有副属性和被动，最高 70 级（突破 4 阶），不能精炼。"""
import pytest

from gi_simulator import load_character, load_weapon
from gi_simulator.data.weapons import WEAPON_IDENTITIES, WEAPON_RARITIES, weapon_properties
from gi_simulator.equipment.weapons.builds import weapon_stats
from gi_simulator.models.weapons import WeaponBuild

LOW = {
    'dullblade': (11101, '无锋剑', 'WEAPON_SWORD_ONE_HAND', 1),
    'silversword': (11201, '银剑', 'WEAPON_SWORD_ONE_HAND', 2),
    'wastergreatsword': (12101, '训练大剑', 'WEAPON_CLAYMORE', 1),
    'oldmercspal': (12201, '佣兵重剑', 'WEAPON_CLAYMORE', 2),
    'beginnersprotector': (13101, '新手长枪', 'WEAPON_POLE', 1),
    'ironpoint': (13201, '铁尖枪', 'WEAPON_POLE', 2),
    'huntersbow': (15101, '猎弓', 'WEAPON_BOW', 1),
    'seasonedhuntersbow': (15201, '历练的猎弓', 'WEAPON_BOW', 2),
    'apprenticesnotes': (14101, '学徒笔记', 'WEAPON_CATALYST', 1),
    'pocketgrimoire': (14201, '口袋魔导书', 'WEAPON_CATALYST', 2),
}


@pytest.mark.parametrize('key', LOW)
def test_registration_matches_upstream(key):
    identity, name, weapon_type, rarity = LOW[key]
    assert WEAPON_IDENTITIES[key] == (name, weapon_type, None)
    assert WEAPON_RARITIES[key] == rarity
    build = load_weapon(name)
    assert (build.key, build.level, build.ascension, build.refinement) == (key, 70, 4, 1)
    assert load_weapon(identity).key == key


def test_base_attack_growth():
    # 二星 1 级 32.93，一星 23.245；70 级突破 4 阶读 GROW_CURVE_ATTACK_101 曲线加突破加成 46.7。
    _, attack, specialized, ranks = weapon_properties('silversword', 1, 0, 1)
    assert attack == pytest.approx(32.93) and specialized == 0 and ranks == []
    _, attack, _, _ = weapon_properties('dullblade', 1, 0, 1)
    assert attack == pytest.approx(23.245)
    _, attack, _, _ = weapon_properties('silversword', 70, 4, 1)
    assert attack == pytest.approx(243, abs=0.5)  # 游戏内 70 级银剑 243
    _, attack, _, _ = weapon_properties('dullblade', 70, 4, 1)
    assert attack == pytest.approx(185, abs=0.5)  # 游戏内 70 级无锋剑 185


def test_panel_has_only_base_attack():
    character = load_character('xingqiu')
    build = load_weapon('silversword')
    assert set(weapon_stats(character, build)) == {'base_attack'}
    summary = build.to_display_dict()
    assert summary['passive'] is None and 'crit_rate' not in summary


@pytest.mark.parametrize('kwargs', [
    {'level': 80, 'ascension': 5}, {'level': 90, 'ascension': 6}, {'level': 71, 'ascension': 4},
    {'refinement': 2}, {'refinement': 5},
])
def test_progression_capped(kwargs):
    with pytest.raises(ValueError):
        load_weapon('silversword', **kwargs)


def test_explicit_levels_and_round_trip():
    build = load_weapon('huntersbow', level=40, ascension=1)
    assert (build.level, build.ascension) == (40, 1)
    assert WeaponBuild.model_validate(build.model_dump()) == build
    # 只给出键时同样取 70 级满突破；高星武器仍默认 90 级。
    assert (WeaponBuild(key='pocketgrimoire').level, WeaponBuild(key='coolsteel').level) == (70, 90)


def test_battle_with_low_rarity_weapon():
    from gi_simulator import ActionCommand, BattleRequest, PartyMember, Rotation, simulate_battle
    party = [PartyMember(character=load_character('xingqiu'), weapon=WeaponBuild(key='silversword'))]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=[
        ActionCommand(action='normal_attack_1')])]))
    assert out.completed, out.error
    assert out.total_damage > 0
