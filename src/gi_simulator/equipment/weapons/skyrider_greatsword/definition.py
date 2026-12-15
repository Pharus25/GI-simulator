"""飞天大御剑：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:skyridergreatsword'
KEY = 'skyridergreatsword'
IDENTITY = 12306
PASSIVE_NAME = '勇气'

# 上游 r1～r5 values：r1 为 6%（每层攻击力提升，百分点）。
# 6 秒持续、至多 4 层与 0.5 秒限频写在描述文本中，不在 values 里，由 validation.py 模板校验。
# gcsim 的限频与持续时间使用 AddStatus(..., true) / NewBaseWithHitlag（含卡肉延长），本项目不模拟卡肉。
PARAMETER_SEMANTICS = ('attack_percent_per_stack',)

DURATION = 6
ICD_SECONDS = 0.5
DURATION_FRAMES = DURATION * 60
ICD_FRAMES = int(ICD_SECONDS * 60)
MAX_STACKS = 4

STACKS_KEY = 'skyridergreatsword.stacks'
ICD_KEY = 'skyridergreatsword.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / collect',
        'condition': '装备者在场时，普通攻击或重击命中敌人，每 0.5 秒至多触发一次',
        'effect': '叠加一层（至多 4 层，共用 6 秒并在每次触发时刷新），每层提高 6%/7%/8%/9%/10% 攻击力',
        'implementation': 'gi_simulator.equipment.weapons.skyrider_greatsword.mechanics:gain_stack',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果或限频结束',
        'phase': 'expiry',
        'condition': '6 秒持续时间或 0.5 秒限频结束',
        'effect': '清空层数或恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.skyrider_greatsword.mechanics:expire_skyrider_greatsword',
    },
)
