"""狼的武功歌：身份、参数语义与机制索引。"""
SOURCE = 'weapon:gestofthemightywolf'
KEY = 'gestofthemightywolf'
IDENTITY = 12515
PASSIVE_NAME = '不灭的骑士道'
BUFF_NAME = '四风诗系'

# 上游 r1～r5 values（百分点）：r1 为 7.5% / 7.5%。
PARAMETER_SEMANTICS = ('damage_per_stack', 'rite_crit_damage_per_stack')

ATTACK_SPEED_PERCENT = 10
MAX_STACKS = 4
STACK_DURATION = 4
TRIGGER_INTERVAL = 0.01
NORMAL_STACKS = 1
SKILL_STACKS = 2
CHARGED_STACKS = 2

STACKS_KEY = 'gestofthemightywolf.stacks'
ICD_KEY = 'gestofthemightywolf.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:gestofthemightywolf.attack_speed',
        'name': f'{PASSIVE_NAME}·攻击速度',
        'phase': 'battle',
        'condition': '按帧战斗中装备者在上一段普通攻击动画内开始下一段普通攻击（gcsim 的普通攻击状态，首段不加速）',
        'effect': f'普通攻击速度提升 {ATTACK_SPEED_PERCENT}%',
        'implementation': 'gi_simulator.equipment.weapons.gest_of_the_mighty_wolf.battle:attack_speed',
    },
    {
        'id': 'weapon:gestofthemightywolf.stacks',
        'name': BUFF_NAME,
        'phase': 'cast',
        'condition': f'装备者在场时普通攻击命中/施放元素战技/开始重击，分别获得 1/2/2 层，每 {TRIGGER_INTERVAL} 秒至多一次',
        'effect': f'每层使造成的伤害按精炼提升，持续 {STACK_DURATION} 秒（刷新），至多 {MAX_STACKS} 层',
        'implementation': 'gi_simulator.equipment.weapons.gest_of_the_mighty_wolf.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:gestofthemightywolf.rite_crit_damage',
        'name': f'{BUFF_NAME}·魔导·秘仪',
        'phase': 'party_buffs',
        'condition': '队伍拥有「魔导·秘仪」效果且持有四风诗系层数',
        'effect': '每层额外使装备者的暴击伤害按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.gest_of_the_mighty_wolf.mechanics:rite_crit_damage_buffs',
    },
    {
        'id': 'weapon:gestofthemightywolf.expiry',
        'name': '叠层与限频结束',
        'phase': 'expiry',
        'condition': f'{STACK_DURATION} 秒持续时间或 {TRIGGER_INTERVAL} 秒限频结束',
        'effect': '清除四风诗系层数或恢复可叠层',
        'implementation': 'gi_simulator.equipment.weapons.gest_of_the_mighty_wolf.mechanics:expire_gest',
    },
)
