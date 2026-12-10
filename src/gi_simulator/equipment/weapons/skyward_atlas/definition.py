"""天空之卷：身份、参数语义与机制索引。"""
SOURCE = 'weapon:skywardatlas'
KEY = 'skywardatlas'
IDENTITY = 14501
PASSIVE_NAME = '浮游四方的灵云'
PROC_CHANCE = 0.5
CLOUD_DURATION_SECONDS = 15
COOLDOWN_SECONDS = 30
CLOUD_TICKS = 6
CLOUD_INTERVAL_FRAMES = 147  # gcsim skyward.go: 触发后每 147 帧发射一次，共 6 次
CLOUD_TRAVEL_FRAMES = 10     # gcsim skyward.go: 默认弹道飞行 10 帧
ICD_KEY = f'{KEY}.icd'

# 上游 r1～r5 values（百分点）：全元素伤害加成、灵云攻击力倍率（r1 为 12% / 160%）。
PARAMETER_SEMANTICS = ('elemental_damage_bonus', 'cloud_multiplier')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.skyward_atlas.mechanics'
_BATTLE = 'gi_simulator.equipment.weapons.skyward_atlas.battle'
MECHANISMS = (
    {
        'id': f'{SOURCE}.elemental_damage',
        'name': f'{PASSIVE_NAME}·元素伤害加成',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '全元素伤害加成按精炼提升',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.cloud',
        'name': f'{PASSIVE_NAME}·高天流云',
        'phase': 'battle',
        'condition': '装备者在场时普通攻击命中，50% 概率触发，冷却 30 秒',
        'effect': '锁定触发时面板，在 15 秒内每 147 帧发射一次并经 10 帧命中（共 6 次），造成按精炼提升攻击力的物理伤害',
        'implementation': f'{_BATTLE}:resolved',
    },
)
