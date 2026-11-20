"""流浪乐章：身份、参数语义与机制索引。"""
SOURCE = 'weapon:thewidsith'
KEY = 'thewidsith'
IDENTITY = 14402

# 上游 r1～r5 values：r1 为 60% / 48% / 240（攻击力、全元素伤害百分点，元素精通点数）。
PARAMETER_SEMANTICS = ('recitative_attack', 'aria_elemental_bonus', 'interlude_mastery')

THEMES = ('recitative', 'aria', 'interlude')
THEME_NAMES = {'recitative': '宣叙调', 'aria': '咏叹调', 'interlude': '间奏曲'}
THEME_DURATION = 10
COOLDOWN = 30
THEME_KEY = 'widsith.theme'
COOLDOWN_KEY = 'widsith.cooldown'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:thewidsith.debut', 'name': '登场主题曲', 'phase': 'switch',
     'condition': '装备者切人登场且不在三十秒冷却中（按帧战斗用战斗随机数等概率选择；显式接口由调用方指定）',
     'effect': '十秒内获得宣叙调（攻击力）、咏叹调（全元素伤害）或间奏曲（元素精通）之一',
     'implementation': 'gi_simulator.equipment.weapons.the_widsith.mechanics:debut'},
    {'id': 'weapon:thewidsith.theme', 'name': '主题曲效果', 'phase': 'collect',
     'condition': '主题曲生效中', 'effect': '按主题曲与精炼提供属性',
     'implementation': 'gi_simulator.equipment.weapons.the_widsith.mechanics:collect_passive_buffs'},
    {'id': 'weapon:thewidsith.expiry', 'name': '主题曲与冷却结束', 'phase': 'expiry',
     'condition': '十秒或三十秒结束', 'effect': '清除主题曲或恢复可触发',
     'implementation': 'gi_simulator.equipment.weapons.the_widsith.mechanics:expire_widsith'},
)
