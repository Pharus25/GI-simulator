"""罗莎莉亚：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import ROSARIA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = ROSARIA.character_id
ENERGY_MAX = 60

TALENT_NAMES = {
    'combat1': '教会枪术',
    'combat2': '噬罪的告解',
    'combat3': '终命的圣礼',
    'passive1': '聆听忏悔的幽影',
    'passive2': '暗中支援的黯色',
}
CONSTELLATION_NAMES = {
    'c1': '罪之导引',
    'c2': '无福之地',
    'c3': '告解之仪',
    'c4': '苦痛恩典',
    'c5': '临终祈礼',
    'c6': '代行裁判',
}
TERMS = {
    '冰枪': ('talents', 'combat3'),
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
A1_CRIT_RATE = 12.0
A1_DURATION = 5.0

A4_CRIT_SHARE_RATIO = 0.15
A4_CRIT_SHARE_CAP = 15.0
A4_DURATION = 10.0

C1_NORMAL_DMG_BONUS = 10.0
C1_ATK_SPEED = 0.10
C1_DURATION = 4.0

C2_EXTRA_DURATION = 4.0
C4_ENERGY = 5.0

C6_PHYS_RES_SHRED = 20.0
C6_DURATION = 10.0

# 爆发周期：第 56 帧立起冰枪并锁定面板，之后每 2 秒（120 帧）一跳；
# gcsim 冰枪持续 510 帧（8.5 秒），二命延长 240 帧至 750 帧（12.5 秒），分别产生 4 跳和 6 跳。
BURST_BASE_DURATION = 8.0
BURST_TICKS = 4
C2_EXTRA_TICKS = 2
BURST_LANCE_LAND_FRAME = 56
BURST_TICK_INTERVAL = 2.0
BURST_FIRST_TICK_DELAY = (BURST_LANCE_LAND_FRAME + 120) / 60

SKILL_PARAMS = frozenset(('nobehind',))

DEFINITION = CharacterDefinition.for_character(
    ROSARIA,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_5_hit_1': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'normal_attack_5_hit_2': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        'skill_hit_1': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
        'skill_hit_2': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
        'burst_hit_1': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
        'burst_hit_2': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
        'lance_dot': DamageComponent('combat3', 'param3', 'cryo', 'attack', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'skill_cooldown': ('combat2', 'param3'),
        'burst_duration': ('combat3', 'param4'),
        'burst_cooldown': ('combat3', 'param5'),
        'burst_energy': ('combat3', 'param6'),
    },
)

MECHANISMS = (
    {
        'id': 'character:rosaria.skill',
        'name': '噬罪的告解',
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素战技',
        'effect': '造成两段 1U 冰元素战技伤害（无附着冷却），第二段命中敌人产生 3 个冰元素微粒',
        'implementation': 'gi_simulator.skills.rosaria.mechanics:build_effects',
    },
    {
        'id': 'character:rosaria.burst',
        'name': '终命的圣礼',
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素爆发',
        'effect': '造成两段 1U 冰元素爆发伤害，第 56 帧立起冰枪并锁定面板，每 2 秒造成 1U 冰元素爆发伤害（基础 8 秒共 4 跳，均无附着冷却）',
        'implementation': 'gi_simulator.skills.rosaria.mechanics:build_effects',
    },
    {
        'id': 'character:rosaria.a1',
        'name': '聆听忏悔的幽影（突破一）',
        'phase': 'after_hit',
        'condition': '角色突破等级 ≥ 1 且战技首段从敌人背后命中（nobehind != 1）',
        'effect': '罗莎莉亚自身暴击率提高 12%，持续 5 秒',
        'implementation': 'gi_simulator.skills.rosaria.mechanics:after_hit',
    },
    {
        'id': 'character:rosaria.a4',
        'name': '暗中支援的黯色（突破四）',
        'phase': 'build_effects',
        'condition': '角色突破等级 ≥ 4 且施放终命的圣礼',
        'effect': '基于罗莎莉亚自身非 Extra 暴击率的 15%，提高除自身外队伍中所有角色的暴击率，至多提高 15%，持续 10 秒',
        'implementation': 'gi_simulator.skills.rosaria.mechanics:build_effects',
    },
    {
        'id': 'character:rosaria.passive3',
        'name': '夜行（固有天赋）',
        'phase': 'not_simulated',
        'condition': '夜间（18时至6时）在非秘境/深渊环境中',
        'effect': '队伍中自己的角色移动速度提高 10%（移速不模拟）',
        'implementation': 'gi_simulator.skills.rosaria.mechanics:initialize_state',
    },
    {
        'id': 'character:rosaria.c1',
        'name': '罪之导引（一命）',
        'phase': 'after_hit / battle_adapter',
        'condition': '解锁一命且罗莎莉亚在前台攻击造成暴击',
        'effect': '自身普通攻击伤害提高 10%（实时读取）、普通攻击速度提高 10%，持续 4 秒；'
                  '攻速只作用于在上一段普通攻击动画内开始的下一段普通攻击（gcsim 的普通攻击状态，首段不加速）',
        'snapshot': 'live',
        'implementation': 'gi_simulator.skills.rosaria.mechanics:after_hit',
    },
    {
        'id': 'character:rosaria.c2',
        'name': '无福之地（二命）',
        'phase': 'build_effects / battle_adapter',
        'condition': '解锁二命',
        'effect': '终命的圣礼创造的冰枪持续时间延长 4 秒（共 6 跳）',
        'implementation': 'gi_simulator.skills.rosaria.battle:battle_adapter',
    },
    {
        'id': 'character:rosaria.c4',
        'name': '苦痛恩典（四命）',
        'phase': 'after_hit',
        'condition': '解锁四命且罗莎莉亚在前台施放噬罪的告解造成暴击（每次施放至多 1 次）',
        'effect': '为罗莎莉亚自己恢复 5 点元素能量',
        'implementation': 'gi_simulator.skills.rosaria.mechanics:after_hit',
    },
    {
        'id': 'character:rosaria.c6',
        'name': '代行裁判（六命）',
        'phase': 'after_hit',
        'condition': '解锁六命且终命的圣礼命中敌人',
        'effect': '使敌人的物理抗性降低 20%，持续 10 秒',
        'implementation': 'gi_simulator.skills.rosaria.mechanics:after_hit',
    },
)
