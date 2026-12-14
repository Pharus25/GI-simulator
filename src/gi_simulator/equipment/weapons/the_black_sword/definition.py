"""黑剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:theblacksword'
KEY = 'theblacksword'
IDENTITY = 11409
PASSIVE_NAME = '「正义」'

# 上游 r1～r5 values（百分点）：r1 为 20% / 60%（普攻与重击增伤、暴击回复攻击力比例）。
PARAMETER_SEMANTICS = ('normal_charged_damage_bonus', 'healing_from_attack')

COOLDOWN = 5
COOLDOWN_KEY = 'theblacksword.cooldown'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:theblacksword.damage_bonus',
        'name': PASSIVE_NAME,
        'phase': 'buffs',
        'condition': '装备者的普通攻击或重击伤害',
        'effect': '伤害加成按精炼提升',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.the_black_sword.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:theblacksword.heal',
        'name': f'{PASSIVE_NAME}·回复',
        'phase': 'hit',
        'condition': '装备者在前台以普通攻击或重击命中且暴击，不在 5 秒冷却中',
        'effect': '按该次命中面板攻击力回复装备者自身生命值，吃装备者治疗加成，并进入 5 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.the_black_sword.mechanics:trigger_crit_heal',
    },
    {
        'id': 'weapon:theblacksword.expiry',
        'name': '冷却结束',
        'phase': 'expiry',
        'condition': '5 秒冷却结束',
        'effect': '可再次触发暴击回复',
        'implementation': 'gi_simulator.equipment.weapons.the_black_sword.mechanics:expire_the_black_sword',
    },
)
