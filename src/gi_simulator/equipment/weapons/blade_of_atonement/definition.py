"""救赎之斩：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:bladeofatonement'
KEY = 'bladeofatonement'
IDENTITY = 12436
PASSIVE_NAME = '罪责的悔赎'

# 上游 r1～r5 values：元素精通提升 64～128 点；攻击力提升 16%～32%（百分点）。
PARAMETER_SEMANTICS = ('elemental_mastery', 'attack_percent')
BUFF_DURATION = 12
EM_KEY = 'bladeofatonement.em'
ATK_KEY = 'bladeofatonement.atk'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction_em',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'condition': '装备者触发任意元素反应（含草原核上的反应与星烁反应，不含持续燃烧跳伤；后台也可触发）',
        'effect': '12 秒内元素精通提升 64/80/96/112/128 点，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.blade_of_atonement.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.stellar_atk',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'condition': '装备者触发星烁反应（星超导、星扩散；不含直接星烁伤害；后台也可触发）',
        'effect': '12 秒内攻击力提升 16%/20%/24%/28%/32%，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.blade_of_atonement.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '对应的元素精通或攻击力加成失效',
        'implementation': 'gi_simulator.equipment.weapons.blade_of_atonement.mechanics:expire_in_place',
    },
)
