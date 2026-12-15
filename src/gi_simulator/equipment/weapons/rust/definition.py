"""弓藏：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:rust'
KEY = 'rust'
IDENTITY = 15405
PASSIVE_NAME = '速射弓斗'

# 上游 r1～r5 values（百分点）：r1 为 40%（普通攻击伤害提升）。
PARAMETER_SEMANTICS = ('normal_damage_bonus_percent',)
CHARGED_DAMAGE_PENALTY_PERCENT = -10.0


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'charged_damage_penalty_percent': CHARGED_DAMAGE_PENALTY_PERCENT,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.bonus',
        'name': PASSIVE_NAME,
        'phase': 'hit_buffs',
        'snapshot': 'live',
        'condition': '普通攻击或重击造成非反应伤害（命中时读取）',
        'effect': '普通攻击伤害按精炼提升 40%/50%/60%/70%/80%，重击伤害下降 10%',
        'implementation': 'gi_simulator.equipment.weapons.rust.mechanics:hit_buffs',
    },
)
