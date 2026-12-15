"""匣里日月：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:solarpearl'
KEY = 'solarpearl'
IDENTITY = 14405

PASSIVE_NAME = '日月辉'
# 上游 r1～r5 values：r1 为 20%（战技与爆发增伤，百分点）、20%（普通攻击增伤，百分点）。
PARAMETER_SEMANTICS = ('skill_burst_damage_bonus', 'normal_damage_bonus')
BUFF_SECONDS = 6
BUFF_FRAMES = BUFF_SECONDS * 60
SKILL_BURST_BUFF_KEY = 'solarpearl.skill_burst_dmg'
NORMAL_BUFF_KEY = 'solarpearl.normal_dmg'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_burst_dmg',
        'name': f'{PASSIVE_NAME}·元素战技与元素爆发增伤',
        'phase': 'on_hit / collect',
        'snapshot': 'live',
        'condition': '装备者在前台以普通攻击命中敌人（不含反应伤害）',
        'effect': '6 秒内元素战技与元素爆发造成的伤害提高 20%/25%/30%/35%/40%，再次触发刷新持续时间（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.solar_pearl.mechanics:on_weapon_hit',
    },
    {
        'id': f'{SOURCE}.normal_dmg',
        'name': f'{PASSIVE_NAME}·普通攻击增伤',
        'phase': 'on_hit / collect',
        'snapshot': 'live',
        'condition': '装备者在前台以元素战技（含点按与长按）或元素爆发命中敌人（不含反应伤害）',
        'effect': '6 秒内普通攻击造成的伤害提高 20%/25%/30%/35%/40%，再次触发刷新持续时间（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.solar_pearl.mechanics:on_weapon_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '增益到期',
        'phase': 'expiry',
        'condition': '6 秒（360 帧）持续时间结束（到期帧仍生效，下一帧失效）',
        'effect': '清除对应的伤害加成',
        'implementation': 'gi_simulator.equipment.weapons.solar_pearl.mechanics:expire_in_place',
    },
)
