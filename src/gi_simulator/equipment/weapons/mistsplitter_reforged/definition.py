"""雾切之回光：身份、参数语义与机制索引。"""
SOURCE = 'weapon:mistsplitterreforged'
KEY = 'mistsplitterreforged'
IDENTITY = 11509

# 上游 r1～r5 values：r1 为 12% / 8/16/28%（巴印 1/2/3 层时的自身元素伤害加成）。
PARAMETER_SEMANTICS = ('all_elemental_bonus', 'emblem_bonus_one', 'emblem_bonus_two', 'emblem_bonus_three')

EMBLEM_NAME = '雾切之巴印'
NORMAL_DURATION = 5
BURST_DURATION = 10
NORMAL_KEY = 'mistsplitter.normal'
BURST_KEY = 'mistsplitter.burst'
# gcsim：重击造成元素伤害同样获得普攻巴印。


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:mistsplitterreforged.elemental_bonus', 'name': '所有元素伤害加成', 'phase': 'collect',
     'condition': '装备即生效', 'effect': '所有元素伤害加成按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.mistsplitter_reforged.mechanics:collect_passive_buffs'},
    {'id': 'weapon:mistsplitterreforged.emblem', 'name': EMBLEM_NAME, 'phase': 'collect',
     'condition': '普攻（含重击，gcsim）造成元素伤害后 5 秒、在场施放元素爆发后 10 秒、元素能量未满（需提供当前能量；无元素能量的角色常驻此层，gcsim）各计一层',
     'effect': '按层数获得自身元素类型的伤害加成',
     'implementation': 'gi_simulator.equipment.weapons.mistsplitter_reforged.mechanics:collect_passive_buffs'},
    {'id': 'weapon:mistsplitterreforged.expiry', 'name': '巴印结束', 'phase': 'expiry',
     'condition': '普攻或爆发巴印的持续时间结束', 'effect': '清除对应巴印',
     'implementation': 'gi_simulator.equipment.weapons.mistsplitter_reforged.mechanics:expire_mistsplitter'},
)
