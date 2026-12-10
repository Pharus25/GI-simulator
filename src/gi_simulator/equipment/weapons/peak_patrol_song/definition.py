"""岩峰巡歌：身份、参数语义与机制索引。"""
SOURCE = 'weapon:peakpatrolsong'
KEY = 'peakpatrolsong'
IDENTITY = 11516

# 上游 r1～r5 values（百分点）：r1 为 8% / 10% / 8% / 25.6%。
PARAMETER_SEMANTICS = ('defense_percent', 'elemental_bonus', 'team_bonus_per_1000_def', 'team_bonus_cap')
DURATION = 6
TEAM_DURATION = 15
INTERVAL = .1
MAX_STACKS = 2


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:peakpatrolsong.stacks', 'name': '荣花之歌', 'phase': 'on_hit / buffs',
     'condition': '装备者普通攻击或下落攻击命中（0.1 秒一次）', 'effect': '每层防御力与所有元素伤害加成提升，6 秒，至多 2 层',
     'implementation': 'gi_simulator.equipment.weapons.peak_patrol_song.mechanics:gain_stack'},
    {'id': 'weapon:peakpatrolsong.team', 'name': '荣花之歌·队伍', 'phase': 'on_hit',
     'condition': '叠至 2 层或 2 层时刷新', 'effect': '按装备者防御力每 1000 点提高全队所有元素伤害加成（有上限），15 秒',
     'implementation': 'gi_simulator.equipment.weapons.peak_patrol_song.mechanics:gain_stack'},
)
