"""笛剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:theflute'
KEY = 'theflute'
IDENTITY = 11402

# 上游 r1～r5 values：r1 为 100%（5 个和音后造成物理伤害的攻击力倍率，百分点）。
PARAMETER_SEMANTICS = ('proc_multiplier',)
DURATION = 30
INTERVAL = 0.5
MAX_STACKS = 5
PROC_DELAY_FRAMES = 1


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:theflute.harmonic',
        'name': '和弦',
        'phase': 'on_hit / battle',
        'condition': '装备者在前台，普通攻击或重击命中，0.5 秒至多获得 1 个和音；和音共用 30 秒并在每次获得时刷新',
        'effect': '积攒 5 个和音后立即清空，1 帧后对周围敌人造成 100%/125%/150%/175%/200% 攻击力的物理伤害',
        'implementation': 'gi_simulator.equipment.weapons.the_flute.mechanics:gain_harmonic',
    },
    {
        'id': 'weapon:theflute.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '30 秒内未再次获得和音，或 0.5 秒限频结束',
        'effect': '清空和音或恢复可触发',
        'implementation': 'gi_simulator.equipment.weapons.the_flute.mechanics:expire_in_place',
    },
)
