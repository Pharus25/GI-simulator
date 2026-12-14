"""试作斩岩与白影剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:prototyperancour'
KEY = 'prototyperancour'
IDENTITY = 11406

# 上游 r1～r5 values：试作斩岩 r1 为 4%，白影剑 r1 为 6%（每层攻击力与防御力提升，百分点）。
PARAMETER_SEMANTICS = ('stat_bonus_per_stack',)
DURATION = 6
MAX_STACKS = 4

PASSIVE_NAMES = {
    'prototyperancour': '碎石',
    'whiteblind': '注能之锋',
}
INTERVALS = {
    'prototyperancour': 0.3,
    'whiteblind': 0.5,
}


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


def mechanisms_for(key, bonus_text):
    """同结构的试作斩岩 / 白影剑各自的机制索引。"""
    name, interval = PASSIVE_NAMES[key], INTERVALS[key]
    return (
        {
            'id': f'weapon:{key}.stacks',
            'name': name,
            'phase': 'on_hit / collect',
            'condition': f'装备者在前台，普通攻击或重击命中，{interval} 秒一次',
            'effect': f'叠加一层（至多 4 层，共用 6 秒并在每次触发时刷新），每层提高 {bonus_text} 攻击力与防御力',
            'implementation': 'gi_simulator.equipment.weapons.prototype_rancour.mechanics:gain_stack',
        },
        {
            'id': f'weapon:{key}.expiry',
            'name': '效果结束',
            'phase': 'expiry',
            'condition': f'6 秒内未再次叠加，或 {interval} 秒限频结束',
            'effect': '移除层数或恢复可触发',
            'implementation': 'gi_simulator.equipment.weapons.prototype_rancour.mechanics:expire_in_place',
        },
    )


MECHANISMS = mechanisms_for(KEY, '4%/5%/6%/7%/8%')
WHITEBLIND_MECHANISMS = mechanisms_for('whiteblind', '6%/7.5%/9%/10.5%/12%')
