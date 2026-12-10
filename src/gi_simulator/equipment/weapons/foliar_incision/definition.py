"""裁叶萃光：身份、参数语义与机制索引。"""
SOURCE = 'weapon:lightoffoliarincision'
KEY = 'lightoffoliarincision'
IDENTITY = 11512
EFFECT_NAME = '裁叶'

# 上游 r1～r5 values（百分点）：r1 为 4% / 120%。
PARAMETER_SEMANTICS = ('crit_rate', 'mastery_ratio')

# 描述中的固定数值：「裁叶」生效 28 次或 12 秒后消失，每 12 秒至多获得一次。
USES = 28
DURATION = 12
INTERVAL = 12
DAMAGE_TYPES = ('normal', 'skill')
WINDOW_KEY = 'lightoffoliarincision.window'
ICD_KEY = 'lightoffoliarincision.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:lightoffoliarincision.crit_rate', 'name': '暴击率', 'phase': 'buffs', 'condition': '常驻',
     'effect': '暴击率按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.foliar_incision.mechanics:collect_passive_buffs'},
    {'id': 'weapon:lightoffoliarincision.gain', 'name': f'{EFFECT_NAME}·获得', 'phase': 'hit',
     'condition': '装备者在场，普通攻击造成元素伤害（每 12 秒一次；该次伤害不享受加成，gcsim 同）',
     'effect': '获得「裁叶」，持续 12 秒或生效 28 次',
     'implementation': 'gi_simulator.equipment.weapons.foliar_incision.mechanics:foliar_hit'},
    {'id': 'weapon:lightoffoliarincision.damage', 'name': EFFECT_NAME, 'phase': 'hit',
     'condition': '持有「裁叶」时装备者在场的普通攻击与元素战技伤害（每次消耗一次）',
     'effect': '伤害提高，提高值为元素精通按精炼的比例（命中时的元素精通）',
     'implementation': 'gi_simulator.equipment.weapons.foliar_incision.mechanics:foliar_hit'},
    {'id': 'weapon:lightoffoliarincision.expiry', 'name': f'{EFFECT_NAME}·结束', 'phase': 'expiry',
     'condition': '「裁叶」持续时间或获得间隔结束', 'effect': '移除「裁叶」或允许再次获得',
     'implementation': 'gi_simulator.equipment.weapons.foliar_incision.mechanics:expire_foliar'},
)
