"""烈阳之嗣：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:scionoftheblazingsun'
KEY = 'scionoftheblazingsun'
IDENTITY = 15424

PASSIVE_NAME = '阳炎古道'
ARROW_NAME = '阳炎矢'
DEBUFF_NAME = '灼心'

PARAMETER_SEMANTICS = ('sunfire_arrow_attack_percent', 'charged_damage_bonus')
ICD_DURATION = 10
DEBUFF_DURATION = 10
ARROW_DELAY_FRAMES = 15
ICD_KEY = 'scionoftheblazingsun.icd'
DEBUFF_EFFECT_ID = 'scionoftheblazingsun.heartsearer'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.sunfire_arrow',
        'name': f'{PASSIVE_NAME}·{ARROW_NAME}',
        'phase': 'battle',
        'condition': '装备者在场，重击命中敌人且不在 10 秒冷却中',
        'effect': '15 帧后快照面板并降下阳炎矢，造成 60%～120% 攻击力的物理伤害（武器伤害），命中时施加 10 秒灼心，并进入 10 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.scion_of_the_blazing_sun.battle:resolved',
    },
    {
        'id': f'{SOURCE}.heartsearer',
        'name': f'{PASSIVE_NAME}·{DEBUFF_NAME}',
        'phase': 'hit_buffs',
        'condition': '装备者的重击命中处于灼心状态下的敌人',
        'effect': '重击造成的伤害提升 28%～56%',
        'snapshot': 'live',
        'implementation': 'gi_simulator.equipment.weapons.scion_of_the_blazing_sun.mechanics:hit_buffs',
    },
)
