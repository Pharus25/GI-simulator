"""焚曜千阳：身份、参数语义与机制索引。"""
SOURCE = 'weapon:athousandblazingsuns'
KEY = 'athousandblazingsuns'
IDENTITY = 12514

# 上游 r1～r5 values（百分点）：r1 为 20%（暴击伤害）/ 28%（攻击力）。
PARAMETER_SEMANTICS = ('crit_damage', 'attack_percent')
DURATION = 6
INTERVAL = 10
EXTEND = 2
EXTEND_INTERVAL = 1
MAX_EXTENSIONS = 3
NIGHTSOUL_MULTIPLIER = 1.75


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:athousandblazingsuns.brilliance', 'name': '焚光', 'phase': 'on_cast / buffs',
     'condition': '装备者在场施放元素战技或元素爆发（10 秒一次）', 'effect': '暴击伤害与攻击力提升 6 秒；夜魂加持期间效果提高 75%',
     'implementation': 'gi_simulator.equipment.weapons.thousand_blazing_suns.mechanics:start'},
    {'id': 'weapon:athousandblazingsuns.extend', 'name': '焚光·延长', 'phase': 'on_hit',
     'condition': '焚光期间普通攻击或重击造成元素伤害（1 秒一次）', 'effect': '持续时间延长 2 秒，至多延长 3 次',
     'implementation': 'gi_simulator.equipment.weapons.thousand_blazing_suns.mechanics:extend'},
)
