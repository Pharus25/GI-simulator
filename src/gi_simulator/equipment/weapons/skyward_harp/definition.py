"""天空之翼：身份、参数语义与机制索引。"""
SOURCE = 'weapon:skywardharp'
KEY = 'skywardharp'
IDENTITY = 15501
PASSIVE_NAME = '回响长天的诗歌'
PROC_MULTIPLIER = 125.0
ICD_KEY = f'{KEY}.icd'

# 上游 r1～r5 values（百分点与秒）：r1 为 20% / 60% / 4。
PARAMETER_SEMANTICS = ('crit_damage', 'proc_chance', 'cooldown_seconds')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.skyward_harp.mechanics'
_BATTLE = 'gi_simulator.equipment.weapons.skyward_harp.battle'
MECHANISMS = (
    {
        'id': f'{SOURCE}.crit_damage',
        'name': f'{PASSIVE_NAME}·暴击伤害',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '暴击伤害按精炼提升',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.proc',
        'name': f'{PASSIVE_NAME}·物理伤害',
        'phase': 'battle',
        'condition': '装备者在场时攻击命中敌人，按精炼概率触发，冷却按精炼 4～2 秒',
        'effect': '一帧后在小范围内造成 125% 攻击力的物理伤害',
        'implementation': f'{_BATTLE}:resolved',
    },
)
