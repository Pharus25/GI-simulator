"""若水：身份、参数语义与机制索引。"""
SOURCE = 'weapon:aquasimulacra'
KEY = 'aquasimulacra'
IDENTITY = 15508

# 上游 r1～r5 values 的顺序（百分点）：r1 为 16% / 20%。
PARAMETER_SEMANTICS = ('hp_percent', 'damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:aquasimulacra.hp',
        'name': '生命值提升',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '按精炼提高装备者生命值',
        'implementation': 'gi_simulator.equipment.weapons.aqua_simulacra.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:aquasimulacra.damage',
        'name': '周围存在敌人时增伤',
        'phase': 'collect',
        'condition': '周围存在敌人（单目标模拟视为始终满足），前台或后台均生效',
        'effect': '装备者造成的伤害按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.aqua_simulacra.mechanics:collect_passive_buffs',
    },
)
