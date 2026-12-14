"""银釭：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:silverlight'
KEY = 'silverlight'
IDENTITY = 11438

PARAMETER_SEMANTICS = ('elemental_mastery_per_stack',)
PASSIVE_NAME = '翦霞照水'

MAX_STACKS = 2
STACK_DURATION = 12
# 本地文本未写叠层冷却，按 gcsim（stackGainICDKey = 0.2*60）实现 0.2 秒限频
STACK_INTERVAL = 0.2
STACK_PREFIX = f'{KEY}.stack'
STACK_ICD_KEY = f'{KEY}.stack_icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.stack',
        'name': PASSIVE_NAME,
        'phase': 'on_cast',
        'condition': f'装备者在场施放元素战技（后续动作不触发），{STACK_INTERVAL} 秒限频',
        'effect': f'获得 1 层持续 {STACK_DURATION} 秒的元素精通提升（至多 {MAX_STACKS} 层，每层独立计时，满层覆盖最早一层）',
        'implementation': 'gi_simulator.equipment.weapons.silverlight.mechanics:gain_stack',
    },
)
