"""息灾：身份、参数语义与机制索引。"""
SOURCE = 'weapon:calamityqueller'
KEY = 'calamityqueller'
IDENTITY = 13507

# 上游 r1～r5 values 的顺序（百分点）：r1 为 12% / 3.2%。
PARAMETER_SEMANTICS = ('elemental_damage_bonus', 'attack_per_stack')

CONSUMMATION_NAME = '圆顿'
CONSUMMATION_DURATION = 20
STACK_INTERVAL = 1  # 每 1 秒提升一层
MAX_STACKS = 6
OFF_FIELD_MULTIPLIER = 2


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:calamityqueller.elemental_bonus',
        'name': '所有元素伤害加成',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '按精炼获得所有元素伤害加成（不含物理）',
        'implementation': 'gi_simulator.equipment.weapons.calamity_queller.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:calamityqueller.consummation',
        'name': '圆顿',
        'phase': 'cast',
        'condition': '装备者施放元素战技（追击动作除外）',
        'effect': '获得或刷新二十秒圆顿，已有层数保留',
        'implementation': 'gi_simulator.equipment.weapons.calamity_queller.mechanics:activate_consummation',
    },
    {
        'id': 'weapon:calamityqueller.stacks',
        'name': '圆顿叠层',
        'phase': 'battle / explicit',
        'condition': '圆顿存在期间每经过一秒（显式接口由调用方推进）',
        'effect': '攻击力提升叠加一层，至多六层',
        'implementation': 'gi_simulator.equipment.weapons.calamity_queller.mechanics:advance_calamity',
    },
    {
        'id': 'weapon:calamityqueller.attack',
        'name': '圆顿攻击力',
        'phase': 'collect',
        'condition': '圆顿存在',
        'effect': '攻击力按层数提升；装备者处于后台时翻倍',
        'implementation': 'gi_simulator.equipment.weapons.calamity_queller.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:calamityqueller.expiry',
        'name': '圆顿结束',
        'phase': 'expiry',
        'condition': '持续时间结束',
        'effect': '移除圆顿与全部层数',
        'implementation': 'gi_simulator.equipment.weapons.calamity_queller.mechanics:expire_calamity',
    },
)
