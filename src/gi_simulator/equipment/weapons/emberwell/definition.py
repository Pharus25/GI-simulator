"""引火之源：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:emberwell'
KEY = 'emberwell'
IDENTITY = 11436
PASSIVE_NAME = '燃于雪原的星火'

DURATION = 12
ATTACK_WINDOW_KEY = 'emberwell.attack'
STELLAR_WINDOW_KEY = 'emberwell.stellar'

# 上游 r1～r5 values 的顺序：触发反应后攻击力提升% / 触发星烁反应后星烁反应伤害提升%
PARAMETER_SEMANTICS = ('attack_percent', 'stellar_damage_bonus')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.attack',
        'name': f'{PASSIVE_NAME}·攻击力',
        'phase': 'event / collect',
        'condition': '装备者触发任意元素反应（含后台，跳过持续中燃烧）',
        'effect': '12 秒内攻击力提升（与星烁窗口各自独立刷新）',
        'implementation': 'gi_simulator.equipment.weapons.emberwell.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.stellar',
        'name': f'{PASSIVE_NAME}·星烁增伤',
        'phase': 'event / collect',
        'condition': '装备者触发星烁反应（星超导或星扩散，含后台；不认造成星烁反应伤害）',
        'effect': '12 秒内装备者造成的星烁反应伤害提升（与攻击力窗口各自独立刷新）',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.emberwell.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '攻击力或星烁增伤的 12 秒窗口结束',
        'effect': '对应增益失效',
        'implementation': 'gi_simulator.equipment.weapons.emberwell.mechanics:expire_emberwell',
    },
)
