"""缀花之翎：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:flowerwreathedfeathers'
KEY = 'flowerwreathedfeathers'
IDENTITY = 15430
PASSIVE_NAME = '未至的花序'

# 上游 r1～r5 values：重击伤害提升 6%～12%/层（百分点）。
# 滑翔消耗的体力降低 15% 不模拟。
PARAMETER_SEMANTICS = ('charged_damage_bonus',)
MAX_STACKS = 6
ICD_FRAMES = 30
ICD_SECONDS = ICD_FRAMES / 60
LEAVE_SECONDS = 10
LEAVE_FRAMES = LEAVE_SECONDS * 60
ICD_KEY = 'flowerwreathedfeathers.icd'
LEAVE_KEY = 'flowerwreathedfeathers.leave'
AIM_END_KEY = 'flowerwreathedfeathers.aim_end'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'max_stacks': MAX_STACKS,
        'interval_frames': ICD_FRAMES,
        'leave_duration': LEAVE_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.aim_stack',
        'name': PASSIVE_NAME,
        'phase': 'on_cast / collect',
        'snapshot': 'live',
        'condition': '装备者在场开始瞄准射击（排除达达利亚近战形态重击），且 30 帧触发间隔未生效',
        'effect': '进入 30 帧间隔、重置离开瞄准计时，并使重击伤害提升层数 +1（至多 6 层），每层使重击伤害提升 6%/7.5%/9%/10.5%/12%（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.flower_wreathed_feathers.mechanics:on_cast_action',
    },
    {
        'id': f'{SOURCE}.leave_aim',
        'name': f'{PASSIVE_NAME}·离开瞄准',
        'phase': 'on_cast / battle / expiry',
        'condition': '装备者从瞄准状态转为非瞄准动作、瞄准动画自然结束或切人离开，且 10 秒后仍未处于在场瞄准状态',
        'effect': '移除已叠加的重击增伤层数',
        'implementation': 'gi_simulator.equipment.weapons.flower_wreathed_feathers.mechanics:expire_in_place',
    },
)
