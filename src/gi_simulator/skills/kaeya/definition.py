"""凯亚：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import KAEYA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = KAEYA.character_id
ENERGY_MAX = 60

TALENT_NAMES = {
    'combat1': '仪典剑术',
    'combat2': '霜袭',
    'combat3': '凛冽轮舞',
    'passive1': '冷血之剑',
    'passive2': '冰渊之心',
}
CONSTELLATION_NAMES = {
    'c1': '卓越的血脉',
    'c2': '无尽的霜舞',
    'c3': '凛冽的冰戏',
    'c4': '极寒的轻吻',
    'c5': '至冷的拥抱',
    'c6': '轮旋的冰凌',
}
TERMS = {
    '寒冰之棱': ('talents', 'combat3'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 机制数值常量（本地天赋/命座描述及 gcsim）
A1_HEAL_ATK_PERCENT = 15.0
A4_EXTRA_PARTICLES = 1
A4_MAX_EXTRA_PARTICLES = 2

C1_CRIT_RATE = 15.0

C2_EXTEND_SECONDS = 2.5
C2_MAX_DURATION = 15.0

C4_HP_THRESHOLD = 20.0
C4_SHIELD_HP_PERCENT = 30.0
C4_SHIELD_DURATION = 20.0
C4_ICD_SECONDS = 60.0

C6_ICICLE_COUNT = 4
BASE_ICICLE_COUNT = 3
C6_ENERGY_REFUND = 15.0

# 帧数据与产球（gcsim）
SKILL_TRIPLE_PARTICLE_CHANCE = 0.67
BURST_FIRST_HIT_FRAME = 53
BURST_ROTATION_FRAMES = 120
BURST_DURATION_FRAMES = 480
# gcsim Status.Add(burstKey, burstDuration + burstHitmark + 1): 第 533 帧仍触发最后一跳，C0-C5 共 13 跳、C6 共 17 跳
BURST_BASE_TICKS = 13
BURST_C6_TICKS = 17
BURST_C6_ENERGY_FRAME = 52

DEFINITION = CharacterDefinition.for_character(
    KAEYA,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'charged_attack_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        'charged_attack_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        'skill': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
        'icicle_tick': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'skill_cooldown': ('combat2', 'param2'),
        'burst_cooldown': ('combat3', 'param2'),
        'burst_duration': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)

MECHANISMS = (
    {
        'id': 'character:kaeya.skill',
        'name': '霜袭',
        'phase': 'build_effects / resolved',
        'condition': '施放元素战技',
        'effect': '造成 2U 冰元素战技伤害（无附着冷却），命中敌人产生 2 个（67% 概率 3 个）冰元素微粒',
        'implementation': 'gi_simulator.skills.kaeya.mechanics:cast_skill',
    },
    {
        'id': 'character:kaeya.a1',
        'name': '冷血之剑（突破一）',
        'phase': 'after_hit',
        'condition': '角色突破等级 ≥ 1 且霜袭命中敌人',
        'effect': '为凯亚恢复等同于攻击力 15% 的生命值',
        'implementation': 'gi_simulator.skills.kaeya.mechanics:after_hit',
    },
    {
        'id': 'character:kaeya.a4',
        'name': '冰渊之心（突破四）',
        'phase': 'battle_adapter',
        'condition': '角色突破等级 ≥ 4 且霜袭命中后敌人处于冻结状态',
        'effect': '额外产生 1 个冰元素微粒（单目标上限 1 个，一次霜袭至多 2 个）',
        'implementation': 'gi_simulator.skills.kaeya.battle:battle_adapter',
    },
    {
        'id': 'character:kaeya.burst',
        'name': '凛冽轮舞',
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素爆发',
        'effect': '召唤 3 枚（六命 4 枚）寒冰之棱围绕当前场上角色旋转，施放时锁定面板，第 53 帧起每 40 帧（六命 30 帧）造成 1U 冰元素爆发伤害（共 13 / 17 跳，标准附着冷却）',
        'implementation': 'gi_simulator.skills.kaeya.mechanics:cast_burst',
    },
    {
        'id': 'character:kaeya.c1',
        'name': '卓越的血脉（一命）',
        'phase': 'before_hit',
        'condition': '解锁一命，凯亚的普通攻击或重击命中受到冰元素或冻结影响的敌人',
        'effect': '该次普通攻击或重击暴击率提高 15%',
        'implementation': 'gi_simulator.skills.kaeya.mechanics:before_hit',
    },
    {
        'id': 'character:kaeya.c2',
        'name': '无尽的霜舞（二命）',
        'phase': 'not_simulated',
        'condition': '凛冽轮舞持续时间内击败敌人（单目标不模拟）',
        'effect': '持续时间延长 2.5 秒至多 15 秒；单目标模型下敌人不会被击败，该效果不模拟',
        'implementation': 'gi_simulator.skills.kaeya.mechanics:cast_burst',
    },
    {
        'id': 'character:kaeya.c4',
        'name': '极寒的轻吻（四命）',
        'phase': 'on_health_events',
        'condition': '解锁四命，凯亚受扣血后生命值低于 20% 且冷却就绪（60 秒一次）',
        'effect': '生成吸收量为生命值上限 30% 的冰元素护盾保护凯亚，持续 20 秒',
        'implementation': 'gi_simulator.skills.kaeya.mechanics:on_health_events',
    },
    {
        'id': 'character:kaeya.c6',
        'name': '轮旋的冰凌（六命）',
        'phase': 'build_effects / battle_adapter',
        'condition': '解锁六命并施放凛冽轮舞',
        'effect': '额外产生 1 枚寒冰之棱（共 4 枚，间隔 30 帧共 17 跳），并在消耗能量后第 52 帧返还 15 点元素能量',
        'implementation': 'gi_simulator.skills.kaeya.battle:battle_adapter',
    },
    {
        'id': 'character:kaeya.utility',
        'name': '隐藏的实力（固有天赋）',
        'phase': 'not_simulated',
        'condition': '队伍中自己的角色冲刺（体力消耗类天赋不模拟）',
        'effect': '冲刺体力消耗降低 20%（战斗引擎不模拟体力消耗）',
        'implementation': 'gi_simulator.skills.kaeya.mechanics:build_effects',
    },
)
