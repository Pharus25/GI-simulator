"""黑蚀：身份、参数语义与机制索引。"""
SOURCE = 'weapon:athameartis'
KEY = 'athameartis'
IDENTITY = 11518

# 上游 r1～r5 values（百分点）：r1 为 16% / 20% / 16%。
PARAMETER_SEMANTICS = ('burst_crit_damage', 'self_attack_percent', 'party_attack_percent')

BUFF_NAME = '白昼之刃'
SELF_DURATION = 3
TEAM_DURATION = 3
# gcsim 在队伍拥有「魔导·秘仪」时将队伍攻击力加成的持续时间设为 120 帧（2 秒）；本地描述为 3 秒。
RITE_TEAM_DURATION = 2
TEAM_REFRESH_FRAMES = 60
RITE_BONUS_PERCENT = 75
RITE_MULTIPLIER = 1 + RITE_BONUS_PERCENT / 100
WINDOW_KEY = 'athameartis.blade'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:athameartis.burst_crit_damage', 'name': '元素爆发暴击伤害', 'phase': 'hit',
     'condition': '装备者的元素爆发伤害', 'effect': '元素爆发造成的暴击伤害按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.athame_artis.mechanics:burst_crit_damage'},
    {'id': 'weapon:athameartis.self_attack', 'name': f'{BUFF_NAME}·自身攻击力', 'phase': 'hit',
     'condition': '装备者的元素爆发命中敌人（前后台均触发）',
     'effect': f'获得{BUFF_NAME}，攻击力按精炼提升，持续 {SELF_DURATION} 秒（刷新）；魔导·秘仪时额外提升 {RITE_BONUS_PERCENT}%',
     'implementation': 'gi_simulator.equipment.weapons.athame_artis.mechanics:trigger_blade'},
    {'id': 'weapon:athameartis.party_attack', 'name': f'{BUFF_NAME}·队友攻击力', 'phase': 'hit',
     'condition': f'{BUFF_NAME}持续期间每 {TEAM_REFRESH_FRAMES} 帧（含触发当帧）检查当前场上角色非装备者',
     'effect': f'使该当前场上角色攻击力按精炼提升，持续 {TEAM_DURATION} 秒（按帧战斗有魔导·秘仪时为 {RITE_TEAM_DURATION} 秒）；'
               f'魔导·秘仪时额外提升 {RITE_BONUS_PERCENT}%',
     'implementation': 'gi_simulator.equipment.weapons.athame_artis.mechanics:trigger_blade'},
    {'id': 'weapon:athameartis.expiry', 'name': f'{BUFF_NAME}结束', 'phase': 'expiry',
     'condition': f'{SELF_DURATION} 秒状态窗口结束', 'effect': '清除自身攻击力加成并停止后续周期刷新',
     'implementation': 'gi_simulator.equipment.weapons.athame_artis.mechanics:expire_athame_artis'},
)
