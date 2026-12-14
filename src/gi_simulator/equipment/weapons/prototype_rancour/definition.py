"""试作斩岩：身份、参数语义与机制索引。"""
SOURCE = 'weapon:prototyperancour'
KEY = 'prototyperancour'
IDENTITY = 11406

# 上游 r1～r5 values：r1 为 4%（每层攻击力与防御力提升，百分点）。
PARAMETER_SEMANTICS = ('stat_bonus_per_stack',)
DURATION = 6
INTERVAL = 0.3
MAX_STACKS = 4


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:prototyperancour.stacks',
        'name': '碎石',
        'phase': 'on_hit / collect',
        'condition': '装备者在前台，普通攻击或重击命中，0.3 秒一次',
        'effect': '叠加一层（至多 4 层，共用 6 秒并在每次触发时刷新），每层提高 4%/5%/6%/7%/8% 攻击力与防御力',
        'implementation': 'gi_simulator.equipment.weapons.prototype_rancour.mechanics:gain_stack',
    },
    {
        'id': 'weapon:prototyperancour.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '6 秒内未再次叠加，或 0.3 秒限频结束',
        'effect': '移除层数或恢复可触发',
        'implementation': 'gi_simulator.equipment.weapons.prototype_rancour.mechanics:expire_in_place',
    },
)
