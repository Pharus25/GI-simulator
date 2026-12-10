"""和璞鸢：身份、参数语义与机制索引。"""
SOURCE = 'weapon:primordialjadewingedspear'
KEY = 'primordialjadewingedspear'
IDENTITY = 13505
PASSIVE_NAME = '昭理的鸢之枪'
MAX_STACKS = 7
STACK_DURATION = 6
STACK_INTERVAL = 0.3
STACKS_KEY = f'{KEY}.stacks'
ICD_KEY = f'{KEY}.icd'

PARAMETER_SEMANTICS = ('attack_per_stack', 'max_stack_damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.primordial_jade_winged_spear.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'hit',
        'condition': '装备者在场时自己的攻击命中敌人（每 0.3 秒至多一次）',
        'effect': '攻击力每层按精炼提升，至多 7 层，共用 6 秒持续时间并刷新；满层时伤害提升',
        'implementation': f'{_MODULE}:gain_stack',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '叠层结束',
        'phase': 'expiry',
        'condition': '6 秒持续时间或 0.3 秒叠层间隔结束',
        'effect': '清除层数或恢复可叠层',
        'implementation': f'{_MODULE}:expire_primordial_jade_winged_spear',
    },
)
