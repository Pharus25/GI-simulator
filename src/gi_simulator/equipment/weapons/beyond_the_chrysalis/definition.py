"""蝶变：身份、参数语义与机制索引。"""
SOURCE = 'weapon:beyondthechrysalis'
KEY = 'beyondthechrysalis'
IDENTITY = 11522

# 上游 r1～r5 values 的顺序：r1 为 56% / 36% / 5 / 5（暴伤与星扩散增伤为百分点，能量为点数）。
PARAMETER_SEMANTICS = ('crit_damage', 'stellar_swirl_bonus', 'energy', 'energy_cap')

DEVOTION_NAME = '忠忱之风'
DEFIANCE_NAME = '叛弃之风'
PLENTY_NAME = '丰获之风'
SEQUENCE = (DEVOTION_NAME, DEFIANCE_NAME, PLENTY_NAME)
EFFECT_DURATION = 10
ENERGY_INTERVAL = 4

DEVOTION_KEY = 'chrysalis.devotion'
DEFIANCE_KEY = 'chrysalis.defiance'
ENERGY_ICD_KEY = 'chrysalis.energy_icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:beyondthechrysalis.sequence', 'name': '破茧的自由舞', 'phase': 'cast',
     'condition': '装备者在场施放元素战技或元素爆发', 'effect': '依次获得忠忱之风、叛弃之风、丰获之风中的下一种',
     'implementation': 'gi_simulator.equipment.weapons.beyond_the_chrysalis.mechanics:advance_sequence'},
    {'id': 'weapon:beyondthechrysalis.devotion', 'name': DEVOTION_NAME, 'phase': 'collect',
     'condition': '处于忠忱之风（10 秒）', 'effect': '装备者暴击伤害按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.beyond_the_chrysalis.mechanics:collect_passive_buffs'},
    {'id': 'weapon:beyondthechrysalis.defiance', 'name': DEFIANCE_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '处于叛弃之风（10 秒）', 'effect': '装备者造成的星扩散反应伤害按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.beyond_the_chrysalis.mechanics:stellar_swirl_modifiers'},
    {'id': 'weapon:beyondthechrysalis.plenty', 'name': PLENTY_NAME, 'phase': 'cast',
     'condition': '轮到丰获之风且不在 4 秒限频中', 'effect': '为装备者恢复元素能量（未恢复时顺序照常推进，gcsim 同）',
     'implementation': 'gi_simulator.equipment.weapons.beyond_the_chrysalis.mechanics:advance_sequence'},
    {'id': 'weapon:beyondthechrysalis.reset', 'name': '退场重置', 'phase': 'switch',
     'condition': '装备者退场', 'effect': '移除上述效果并重置顺序（含能量限频，gcsim 同）',
     'implementation': 'gi_simulator.equipment.weapons.beyond_the_chrysalis.mechanics:reset_on_leave'},
    {'id': 'weapon:beyondthechrysalis.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '忠忱之风、叛弃之风十秒或能量限频结束', 'effect': '清除对应效果',
     'implementation': 'gi_simulator.equipment.weapons.beyond_the_chrysalis.mechanics:expire_chrysalis'},
)
