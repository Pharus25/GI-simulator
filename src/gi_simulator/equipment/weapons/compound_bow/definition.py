"""钢轮弓：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:compoundbow'
KEY = 'compoundbow'
IDENTITY = 15407

PASSIVE_NAME = '注能之矢'
# 上游 r1～r5 values：r1 为 4%（每层攻击力提升，百分点）、1.2%（每层普通攻击速度提升，百分点）。
PARAMETER_SEMANTICS = ('attack_percent_per_stack', 'normal_attack_speed_per_stack')
MAX_STACKS = 4
BUFF_DURATION = 6
ICD_SECONDS = 0.3
STACKS_KEY = 'compoundbow.stacks'
ICD_KEY = 'compoundbow.icd'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'max_stacks': MAX_STACKS,
        'duration': BUFF_DURATION,
        'cooldown': ICD_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / collect / attack_speed',
        'condition': '装备者在前台，普通攻击或重击命中，0.3 秒一次',
        'effect': '叠加一层（至多 4 层，共用 6 秒并在每次触发时刷新），每层提高 4%/5%/6%/7%/8% 攻击力与 1.2%/1.5%/1.8%/2.1%/2.4% 普通攻击速度',
        'implementation': 'gi_simulator.equipment.weapons.compound_bow.mechanics:gain_stack',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '6 秒内未再次叠加，或 0.3 秒限频结束',
        'effect': '清空层数或恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.compound_bow.mechanics:expire_in_place',
    },
)
