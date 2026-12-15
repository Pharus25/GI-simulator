"""硕果钩：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:fruitfulhook'
KEY = 'fruitfulhook'
IDENTITY = 12430
PASSIVE_NAME = '坠枝之重'

# 上游 r1～r5 values：下落攻击暴击率提升 16%～32%（百分点）；下落攻击命中敌人后普攻/重击/下落伤害提升 16%～32%（百分点）。
PARAMETER_SEMANTICS = ('plunge_crit_rate', 'attack_damage_bonus')
BUFF_DURATION = 10
BUFF_KEY = 'fruitfulhook.buff'
AFFECTED_DAMAGE_TYPES = ('normal', 'charged', 'plunge')


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_DURATION,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.plunge_crit',
        'name': PASSIVE_NAME,
        'phase': 'hit_buffs',
        'snapshot': 'live',
        'condition': '装备者造成下落攻击伤害时（gcsim AttackMod，按攻击标签 plunge 判断）',
        'effect': '下落攻击暴击率提升 16%/20%/24%/28%/32%',
        'implementation': 'gi_simulator.equipment.weapons.fruitful_hook.mechanics:hit_buffs',
    },
    {
        'id': f'{SOURCE}.plunge_hit_bonus',
        'name': PASSIVE_NAME,
        'phase': 'hit / hit_buffs',
        'snapshot': 'live',
        'condition': '装备者的下落攻击命中敌人后（不检查在场；本段伤害算完后触发）',
        'effect': '普通攻击、重击、下落攻击造成的伤害提升 16%/20%/24%/28%/32%，持续 10 秒，重复命中刷新',
        'implementation': 'gi_simulator.equipment.weapons.fruitful_hook.mechanics:on_plunge_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}结束',
        'phase': 'expiry',
        'condition': '10 秒持续时间结束',
        'effect': '普通攻击、重击、下落攻击伤害加成失效',
        'implementation': 'gi_simulator.equipment.weapons.fruitful_hook.mechanics:expire_in_place',
    },
)
