"""暗巷闪光：身份、参数语义与机制索引。"""
SOURCE = 'weapon:thealleyflash'
KEY = 'thealleyflash'
IDENTITY = 11410
PASSIVE_NAME = '街巷游侠'

# 上游 r1～r5 values（百分点）：r1 为 12%。
PARAMETER_SEMANTICS = ('damage_bonus',)

LOCKOUT_DURATION = 5
LOCKOUT_KEY = 'thealleyflash.lockout'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:thealleyflash.damage_bonus',
        'name': PASSIVE_NAME,
        'phase': 'buffs',
        'condition': '装备者未处于受击失效期',
        'effect': '造成的伤害按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.the_alley_flash.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:thealleyflash.lockout',
        'name': f'{PASSIVE_NAME}·失效',
        'phase': 'health',
        'condition': '装备者受到伤害（动作带 incoming_damage，扣除护盾后仍扣血；自身扣血不算）',
        'effect': '伤害提升效果失效 5 秒，失效期间再次受伤则刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.the_alley_flash.mechanics:observe_damage_taken',
    },
    {
        'id': 'weapon:thealleyflash.expiry',
        'name': '失效结束',
        'phase': 'expiry',
        'condition': '5 秒失效时间结束',
        'effect': '恢复伤害提升效果',
        'implementation': 'gi_simulator.equipment.weapons.the_alley_flash.mechanics:expire_the_alley_flash',
    },
)
