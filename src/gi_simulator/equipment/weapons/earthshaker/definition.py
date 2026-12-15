"""撼地者：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:earthshaker'
KEY = 'earthshaker'
IDENTITY = 12431
PASSIVE_NAME = '苍翠之路的誓言'

# 上游 r1～r5 values（百分点）：元素战技伤害提升 16%～32%。
PARAMETER_SEMANTICS = ('skill_damage_bonus',)

BUFF_DURATION = 8
BUFF_KEY = 'earthshaker.buff'
# 本地文本只写「火元素相关反应」；按 gcsim 名单（不含绽放、超绽放），燃烧仅在点燃时触发（ongoing=False）。


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': 'weapon:earthshaker.skill_damage',
        'name': PASSIVE_NAME,
        'phase': 'on_event / collect',
        'snapshot': 'live',
        'condition': '队伍中任一角色（含后台）触发超载、蒸发、融化、火扩散、火结晶、燃烧（仅点燃时）或烈绽放'
                     '（本地文本写「火元素相关反应」，按 gcsim 实现不含绽放与超绽放）',
        'effect': '装备者元素战技造成的伤害提升 16%/20%/24%/28%/32%，持续 8 秒，重复触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.earthshaker.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:earthshaker.expiry',
        'name': '增益到期',
        'phase': 'expiry',
        'condition': '8 秒持续时间结束',
        'effect': '元素战技伤害加成失效',
        'implementation': 'gi_simulator.equipment.weapons.earthshaker.mechanics:expire_in_place',
    },
)
