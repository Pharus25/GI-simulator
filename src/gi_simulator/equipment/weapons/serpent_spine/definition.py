"""螭骨剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:serpentspine'
KEY = 'serpentspine'
IDENTITY = 12409
PASSIVE_NAME = '破浪'

# 上游 r1～r5 values（百分点）：r1 为 6% 增伤 / 3% 易伤。
PARAMETER_SEMANTICS = ('damage_bonus_per_stack', 'incoming_damage_increase_per_stack')
STACK_INTERVAL_SECONDS = 4
MAX_STACKS = 5
# 本地描述未写受击减层的内置冷却；按 gcsim 实测为 1 秒。
LOSS_ICD_SECONDS = 1
LOSS_ICD_KEY = 'serpentspine.loss_icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:serpentspine.stack',
        'name': PASSIVE_NAME,
        'phase': 'battle / collect',
        'condition': '装备者在场时每 4 秒检查一次（退场不清空、计时不因切人重置）；显式接口可调用 add_serpent_spine_stack',
        'effect': '叠加 1 层破浪（至多 5 层），每层提高造成的伤害；按本地文本每层同时提高受到的伤害（gcsim 未实现易伤）',
        'implementation': 'gi_simulator.equipment.weapons.serpent_spine.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:serpentspine.loss',
        'name': '受击减层',
        'phase': 'on_health_events',
        'condition': '装备者在场受到伤害并实际扣血，每 1 秒至多触发一次（按 gcsim 实测限频）；本次受击按减层前层数结算',
        'effect': '减少 1 层破浪并启动 1 秒减层限频',
        'implementation': 'gi_simulator.equipment.weapons.serpent_spine.mechanics:observe_damage_taken',
    },
    {
        'id': 'weapon:serpentspine.expiry',
        'name': '限频结束',
        'phase': 'expiry',
        'condition': '1 秒受击减层限频结束',
        'effect': '恢复受击减层可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.serpent_spine.mechanics:expire_in_place',
    },
)
