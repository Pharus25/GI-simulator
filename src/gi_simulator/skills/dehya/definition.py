"""迪希雅：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import DEHYA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = DEHYA.character_id

DEFINITION = CharacterDefinition.for_character(
    DEHYA,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
        'charged_attack_final': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        'skill_initial': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
        'skill_recast': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill'),
        'skill_field': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill'),
        'flame_manes_fist': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
        'incineration_drive': DamageComponent('combat3', 'param3', 'pyro', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'skill_field_hp': ('combat2', 'param4'),
        'skill_mitigation': ('combat2', 'param5'),
        'redmanes_blood_cap': ('combat2', 'param6'),
        'skill_duration': ('combat2', 'param7'),
        'skill_cooldown': ('combat2', 'param8'),
        'burst_punch_hp': ('combat3', 'param2'),
        'burst_kick_hp': ('combat3', 'param4'),
        'burst_duration': ('combat3', 'param5'),
        'burst_cooldown': ('combat3', 'param6'),
        'burst_energy': ('combat3', 'param7'),
    },
)

TALENT_NAMES = {
    'combat1': '拂金剑斗术',
    'combat2': '熔铁流狱',
    'combat3': '炎啸狮子咬',
    'passive1': '不吝佑助',
    'passive2': '崇诚之真',
}
CONSTELLATION_NAMES = {
    'c1': '皎洁之火铓辉灿漫',
    'c2': '净沙利刃明映万乘',
    'c4': '服膺誓禁恪守无失',
    'c6': '燎燃利爪裂帛斫金',
}
TERMS = {
    '净焰剑狱': ('talents', 'combat2'),
    '剑域炽焰': ('talents', 'combat2'),
    '赤鬃之血': ('talents', 'combat2'),
    '炽鬃拳': ('talents', 'combat3'),
    '焚落踢': ('talents', 'combat3'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
FIELD_TERM = '净焰剑狱'
RECAST_TERM = '剑域炽焰'
REDMANES_BLOOD_TERM = '赤鬃之血'
FIST_TERM = '炽鬃拳'
KICK_TERM = '焚落踢'
A1_NAME = '不吝佑助'
A4_NAME = '崇诚之真'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

SKILL_DURATION = 12.0
SKILL_DURATION_FRAMES = 720
SKILL_ICD = 2.5
SKILL_ICD_FRAMES = 150
SKILL_HITMARK = 20
SKILL_RECAST_HITMARK = 40
SANCTUM_PICKUP_EXT_FRAMES = 24
FIELD_DELAY_FRAMES = 2
FIELD_PARTICLE_COUNT = 1

REDMANES_BLOOD_DURATION = 10.0
REDMANES_BLOOD_TICK_RATIO = 0.1
REDMANES_BLOOD_TICK_INTERVAL = 1.0

A1_REDUCTION_MULT = 0.6
A1_REDUCTION_DURATION = 6.0
A1_ICD = 2.0
A1_GOLD_FORGED_DURATION = 9.0
A1_GOLD_FORGED_ICD = 18.0

A4_HP_THRESHOLD = 0.4
A4_INITIAL_HEAL = 0.2
A4_DOT_HEAL = 0.06
A4_DOT_COUNT = 5
A4_DOT_INTERVAL = 2.0
A4_ICD = 20.0

C1_HP_BONUS = 20.0
C1_SKILL_HP_RATIO = 0.036
C1_BURST_HP_RATIO = 0.06

C2_EXTEND_DURATION = 6.0
C2_EXTEND_FRAMES = 360
C2_DAMAGE_BONUS = 50.0

C4_ENERGY = 1.5
C4_HEAL_RATIO = 0.025
C4_ICD = 0.2
C4_ICD_FRAMES = 12

C6_CRIT_RATE = 10.0
C6_CRIT_DMG_PER_STACK = 15.0
C6_MAX_STACKS = 4
C6_EXTEND_DURATION = 0.5
C6_EXTEND_FRAMES = 30
C6_ICD = 0.2
C6_ICD_FRAMES = 12

BURST_WINDUP_FRAMES = 105
BURST_DURATION_FRAMES = 246
BURST_PUNCH_SLOW_FRAMES = 50
BURST_PUNCH_HITMARKS = (30, 30, 28, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27, 27)
BURST_KICK_HITMARK = 46
BURST_DASH_FRAMES = 7
JUMP_KICK_WINDOW_FRAMES = 17
COORDINATED_DELAY_FRAMES = 22

MECHANISMS = (
    {
        'id': 'character:dehya.skill',
        'name': '熔铁流狱 · 净焰剑狱',
        'phase': 'build_effects',
        'condition': '施放元素战技且场上无自己的净焰剑狱时',
        'effect': '造成火元素范围伤害并产生持续 12 秒的净焰剑狱领域；领域存在时队友攻击命中敌人每 2.5 秒触发 1 次协同火伤（攻击力+生命值上限倍率）并产生 1 颗火微粒',
        'implementation': 'gi_simulator.skills.dehya.mechanics:build_effects',
    },
    {
        'id': 'character:dehya.skill_recast',
        'name': '熔铁流狱 · 剑域炽焰',
        'phase': 'build_effects',
        'condition': '净焰剑狱存在期间首次再次施放战技',
        'effect': '收回净焰剑狱并造成火元素范围伤害，随后重新放置继承剩余时间（额外延长 0.4 秒）的领域',
        'implementation': 'gi_simulator.skills.dehya.mechanics:build_effects',
    },
    {
        'id': 'character:dehya.redmanes_blood',
        'name': '赤鬃之血',
        'phase': 'on_health_events',
        'condition': '领域内当前场上角色受到外部伤害且赤鬃之血未达 200% 生命上限时',
        'effect': '按战技等级消解部分伤害转入赤鬃之血，由迪希雅在 10 秒内分摊承受',
        'implementation': 'gi_simulator.skills.dehya.mechanics:mitigate_damage',
    },
    {
        'id': 'character:dehya.burst',
        'name': '炎啸狮子咬',
        'phase': 'build_effects',
        'condition': '施放元素爆发',
        'effect': '收回净焰剑狱并在 105 帧前摇后进入持续 4.1 秒的炽炎狮子状态，连续挥出炽鬃拳（攻击力+生命值上限倍率），结束时施放焚落踢并重新放置领域；期间普攻/战技触发炎咆连打加速挥拳',
        'implementation': 'gi_simulator.skills.dehya.mechanics:build_effects',
    },
    {
        'id': 'character:dehya.a1',
        'name': A1_NAME,
        'phase': 'build_effects',
        'condition': '突破 1 以上，通过剑域炽焰或炎啸狮子咬回收净焰剑狱',
        'effect': '6 秒内来自赤鬃之血的伤害降低 60%（每 2 秒至多触发一次）；施放净焰昂藏后 9 秒内赋予全队熔金铸躯状态',
        'implementation': 'gi_simulator.skills.dehya.mechanics:trigger_a1_reduction',
    },
    {
        'id': 'character:dehya.a4',
        'name': A4_NAME,
        'phase': 'on_health_events',
        'condition': '突破 4 以上，迪希雅生命值低于 40%',
        'effect': '立即恢复 20% 生命值上限，并在接下来 10 秒内每 2 秒恢复 6% 生命值上限（每 20 秒至多触发一次）',
        'implementation': 'gi_simulator.skills.dehya.mechanics:trigger_a4_heal',
    },
    {
        'id': 'character:dehya.c1',
        'name': C1_NAME,
        'phase': 'buffs',
        'condition': '解锁 1 命',
        'effect': '生命值上限提升 20%；熔铁流狱伤害提高 3.6% 生命值上限，炎啸狮子咬伤害提高 6% 生命值上限',
        'implementation': 'gi_simulator.skills.dehya.mechanics:collect_buffs',
    },
    {
        'id': 'character:dehya.c2',
        'name': C2_NAME,
        'phase': 'build_effects',
        'condition': '解锁 2 命',
        'effect': '剑域炽焰重放的领域持续时间延长 6 秒；领域内当前场上角色受击时下次协同攻击伤害提升 50%',
        'implementation': 'gi_simulator.skills.dehya.mechanics:build_effects',
    },
    {
        'id': 'character:dehya.c4',
        'name': C4_NAME,
        'phase': 'after_hit',
        'condition': '解锁 4 命，炽鬃拳或焚落踢命中敌人',
        'effect': '恢复 1.5 点元素能量并恢复 2.5% 生命值上限，每 0.2 秒至多触发一次',
        'implementation': 'gi_simulator.skills.dehya.mechanics:after_hit',
    },
    {
        'id': 'character:dehya.c6',
        'name': C6_NAME,
        'phase': 'before_hit',
        'condition': '解锁 6 命',
        'effect': '炎啸狮子咬暴击率提升 10%；炽鬃拳暴击后使爆发暴伤提升 15% 且持续时间延长 0.5 秒（0.2 秒冷却，至多 4 层 +60% 暴伤与 +2 秒）',
        'implementation': 'gi_simulator.skills.dehya.mechanics:after_hit',
    },
)
