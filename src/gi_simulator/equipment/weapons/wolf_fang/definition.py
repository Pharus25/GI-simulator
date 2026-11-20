"""狼牙：身份、参数语义与机制索引。"""
SOURCE = 'weapon:wolffang'
KEY = 'wolffang'
IDENTITY = 11424

# 上游 r1～r5 values（百分点）：r1 为 16% / 2% / 2%。
PARAMETER_SEMANTICS = ('damage_bonus', 'skill_crit_per_stack', 'burst_crit_per_stack')

STACK_DURATION = 10
MAX_STACKS = 4
STACK_INTERVAL = 0.1
# 各类型共用持续时间：再次叠层时刷新，到期后层数清零；只计装备者在场时的命中（gcsim 同）。
KEYS = {'skill': ('wolffang.skill', 'wolffang.skill_icd'), 'burst': ('wolffang.burst', 'wolffang.burst_icd')}


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:wolffang.damage', 'name': '战技与爆发增伤', 'phase': 'hit',
     'condition': '装备者的元素战技或元素爆发伤害', 'effect': '伤害按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.wolf_fang.mechanics:hit_buffs'},
    {'id': 'weapon:wolffang.stacks', 'name': '暴击率叠层', 'phase': 'hit',
     'condition': '装备者在场时元素战技或元素爆发命中敌人（各自每 0.1 秒一次）', 'effect': '对应类型的暴击率每层提升，十秒（刷新），至多四层',
     'implementation': 'gi_simulator.equipment.weapons.wolf_fang.mechanics:gain_stack'},
    {'id': 'weapon:wolffang.expiry', 'name': '叠层结束', 'phase': 'expiry',
     'condition': '十秒或叠层间隔结束', 'effect': '清除层数或恢复可叠层',
     'implementation': 'gi_simulator.equipment.weapons.wolf_fang.mechanics:expire_wolf_fang'},
)
