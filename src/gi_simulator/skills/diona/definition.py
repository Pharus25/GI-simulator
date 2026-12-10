"""迪奥娜：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import DIONA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = DIONA.character_id
ENERGY_MAX = 80

TALENT_NAMES = {
    'combat1': '猎人射术',
    'combat2': '猫爪冻冻',
    'combat3': '最烈特调',
    'passive1': '猫尾隐藏菜单',
    'passive2': '滑稽百出的醉相',
}
CONSTELLATION_NAMES = {
    'c1': '特调的余韵',
    'c2': '猫爪冰摇',
    'c3': '还、还要续杯？',
    'c4': '「酒业杀手」',
    'c5': '双份加冰',
    'c6': '猫尾打烊之时',
}
TERMS = {
    '冰气酒雾领域': ('talents', 'combat3'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
BURST_FIELD_NAME = '冰气酒雾领域'
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 机制数值常量（本地天赋/命座描述及 gcsim）
SKILL_TAP_PAWS = 2
SKILL_HOLD_PAWS = 5
SKILL_HOLD_SHIELD_BONUS = 1.75
SKILL_PARTICLE_CHANCE = 0.8
SKILL_SELF_AURA_FRAMES = 18  # 本地描述「短暂的冰元素附着」，暂定 0.3 秒（gcsim 未实现）

# 领域持续时间按本地描述 12.0 秒（720 帧）；gcsim burst.go 用 750 帧（12.5 秒），上游已有数值以本地为准。
BURST_START_FRAME = 58
BURST_FIELD_FRAMES = 720
BURST_TOTAL_FRAMES = BURST_START_FRAME + BURST_FIELD_FRAMES
BURST_TICK_FIRST_FRAME = BURST_START_FRAME + 120
BURST_TICK_INTERVAL_FRAMES = 120
BURST_TICK_COUNT = 6

C1_ENERGY = 15.0
C2_SKILL_DMG_BONUS = 15.0
C2_SHIELD_BONUS = 0.15

C6_CHECK_FIRST_FRAME = BURST_START_FRAME + 30
C6_CHECK_END_FRAME = BURST_TOTAL_FRAMES
C6_CHECK_INTERVAL_FRAMES = 30
C6_BUFF_DURATION_SECONDS = 2.0
C6_HP_THRESHOLD = 0.5
C6_EM_BONUS = 200.0
C6_INCOMING_HEAL_BONUS = 30.0

# 帧数据、附着与动作参数（gcsim）
DEFAULT_TRAVEL = 10
AIMED_HITMARKS = {0: 15, 1: 86}
AIMED_DURATIONS = {0: 23, 1: 94}
AIMED_C4_HITMARK = 50
AIMED_C4_DURATION = 58

NORMAL_HITMARKS = (19, 11, 21, 10, 38)
SKILL_TAP_HITMARK = 5
SKILL_HOLD_HITMARK = 29
SKILL_TAP_CD_FRAMES = 360.0
SKILL_HOLD_CD_FRAMES = 900.0

NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel', 'weakspot'))
SKILL_PARAMS = frozenset(('hold', 'travel'))

DEFINITION = CharacterDefinition.for_character(
    DIONA,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'aimed_shot': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
        'charged_attack': DamageComponent('combat1', 'param8', 'cryo', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        'icy_paw': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
        'burst_initial': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
        'burst_field': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'shield_hp_ratio': ('combat2', 'param2'),
        'shield_flat': ('combat2', 'param3'),
        'skill_tap_cooldown': ('combat2', 'param4'),
        'skill_hold_cooldown': ('combat2', 'param5'),
        'shield_duration_per_paw': ('combat2', 'param6'),
        'burst_heal_hp_ratio': ('combat3', 'param3'),
        'burst_heal_flat': ('combat3', 'param4'),
        'burst_cooldown': ('combat3', 'param5'),
        'burst_energy': ('combat3', 'param6'),
        'burst_duration': ('combat3', 'param7'),
    },
)

MECHANISMS = (
    {
        'id': 'character:diona.aimed_shot',
        'name': '瞄准射击',
        'phase': 'build_effects / battle_adapter',
        'condition': '进行未蓄力（hold=0）或满蓄力（hold=1）瞄准射击',
        'effect': '造成物理（hold=0）或 1U 冰元素（hold=1，标准 ICD）重击伤害',
        'implementation': 'gi_simulator.skills.diona.mechanics:build_effects',
    },
    {
        'id': 'character:diona.skill',
        'name': '猫爪冻冻',
        'phase': 'build_effects / battle_adapter',
        'condition': '点按（2 只）或长按（5 只）施放元素战技，猫爪命中敌人',
        'effect': '第 0 帧锁定面板造成 1U 冰元素战技伤害（标准 ICD）；每只猫爪命中 80% 概率产 1 颗冰元素微粒、生成或延长基于生命值上限的冰元素护盾（长按吸收量提高 75%）并附着短暂自身冰元素',
        'implementation': 'gi_simulator.skills.diona.mechanics:build_effects',
    },
    {
        'id': 'character:diona.burst',
        'name': '最烈特调',
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素爆发，并在第 58 帧展开冰气酒雾领域（持续至第 778 帧）',
        'effect': '第 0 帧锁定面板造成初始 1U 冰元素爆发伤害，之后第 178～778 帧每 2 秒共 6 次造成领域 1U 冰元素爆发伤害（共用标准 ICD）并治疗当前场上角色',
        'implementation': 'gi_simulator.skills.diona.mechanics:build_effects',
    },
    {
        'id': 'character:diona.a1',
        'name': '猫尾隐藏菜单（突破一）',
        'phase': 'documentation_only',
        'condition': '处于猫爪冻冻护盾保护下',
        'effect': '移动速度提升 10%、体力消耗降低 10%（移速与体力不模拟）',
        'implementation': 'gi_simulator.skills.diona.mechanics:build_effects',
    },
    {
        'id': 'character:diona.a4',
        'name': '滑稽百出的醉相（突破四）',
        'phase': 'documentation_only',
        'condition': '敌人进入最烈特调领域',
        'effect': '攻击力降低 10%，持续 15 秒（敌人伤害输出不模拟）',
        'implementation': 'gi_simulator.skills.diona.mechanics:build_effects',
    },
    {
        'id': 'character:diona.c1',
        'name': '特调的余韵（一命）',
        'phase': 'battle_adapter',
        'condition': '解锁一命且最烈特调领域效果结束（第 778 帧）',
        'effect': '为迪奥娜恢复 15 点元素能量（不受元素充能效率影响）',
        'implementation': 'gi_simulator.skills.diona.battle:battle_adapter',
    },
    {
        'id': 'character:diona.c2',
        'name': '猫爪冰摇（二命）',
        'phase': 'before_hit / build_effects',
        'condition': '解锁二命',
        'effect': '猫爪冻冻造成的伤害提高 15%，护盾吸收量提高 15%（联机其他角色 50% 护盾不模拟）',
        'implementation': 'gi_simulator.skills.diona.mechanics:before_hit',
    },
    {
        'id': 'character:diona.c4',
        'name': '「酒业杀手」（四命）',
        'phase': 'battle_adapter',
        'condition': '解锁四命且处于最烈特调领域内进行满蓄力瞄准射击',
        'effect': '蓄力出手帧由 86 帧缩短至 50 帧（总动作帧 94 → 58）',
        'implementation': 'gi_simulator.skills.diona.battle:battle_adapter',
    },
    {
        'id': 'character:diona.c6',
        'name': '猫尾打烊之时（六命）',
        'phase': 'battle_adapter / build_effects',
        'condition': '解锁六命且当前场上角色处于最烈特调领域内（每 0.5 秒检查，持续 2 秒）',
        'effect': '当前生命值 > 50% 时元素精通提升 200；≤ 50% 时受治疗加成提升 30%',
        'implementation': 'gi_simulator.skills.diona.battle:battle_adapter',
    },
)
