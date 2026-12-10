"""阿莫斯之弓：身份、参数语义与机制索引。"""
from gi_simulator.catalog.characters import GANYU

SOURCE = 'weapon:amosbow'
KEY = 'amosbow'
IDENTITY = 15502

# 上游 r1～r5 values（百分点）：r1 为 12% / 8%。
PARAMETER_SEMANTICS = ('damage_bonus', 'per_stack')
MAX_STACKS = 5
STACK_SECONDS = .1

# 箭矢飞行时间（帧）：从发射到命中，按 gcsim 的默认飞行时间 10 帧（1 层）；已知例外按角色动作组件列出。
DEFAULT_TRAVEL_FRAMES = 10
TRAVEL_FRAMES = {
    (GANYU.character_id, 'frostflake_bloom'): 28,  # 霜华绽发在霜华矢命中后 18 帧
}


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:amosbow.bonus', 'name': '矢志不忘', 'phase': 'hit_buffs',
     'condition': '装备者的普通攻击与重击', 'effect': '伤害提升；箭矢每飞行 0.1 秒再提升一层（至多 5 层，按组件的飞行时间）',
     'implementation': 'gi_simulator.equipment.weapons.amos_bow.mechanics:hit_buffs'},
)
