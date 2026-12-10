"""猎人之径：身份、参数语义与机制索引。"""
SOURCE = 'weapon:hunterspath'
KEY = 'hunterspath'
IDENTITY = 15511
PASSIVE_NAME = '兽径的终点'
HUNT_NAME = '无休止的狩猎'
HUNT_CHARGES = 12
HUNT_DURATION = 10
HUNT_COOLDOWN = 12
HUNT_KEY = f'{KEY}.hunt'
ICD_KEY = f'{KEY}.icd'

# 上游 r1～r5 values（百分点）：r1 为 12% / 160%。
PARAMETER_SEMANTICS = ('all_elemental_damage_bonus', 'charged_flat_from_em')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.hunters_path.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.elemental_bonus',
        'name': f'{PASSIVE_NAME}·全元素伤害加成',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '所有元素伤害加成按精炼提高',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.hunt',
        'name': HUNT_NAME,
        'phase': 'hit',
        'condition': '重击命中敌人且不在十二秒冷却中',
        'effect': '获得持续 10 秒或生效 12 次的无休止的狩猎（触发当次不计入，每 12 秒至多一次）',
        'implementation': f'{_MECHANICS}:trigger_hunt',
    },
    {
        'id': f'{SOURCE}.charged_damage',
        'name': f'{HUNT_NAME}·重击基础伤害',
        'phase': 'hit',
        'condition': '持有无休止的狩猎时重击命中敌人',
        'effect': '按命中时装备者元素精通的精炼比例提高本次重击基础伤害值，并消耗 1 次',
        'implementation': f'{_MECHANICS}:charged_attack_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '无休止的狩猎与冷却到期',
        'phase': 'expiry',
        'condition': '十秒持续时间或十二秒冷却结束',
        'effect': '移除剩余次数或恢复可再次触发',
        'implementation': f'{_MECHANICS}:expire_hunters_path',
    },
)
