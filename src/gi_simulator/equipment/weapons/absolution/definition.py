"""赦罪：身份、参数语义与机制索引。"""
SOURCE = 'weapon:absolution'
KEY = 'absolution'
IDENTITY = 11515

# 上游 r1～r5 values（百分点）：r1 为 20% / 16%（暴击伤害，每层增伤）。
PARAMETER_SEMANTICS = ('crit_damage', 'damage_bonus_per_stack')

DEATH_PACT_NAME = '死之契'
STACK_DURATION = 6
MAX_STACKS = 3
# gcsim：装备者的生命之契数值增加时（不论来源与前后台）叠一层，无触发间隔；各层共用持续时间并刷新，到期后清零。
STACKS_KEY = 'absolution.stacks'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:absolution.crit_damage', 'name': '暴击伤害提升', 'phase': 'collect',
     'condition': '装备即生效', 'effect': '暴击伤害按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.absolution.mechanics:collect_passive_buffs'},
    {'id': 'weapon:absolution.stack', 'name': DEATH_PACT_NAME, 'phase': 'health',
     'condition': '装备者的生命之契数值增加（每次增加一层，无触发间隔）',
     'effect': '获得一层，持续 6 秒（各层共用并刷新），至多三层',
     'implementation': 'gi_simulator.equipment.weapons.absolution.mechanics:gain_stack'},
    {'id': 'weapon:absolution.damage', 'name': f'{DEATH_PACT_NAME}·增伤', 'phase': 'collect',
     'condition': '拥有层数', 'effect': '装备者造成的伤害每层按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.absolution.mechanics:collect_passive_buffs'},
    {'id': 'weapon:absolution.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '6 秒持续时间结束', 'effect': '清除层数',
     'implementation': 'gi_simulator.equipment.weapons.absolution.mechanics:expire_absolution'},
)
