"""甘雨：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import GANYU

CHARACTER_ID = GANYU.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(GANYU, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_6': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'charged_attack_1': DamageComponent('combat1', 'param8', 'cryo', 'attack', 'charged'),
    'frostflake': DamageComponent('combat1', 'param9', 'cryo', 'attack', 'charged'),
    'frostflake_bloom': DamageComponent('combat1', 'param10', 'cryo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param13', 'none', 'attack', 'plunge'),
    # 冰莲出现与绽放使用同一个“技能伤害”倍率。
    'lotus': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
    'lotus_bloom': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
    'shard': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'lotus_duration': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'burst_duration': ('combat3', 'param2'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '山泽麟迹'
BURST_NAME = '降众天华'
A1_NAME = '唯此一心'
A4_NAME = '天地交泰'
TALENT_NAMES = {'combat1': '流天射术', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '饮露'
C2_NAME = '获麟'
C4_NAME = '西狩'
C6_NAME = '履虫'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
FROSTFLAKE_NAME = '霜华矢'
TERMS = {FROSTFLAKE_NAME: ('talents', 'combat1'), '冰莲': ('talents', 'combat2'), '冰灵珠': ('talents', 'combat3')}

A1_CRIT_RATE = 20
A1_DURATION = 5
A4_CRYO_BONUS = 20
C1_SHRED = 15
C1_DURATION = 6
C1_ENERGY = 2
C2_SKILL_CHARGES = 2
C4_BONUS = 5
C4_INTERVAL = 3
C4_MAX = 25
C4_LINGER = 3
C6_DURATION = 30

# 按帧战斗（gcsim）：冰莲第 13 帧出现、第 373 帧绽放，每次命中产 2 个冰元素微粒；冰灵珠自施放后第 122 帧起
# 每 18 帧落下一枚冰棱（8 帧后命中），共 50 枚。单目标时冰棱命中后标记敌人 1.45 秒，标记期间的冰棱随机落在
# 0.5~9.5 米的圆环内：每 5 枚中第 1 枚必中，其余按敌人碰撞圆（冰棱半径 2.5 + 敌人半径 2，敌人距中心 2.4 米）
# 占圆环面积的比例 (4.5² − 0.5²) / (9.5² − 0.5²) = 2/9 命中。天地交泰在每枚冰棱时给当前场上角色 1 秒加成。
BURST_START = 122
SHARD_INTERVAL = 18
SHARD_COUNT = 50
SHARD_MARK_CYCLE = 5
SHARD_RANDOM_HIT = 2 / 9
A4_LINGER_FRAMES = 60
C6_SKIP_FRAMES = 83


MECHANISMS = (
    {'id': 'character:ganyu.frostflake', 'name': FROSTFLAKE_NAME, 'phase': 'action',
     'condition': '二段蓄力重击', 'effect': '霜华矢命中伤害，之后霜华绽发再造成一次冰元素范围伤害',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:build_effects'},
    {'id': 'character:ganyu.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技', 'effect': '冰莲出现与绽放各造成一次冰元素伤害（嘲讽与耐久不模拟）',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:build_effects'},
    {'id': 'character:ganyu.burst', 'name': BURST_NAME, 'phase': 'periodic',
     'condition': '施放元素爆发', 'effect': '冰灵珠持续降下冰棱造成冰元素伤害；单目标命中规则见 definition',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:shard_tick'},
    {'id': 'character:ganyu.a1', 'name': A1_NAME, 'phase': 'before_hit',
     'condition': '突破一，霜华矢发射后 5 秒内再次发射', 'effect': '霜华矢与霜华绽发暴击率提高 20%',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:apply_hit_modifiers'},
    {'id': 'character:ganyu.a4', 'name': A4_NAME, 'phase': 'periodic',
     'condition': '突破四，每枚冰棱落下时', 'effect': '当时的场上角色冰元素伤害加成提高 20%，持续 1 秒（gcsim）',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:shard_tick'},
    {'id': 'character:ganyu.c1', 'name': C1_NAME, 'phase': 'after_hit',
     'condition': '一命，霜华矢或霜华绽发命中', 'effect': '敌人冰元素抗性降低 15%（6 秒），每次重击为甘雨恢复 2 点能量',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:after_hit'},
    {'id': 'character:ganyu.c2', 'name': C2_NAME, 'phase': 'battle',
     'condition': '二命', 'effect': '山泽麟迹可使用次数 +1',
     'implementation': 'gi_simulator.skills.ganyu.battle:charges'},
    {'id': 'character:ganyu.c4', 'name': C4_NAME, 'phase': 'buffs',
     'condition': '四命，冰灵珠领域内的敌人', 'effect': '受到的伤害提高 5%，每 3 秒再提高 5%，至多 25%；离开领域后保留 3 秒',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:collect_buffs'},
    {'id': 'character:ganyu.c6', 'name': C6_NAME, 'phase': 'action',
     'condition': '六命，施放山泽麟迹后 30 秒内的第一次霜华矢', 'effect': '无需蓄力（按帧战斗中前摇缩短 83 帧）',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:build_effects'},
    {'id': 'character:ganyu.expire', 'name': '甘雨状态到期', 'phase': 'expiry',
     'condition': '唯此一心、降众天华、四命或六命窗口结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.ganyu.mechanics:expire_ganyu'},
    {'id': 'character:ganyu.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.ganyu.definition:talent_level'},
)
