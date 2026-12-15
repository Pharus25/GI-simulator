"""木棉之环：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:ringofyaxche'
KEY = 'ringofyaxche'
IDENTITY = 14431
PASSIVE_NAME = '丰沃之陆的回声'
EFFECT_NAME = '玉锻之冕'

# 上游 r1～r5 values：r1 为 0.6%（每 1000 点生命值上限普通攻击增伤，百分点）、16%（上限，百分点）。
PARAMETER_SEMANTICS = ('normal_damage_per_1000_hp', 'max_normal_damage_bonus')

BUFF_SECONDS = 10
BUFF_FRAMES = BUFF_SECONDS * 60
BUFF_KEY = 'ringofyaxche.buff'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.crown',
        'name': EFFECT_NAME,
        'phase': 'on_cast / collect',
        'snapshot': 'live',
        'condition': '装备者在前台施放元素战技（无冷却；再次施放刷新并重算）',
        'effect': '获得 10 秒普通攻击伤害提升，数值在施放时按当时生命值上限算定：min(上限, 生命值上限 / 1000 × 每千点增伤)（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.ring_of_yaxche.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{EFFECT_NAME}·结束',
        'phase': 'expiry',
        'condition': '10 秒（600 帧）持续时间结束（到期帧仍生效，下一帧失效）',
        'effect': '清除普通攻击伤害加成',
        'implementation': 'gi_simulator.equipment.weapons.ring_of_yaxche.mechanics:expire_ring_of_yaxche',
    },
)
