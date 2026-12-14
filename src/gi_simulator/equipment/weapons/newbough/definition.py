"""新枝：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:newbough'
KEY = 'newbough'
IDENTITY = 11437
PASSIVE_NAME = '叶脉蔓生'
BUFF_NAME = '蓊郁'

SKILL_DURATION = 12
BUFF_DURATION = 6
ICD_DURATION = 1
MAX_STACKS = 3

SKILL_WINDOW_KEY = 'newbough.skill'
BUFF_WINDOW_KEY = 'newbough.verdant'
ICD_KEY = 'newbough.icd'

# 上游 r1～r5 values 的顺序：常态攻击力% / 常态元素精通 / 辉映攻击力% / 辉映星烁反应伤害提升%
PARAMETER_SEMANTICS = ('attack_percent', 'elemental_mastery', 'radiance_attack_percent', 'stellar_damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.cast',
        'name': f'{PASSIVE_NAME}·战技窗口',
        'phase': 'cast',
        'condition': '装备者在场施放元素战技',
        'effect': '开启或刷新 12 秒元素战技窗口',
        'implementation': 'gi_simulator.equipment.weapons.newbough.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.verdant',
        'name': BUFF_NAME,
        'phase': 'hit / party_buffs',
        'condition': '元素战技窗口内，装备者的攻击命中敌人（含后台、反应伤害与直接星烁伤害，同 gcsim OnEnemyHit；每 1 秒至多触发一次）',
        'effect': '获得 1 层「蓊郁」（至多 3 层，共用 6 秒并刷新）；常态每层提升攻击力与元素精通，'
                  '处于「辉映·星烁」时改为更高攻击力且无元素精通',
        'implementation': 'gi_simulator.equipment.weapons.newbough.mechanics:on_enemy_hit',
    },
    {
        'id': f'{SOURCE}.stellar',
        'name': f'{BUFF_NAME}·星烁增伤',
        'phase': 'party_buffs',
        'condition': '装备者处于「辉映·星烁」且持有「蓊郁」层数',
        'effect': '每层提升装备者造成的星烁反应伤害（星超导、星扩散及直接星烁伤害）',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.newbough.mechanics:collect_buffs',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '12 秒战技窗口、6 秒「蓊郁」持续时间或 1 秒触发间隔结束',
        'effect': '关闭战技窗口、清空「蓊郁」层数或恢复可触发',
        'implementation': 'gi_simulator.equipment.weapons.newbough.mechanics:expire_newbough',
    },
)
