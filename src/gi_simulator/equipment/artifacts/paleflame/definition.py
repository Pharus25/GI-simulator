"""苍白之火：身份、件数规则与机制索引。"""
SOURCE = 'artifact:paleflame'
KEY = 'paleflame'
IDENTITY = 15018

EFFECT_2PC = "造成的物理伤害提高25%。"
EFFECT_4PC = "元素战技命中敌人后，攻击力提升9%。该效果持续7秒，至多叠加2层，每0.3秒至多触发一次。叠满2层时，2件套的效果提升100%。"

PHYSICAL_BONUS = 25
STACK_ATTACK = 9
MAX_STACKS = 2
STACK_DURATION = 7
INTERVAL = 0.3

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_damage_bonus': {'none': PHYSICAL_BONUS}}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'attack_percent': STACK_ATTACK * MAX_STACKS,
                                       'elemental_damage_bonus': {'none': PHYSICAL_BONUS}}, 'damage_types': [],
                'condition': '装备者在场时自己的元素战技命中敌人叠一层（0.3 秒一次，至多 2 层，共用 7 秒持续时间，'
                             '刷新时重置）：每层攻击力 +9%，满 2 层时物理伤害再 +25%。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.paleflame'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '物理伤害加成 +25%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.stacks', 'name': '战技命中叠层', 'phase': 'hit',
     'condition': '至少装备4件，装备者在场时自己的元素战技命中敌人，0.3 秒一次',
     'effect': '叠加一层（至多 2 层），持续时间刷新为 7 秒；层数到期时全部清除（gcsim 同）',
     'implementation': f'{_IMPL}.mechanics:gain_stack'},
    {'id': f'{SOURCE}.bonus', 'name': '层数增益', 'phase': 'collect', 'condition': '至少装备4件，层数大于 0',
     'effect': '每层攻击力 +9%；满 2 层时二件套效果提升 100%（物理伤害再 +25%）',
     'implementation': f'{_IMPL}.mechanics:collect_buffs'},
)
