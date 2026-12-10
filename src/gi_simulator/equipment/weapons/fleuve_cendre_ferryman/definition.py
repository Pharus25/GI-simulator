"""灰河渡手：身份、参数语义与机制索引。"""
SOURCE = 'weapon:fleuvecendreferryman'
KEY = 'fleuvecendreferryman'
IDENTITY = 11426

# 上游 r1～r5 values（百分点）：r1 为 8% / 16%。
PARAMETER_SEMANTICS = ('skill_crit_rate', 'energy_recharge')

RECHARGE_DURATION = 5
RECHARGE_KEY = 'fleuvecendre.recharge'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:fleuvecendreferryman.skill_crit', 'name': '元素战技暴击率', 'phase': 'hit',
     'condition': '装备者的元素战技伤害', 'effect': '暴击率按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.fleuve_cendre_ferryman.mechanics:skill_crit'},
    {'id': 'weapon:fleuvecendreferryman.recharge', 'name': '施放战技后充能', 'phase': 'cast',
     'condition': '装备者在场施放元素战技', 'effect': '五秒内元素充能效率按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.fleuve_cendre_ferryman.mechanics:activate_recharge'},
    {'id': 'weapon:fleuvecendreferryman.expiry', 'name': '充能结束', 'phase': 'expiry',
     'condition': '五秒结束', 'effect': '清除元素充能效率提升',
     'implementation': 'gi_simulator.equipment.weapons.fleuve_cendre_ferryman.mechanics:expire_fleuve_cendre'},
)
