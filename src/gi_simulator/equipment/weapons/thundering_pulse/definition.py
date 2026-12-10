"""飞雷之弦振：身份、参数语义与机制索引。"""
SOURCE = 'weapon:thunderingpulse'
KEY = 'thunderingpulse'
IDENTITY = 15509

# 上游 r1～r5 values：r1 为 20% / 12/24/40%（攻击力，巴印 1/2/3 层时的普通攻击增伤）。
PARAMETER_SEMANTICS = ('attack_percent', 'emblem_bonus_one', 'emblem_bonus_two', 'emblem_bonus_three')

EMBLEM_NAME = '飞雷之巴印'
NORMAL_DURATION = 5
SKILL_DURATION = 10
NORMAL_KEY = 'thunderingpulse.normal'
SKILL_KEY = 'thunderingpulse.skill'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:thunderingpulse.attack', 'name': '攻击力提升', 'phase': 'collect',
     'condition': '装备即生效', 'effect': '攻击力按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.thundering_pulse.mechanics:collect_passive_buffs'},
    {'id': 'weapon:thunderingpulse.emblem', 'name': EMBLEM_NAME, 'phase': 'collect', 'snapshot': 'live',
     'condition': '普通攻击造成伤害后 5 秒（不含重击；物理伤害同样计入，伤害为 0 不计，gcsim）、在场施放元素战技后 10 秒、'
                  '元素能量未满（需提供当前能量；无元素能量的角色常驻此层）各计一层',
     'effect': '按层数提高普通攻击造成的伤害',
     'implementation': 'gi_simulator.equipment.weapons.thundering_pulse.mechanics:collect_passive_buffs'},
    {'id': 'weapon:thunderingpulse.expiry', 'name': '巴印结束', 'phase': 'expiry',
     'condition': '普攻或战技巴印的持续时间结束', 'effect': '清除对应巴印',
     'implementation': 'gi_simulator.equipment.weapons.thundering_pulse.mechanics:expire_thundering_pulse'},
)
