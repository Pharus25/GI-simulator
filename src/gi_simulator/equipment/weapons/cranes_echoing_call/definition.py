"""鹤鸣余音：身份、参数语义与机制索引。"""
SOURCE = 'weapon:cranesechoingcall'
KEY = 'cranesechoingcall'
IDENTITY = 14515

BUFF_NAME = '云笈降真要诀'
BUFF_DURATION = 20
ENERGY_ICD = 0.7

BUFF_KEY = f'{KEY}.plunge_buff'
ENERGY_ICD_KEY = f'{KEY}.energy_icd'

# 上游 r1～r5 values：全队下落攻击伤害提升、装备者恢复元素能量
PARAMETER_SEMANTICS = ('plunge_damage_bonus', 'energy_restore')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.cranes_echoing_call.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.plunge_buff',
        'name': BUFF_NAME,
        'phase': 'buffs',
        'snapshot': 'live',
        'condition': '装备者下落攻击命中敌人后 20 秒内，作用于队伍中所有角色（命中时实时读取）',
        'effect': '提高全队下落攻击造成的伤害',
        'implementation': f'{_MODULE}:party_plunge_buffs',
    },
    {
        'id': f'{SOURCE}.on_damage',
        'name': f'{BUFF_NAME}·命中触发',
        'phase': 'on_party_damage',
        'condition': '队伍中任意角色的下落攻击命中敌人（装备者自身命中另开启/刷新 20 秒全队增伤；回能每 0.7 秒至多一次，后台亦可）',
        'effect': '装备者命中时开启全队下落增伤；任意队员命中时为装备者恢复元素能量',
        'implementation': f'{_MODULE}:observe_plunge_damage',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{BUFF_NAME}·到期与冷却',
        'phase': 'expiry',
        'condition': '20 秒全队下落增伤结束或 0.7 秒回能间隔结束',
        'effect': '移除全队下落增伤或恢复回能触发资格',
        'implementation': f'{_MODULE}:expire_cranes_echoing_call',
    },
)
