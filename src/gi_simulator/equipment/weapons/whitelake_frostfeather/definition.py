"""白湖冬羽：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:whitelakefrostfeather'
KEY = 'whitelakefrostfeather'
IDENTITY = 11520

PASSIVE_NAME = '雪鹄的终幕舞'
STACK_NAME = '湖色的哀告'

MAX_STACKS = 3
STACK_DURATION = 8
STACK_INTERVAL = 0.1
ENERGY_INTERVAL = 3.5
# 本地描述「持有 3 层时…且触发星烁反应或造成星烁反应伤害时，还会使装备者恢复 N 点元素能量」要求持有 3 层；
# gcsim（whitelakefrostfeather.go）不检查层数，此处按本地描述实现持有 3 层时才回能。
ENERGY_REQUIRES_MAX_STACKS = True

STACK_PREFIX = 'whitelakefrostfeather.stack'
STACK_ICD_KEY = 'whitelakefrostfeather.stack_icd'
ENERGY_ICD_KEY = 'whitelakefrostfeather.energy_icd'

# 上游 r1～r5 values 的顺序：攻击力提升% / 星烁反应暴击伤害提升% / 恢复元素能量
PARAMETER_SEMANTICS = ('attack_percent', 'stellar_crit_damage', 'energy_refund')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.stack',
        'name': STACK_NAME,
        'phase': 'hit',
        'condition': '装备者的元素战技命中敌人（后台也可触发，每 0.1 秒至多一次）',
        'effect': '获得 1 层「湖色的哀告」（攻击力提升，持续 8 秒，至多 3 层，各层独立计时，满层替换最早一层）',
        'implementation': 'gi_simulator.equipment.weapons.whitelake_frostfeather.mechanics:gain_stack',
    },
    {
        'id': f'{SOURCE}.stellar_crit_damage',
        'name': f'{PASSIVE_NAME}·星烁暴伤',
        'phase': 'buffs',
        'condition': '持有 3 层「湖色的哀告」',
        'effect': '装备者造成的星烁反应伤害（星超导、星扩散及直接星烁伤害）暴击伤害提升',
        'implementation': 'gi_simulator.equipment.weapons.whitelake_frostfeather.mechanics:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.energy',
        'name': f'{PASSIVE_NAME}·回能',
        'phase': 'event',
        'condition': '持有 3 层「湖色的哀告」，且装备者触发星烁反应或造成星烁反应伤害（每 3.5 秒至多一次）',
        'effect': '为装备者恢复元素能量',
        'implementation': 'gi_simulator.equipment.weapons.whitelake_frostfeather.mechanics:refund_energy',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '某一层的 8 秒、叠层 0.1 秒间隔或回能 3.5 秒间隔结束',
        'effect': '移除该层（不足 3 层时星烁暴伤与回能随之失效）或恢复可触发',
        'implementation': 'gi_simulator.equipment.weapons.whitelake_frostfeather.mechanics:expire_whitelake',
    },
)
