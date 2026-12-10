"""纺夜天镜：身份、参数语义与机制索引。"""
SOURCE = 'weapon:nightweaverslookingglass'
KEY = 'nightweaverslookingglass'
IDENTITY = 14520

# 上游 r1～r5 values 的顺序：r1 为 60（终北圣言精通）/ 60（朔月诗篇精通）/ 120%（绽放）/ 80%（超绽放、烈绽放）/
# 40%（月绽放），后三项为百分点。
PARAMETER_SEMANTICS = ('prayer_mastery', 'verse_mastery', 'bloom_bonus', 'hyperbloom_bonus', 'lunar_bloom_bonus')

PRAYER_NAME = '终北圣言'
VERSE_NAME = '朔月诗篇'
PRAYER_DURATION = 4.5
VERSE_DURATION = 10


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:nightweaverslookingglass.prayer', 'name': PRAYER_NAME, 'phase': 'on_hit / collect',
     'condition': '装备者的元素战技造成水元素或草元素伤害（后台也可触发）', 'effect': '元素精通按精炼提升，持续 4.5 秒',
     'implementation': 'gi_simulator.equipment.weapons.nightweavers_looking_glass.mechanics:on_skill_hit'},
    {'id': 'weapon:nightweaverslookingglass.verse', 'name': VERSE_NAME, 'phase': 'event / collect',
     'condition': '队伍角色触发月绽放反应', 'effect': '元素精通按精炼提升，持续 10 秒',
     'implementation': 'gi_simulator.equipment.weapons.nightweavers_looking_glass.mechanics:on_lunar_bloom'},
    {'id': 'weapon:nightweaverslookingglass.bloom', 'name': '绽放类反应增伤', 'phase': 'prepare_reaction_damage',
     'condition': '终北圣言与朔月诗篇同时存在', 'effect': '队伍的绽放、超绽放 / 烈绽放、月绽放伤害按精炼提升（不叠加）',
     'implementation': 'gi_simulator.equipment.weapons.nightweavers_looking_glass.mechanics:bloom_modifiers'},
    {'id': 'weapon:nightweaverslookingglass.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '终北圣言或朔月诗篇时间结束', 'effect': '移除对应效果',
     'implementation': 'gi_simulator.equipment.weapons.nightweavers_looking_glass.mechanics:expire_nightweavers'},
)
