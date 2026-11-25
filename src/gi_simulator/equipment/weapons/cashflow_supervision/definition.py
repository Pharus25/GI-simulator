"""金流监督：身份、参数语义与机制索引。"""
SOURCE = 'weapon:cashflowsupervision'
KEY = 'cashflowsupervision'
IDENTITY = 14513

# 上游 r1～r5 values（百分点）：r1 为 16% / 16% / 14% / 14% / 8%。
PARAMETER_SEMANTICS = ('attack_percent', 'normal_bonus_per_stack', 'charged_bonus_per_stack',
                       'stellar_conduct_bonus_per_stack', 'attack_speed')

TIDE_NAME = '黄金的血潮'
STACK_DURATION = 4
MAX_STACKS = 3
STACK_INTERVAL = 0.3
# gcsim：各层共用持续时间，再次触发时刷新，到期后层数清零；只在装备者为场上角色时触发；装备者的生命值因任意
# 来源降低（gcsim 的 OnPlayerHPDrain 以被扣血者为 ActorIndex），或因有效治疗提升（不含全部溢出）。
# 攻击速度在三层时只作用于普通攻击动作（gcsim 的 NormalAttackState）。

STACKS_KEY = 'cashflow.stacks'
ICD_KEY = 'cashflow.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:cashflowsupervision.attack', 'name': '攻击力提升', 'phase': 'collect',
     'condition': '装备即生效', 'effect': '攻击力按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.cashflow_supervision.mechanics:collect_passive_buffs'},
    {'id': 'weapon:cashflowsupervision.stack', 'name': TIDE_NAME, 'phase': 'health',
     'condition': '装备者为场上角色时当前生命值提升（有效治疗）或降低（任意来源），每 0.3 秒至多一次',
     'effect': '获得一层，持续 4 秒（各层共用并刷新），至多三层',
     'implementation': 'gi_simulator.equipment.weapons.cashflow_supervision.mechanics:gain_stack'},
    {'id': 'weapon:cashflowsupervision.bonus', 'name': f'{TIDE_NAME}·增伤', 'phase': 'collect',
     'condition': '拥有层数', 'effect': '每层提高普通攻击伤害与重击伤害',
     'implementation': 'gi_simulator.equipment.weapons.cashflow_supervision.mechanics:collect_passive_buffs'},
    {'id': 'weapon:cashflowsupervision.stellar', 'name': f'{TIDE_NAME}·星超导增伤', 'phase': 'prepare_reaction_damage',
     'condition': '拥有层数', 'effect': '装备者造成的星超导反应伤害每层按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.cashflow_supervision.mechanics:stellar_modifiers'},
    {'id': 'weapon:cashflowsupervision.attack_speed', 'name': f'{TIDE_NAME}·攻击速度', 'phase': 'battle',
     'condition': '三层时，在上一段普通攻击动画中开始下一段普通攻击（gcsim）',
     'effect': '攻击速度按精炼提升（缩短普攻的衔接帧，不改变命中帧）',
     'implementation': 'gi_simulator.equipment.weapons.cashflow_supervision.battle:attack_speed'},
    {'id': 'weapon:cashflowsupervision.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '4 秒持续时间或 0.3 秒触发间隔结束', 'effect': '清除层数或恢复可触发',
     'implementation': 'gi_simulator.equipment.weapons.cashflow_supervision.mechanics:expire_cashflow'},
)
