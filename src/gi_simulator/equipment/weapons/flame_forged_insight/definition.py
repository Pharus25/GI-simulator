"""拾慧铸熔：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:flameforgedinsight'
KEY = 'flameforgedinsight'
IDENTITY = 12432
PASSIVE_NAME = '盛放的思绪'

# 上游 r1～r5 values：恢复 12～24 点元素能量，元素精通提升 60～120 点。
PARAMETER_SEMANTICS = ('energy_restore', 'elemental_mastery')
BUFF_DURATION = 15
ICD_DURATION = 15
BUFF_KEY = 'flameforgedinsight.buff'
ICD_KEY = 'flameforgedinsight.icd'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
        'icd': ICD_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'condition': '装备者在敌人身上触发感电、月感电、绽放、月绽放、结晶或月结晶反应，且 15 秒限频就绪（后台也可触发）',
        'effect': '恢复 12/15/18/21/24 点元素能量（固定值），元素精通提升 60/75/90/105/120 点，持续 15 秒；每 15 秒至多触发一次',
        'implementation': 'gi_simulator.equipment.weapons.flame_forged_insight.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '15 秒持续时间或 15 秒触发冷却结束',
        'effect': '元素精通加成失效或触发冷却重置',
        'implementation': 'gi_simulator.equipment.weapons.flame_forged_insight.mechanics:expire_in_place',
    },
)
