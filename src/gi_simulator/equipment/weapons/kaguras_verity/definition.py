"""神乐之真意：身份、参数语义与机制索引。"""
SOURCE = 'weapon:kagurasverity'
KEY = 'kagurasverity'
IDENTITY = 14509

# 上游 r1～r5 values（百分点）：r1 为 12% / 12% / 12%（每层战技增伤、每层星超导增伤、三层时所有元素伤害加成）。
PARAMETER_SEMANTICS = ('skill_bonus_per_stack', 'stellar_conduct_bonus_per_stack', 'elemental_bonus')

DANCE_NAME = '神乐舞'
STACK_DURATION = 24
MAX_STACKS = 3
# gcsim：装备者在场施放元素战技时叠一层（各层共用持续时间并刷新，到期后清零），施放即生效，本次战技命中也受益。
STACKS_KEY = 'kagura.stacks'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:kagurasverity.stack', 'name': DANCE_NAME, 'phase': 'cast',
     'condition': '装备者在场施放元素战技（含角色注册的其他战技施放动作）',
     'effect': '获得一层，持续 24 秒（各层共用并刷新），至多三层',
     'implementation': 'gi_simulator.equipment.weapons.kaguras_verity.mechanics:gain_stack'},
    {'id': 'weapon:kagurasverity.skill', 'name': f'{DANCE_NAME}·战技增伤', 'phase': 'collect',
     'condition': '拥有层数', 'effect': '装备者的元素战技伤害每层按精炼提升；三层时另获得所有元素伤害加成',
     'implementation': 'gi_simulator.equipment.weapons.kaguras_verity.mechanics:collect_passive_buffs'},
    {'id': 'weapon:kagurasverity.stellar', 'name': f'{DANCE_NAME}·星超导增伤', 'phase': 'prepare_reaction_damage',
     'condition': '拥有层数', 'effect': '装备者造成的星超导反应伤害每层按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.kaguras_verity.mechanics:stellar_modifiers'},
    {'id': 'weapon:kagurasverity.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '24 秒持续时间结束', 'effect': '清除层数',
     'implementation': 'gi_simulator.equipment.weapons.kaguras_verity.mechanics:expire_kagura'},
)
