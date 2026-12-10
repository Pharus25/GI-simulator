"""冲浪时光：身份、参数语义与机制索引。"""
SOURCE = 'weapon:surfsup'
KEY = 'surfsup'
IDENTITY = 14516

# 上游 r1～r5 values 的顺序（百分点）：r1 为 20% / 12%。
PARAMETER_SEMANTICS = ('hp_percent', 'normal_bonus_per_stack')

STACK_NAME = '炽夏'
DURATION = 14
INTERVAL = 15
STACK_INTERVAL = 1.5
MAX_STACKS = 4
# gcsim：蒸发增加的一层可暂时达到第 5 层（0.5 秒后回到 4 层），以便同一次普攻命中随后移除一层时仍保持 4 层；
# 增伤按至多 4 层计算。施放战技须装备者在场。
OVERFLOW_STACKS = 5
OVERFLOW_DURATION = .5


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:surfsup.hp', 'name': '生命值上限', 'phase': 'buffs', 'condition': '装备',
     'effect': '生命值上限按精炼提升', 'implementation': 'gi_simulator.equipment.weapons.surfs_up.mechanics:collect_passive_buffs'},
    {'id': 'weapon:surfsup.window', 'name': f'{STACK_NAME}', 'phase': 'cast',
     'condition': '装备者在场施放元素战技（15 秒一次）', 'effect': '14 秒内获得 4 层炽夏，每层普通攻击伤害按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.surfs_up.mechanics:on_cast'},
    {'id': 'weapon:surfsup.lose', 'name': '移除炽夏', 'phase': 'hit',
     'condition': '持续期间装备者在场普通攻击命中（1.5 秒一次）', 'effect': '移除 1 层炽夏',
     'implementation': 'gi_simulator.equipment.weapons.surfs_up.mechanics:on_hit'},
    {'id': 'weapon:surfsup.gain', 'name': '增加炽夏', 'phase': 'event',
     'condition': '持续期间装备者在场触发蒸发（1.5 秒一次）', 'effect': '增加 1 层炽夏（至多 4 层）',
     'implementation': 'gi_simulator.equipment.weapons.surfs_up.mechanics:on_vaporize'},
    {'id': 'weapon:surfsup.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '持续时间、限频或溢出层结束', 'effect': '清除炽夏 / 恢复触发 / 回到 4 层',
     'implementation': 'gi_simulator.equipment.weapons.surfs_up.mechanics:expire_in_place'},
)
