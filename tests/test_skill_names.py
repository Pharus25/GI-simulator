"""一格标签里有多个倍率时的伤害名字（data/skill_data.py 的 variant_name）。"""
import pytest

from gi_simulator.data.skill_data import variant_name
from gi_simulator.skills.skirk.definition import DEFINITION as SKIRK


@pytest.mark.parametrize('label, template, param, name', [
    ('三段伤害', '{param3:F1P}+{param4:F1P}', 'param4', '三段伤害 · 第 2 击'),
    ('苍噬伤害', '{param16:F1P}*2+{param17:F1P}*2', 'param16', '苍噬伤害 · 第 1 部分'),
    ('低空/高空坠地冲击伤害', '{param9:P}/{param10:P}', 'param10', '高空坠地冲击伤害'),
    ('炽热激情状态低空/高空坠地冲击伤害', '{param15:P}/{param16:P}', 'param15', '炽热激情状态低空坠地冲击伤害'),
    ('剑舞步/旋舞步一段伤害', '{param1:F1P}/{param2:F1P}生命值上限', 'param2', '旋舞步一段伤害'),
    ('岩脊伤害/共鸣伤害', '{param1:F1P}/{param2:F1P}', 'param2', '共鸣伤害'),
    ('破晓终奏星超导/星扩散伤害', '{param3:P}/{param4:P}', 'param3', '破晓终奏星超导伤害'),
    ('袖伤害', '{param1:P}攻击力+{param2:P}防御力', 'param1', '袖伤害'),
    ('月转时隙三段伤害', '{param8:F1P}+{param9:F1P}防御力', 'param8', '月转时隙三段伤害 · 第 1 击'),
    ('一段伤害', '{param1:F1P}', 'param1', '一段伤害'),
])
def test_variant_name(label, template, param, name):
    assert variant_name(label, template, param) == name


def test_unclear_options_need_an_explicit_name():
    with pytest.raises(ValueError, match='give the damage component a name'):
        variant_name('闲云冲击波伤害', '{param2:F1P}/{param3:F1P}/{param4:F1P}', 'param2')


def test_no_damage_name_shows_a_raw_parameter():
    assert SKIRK.damage('flash_normal_attack_3_hit_2').name == '极恶技·闪 · 三段伤害 · 第 2 击'
