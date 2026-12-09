"""瓦列里：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import VALERIY
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = VALERIY.character_id
ENERGY_MAX = 60

# 普攻、普通重击与下落攻击为物理伤害；特殊重击「臼炮直射·抵近轰击」、战技与爆发为雷元素伤害。
DEFINITION = CharacterDefinition.for_character(VALERIY, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'none', 'attack', 'charged'),
    'mortar_shot': DamageComponent('combat1', 'param5', 'electro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param13', 'none', 'attack', 'plunge'),
    'skill_damage': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'burst_initial': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'salvo_tick': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst'),
}, talent_upgrades={'combat1': 3, 'combat2': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param6'),
    'directive_electro_bonus': ('combat1', 'param7'),
    'directive_stellar_bonus': ('combat1', 'param8'),
    'directive_stacks': ('combat1', 'param9'),
    'directive_duration': ('combat1', 'param10'),
    'shield_atk_ratio': ('combat2', 'param2'),
    'shield_flat': ('combat2', 'param3'),
    'shield_duration': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

NORMAL_NAME = '近卫战法·盾剑攻斥'
SKILL_NAME = '攻势防御·堡垒骤进'
BURST_NAME = '火力焦点·雷霰急袭'
A1_NAME = '与徐进弹幕为伴'
A4_NAME = '向防线缺口突击'
PASSIVE3_NAME = '极寒应变惯性'
TALENT_NAMES = {
    'combat1': NORMAL_NAME,
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
    'passive3': PASSIVE3_NAME,
}

C1_NAME = '持续压制的时序'
C2_NAME = '伴随冲阵的队型'
C3_NAME = '白刃对决的戒备'
C4_NAME = '不惧折损的韧性'
C5_NAME = '分割歼灭的专意'
C6_NAME = '穿透敌阵的威能'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c3': C3_NAME, 'c4': C4_NAME, 'c5': C5_NAME, 'c6': C6_NAME}

DIRECTIVE_NAME = '攻斥指令'
SHIELD_NAME = '蓄雷护盾'
MORTAR_NAME = '臼炮直射·抵近轰击'
SALVO_NAME = '雷霰重弹'
TERMS = {
    '冲击势能': ('talents', 'combat1'),
    MORTAR_NAME: ('talents', 'combat1'),
    SHIELD_NAME: ('talents', 'combat2'),
    SALVO_NAME: ('talents', 'combat3'),
    DIRECTIVE_NAME: ('talents', 'passive2'),
}

# 资源与天赋常量
IMPACT_MOMENTUM_MAX = 100.0  # 游戏内术语说明（冲击势能词条）
SPECIAL_CA_THRESHOLD = 40.0
NA_TO_MORTAR_WINDOW = 0.8  # 游戏内术语说明（臼炮直射·抵近轰击词条）：施放 E/Q 后 0.8 秒内普攻转为特殊重击
SKILL_MOMENTUM_GAIN = 40.0
A1_MOMENTUM_GAIN = 5.0
A1_MOMENTUM_CAP = 80.0
A4_RADIANCE_BONUS_PER_MOMENTUM = 0.009
A4_NORMAL_BONUS_PER_MOMENTUM = 0.003

# 命座常量
C1_BASE_ENERGY = 6.0
C1_STEP_MOMENTUM = 10.0
C1_STEP_ENERGY = 1.5
C1_MAX_ENERGY = 15.0
C1_COOLDOWN = 15.0
C1_FIRST_SKILL_EXTRA_RATIO = 1.5
C2_EM = 100
C2_EM_DURATION = 18.0
C2_SHIELD_ATK_PER_OVERFLOW = 0.08
C2_MAX_OVERFLOW_CONVERTED = 20.0
C4_MAX_BONUS = 30.0
C4_GAIN_EFFICIENCY = 1.3
C4_A1_MOMENTUM_CAP = 104.0
C6_DAMAGE_BONUS = 100
C6_DEBUFF_DURATION = 7.0
C6_ELECTRO_CRIT_RATE = 10
C6_STELLAR_CRIT_DAMAGE = 40

# 附着、产球与按帧战斗参数
# 普攻/重击帧数借用 gcsim 同体型单手剑角色凯亚（前3段），战技/爆发借用夏沃蕾（provisional=true）。
# ellen.wiki：臼炮直射·抵近轰击 1U 独立，E 1U 独立产 3 球，Q 释放 1U 独立，雷霰重弹 1U / 2s。
SKILL_PARTICLES = 3
SALVO_ICD_FRAMES = 120
SALVO_FIRST_FRAME = 60  # 未查到雷霰重弹首跳延迟，使用默认值（provisional=true）
SALVO_INTERVAL_FRAMES = 60  # 未查到雷霰重弹间隔，使用默认值（provisional=true）

MECHANISMS = (
    {'id': 'character:valeriy.momentum', 'name': '冲击势能与特殊重击', 'phase': 'action / battle resolve',
     'condition': '战技获得 40 点冲击势能；重击时（或施放战技/爆发后 0.8 秒内的普攻）冲击势能不少于 40 点',
     'effect': '消耗全部冲击势能改为施放「臼炮直射·抵近轰击」（雷元素重击伤害），并获得 15 层持续 18 秒的「攻斥指令」',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:build_effects'},
    {'id': 'character:valeriy.directive', 'name': DIRECTIVE_NAME, 'phase': 'before_hit',
     'condition': '当前场上角色的普攻、重击、下落、战技或爆发命中（非辉映时为普通雷伤，辉映·星超导时为直接星超导雷伤）',
     'effect': '消耗 1 层攻斥指令，按瓦列里实时攻击力提高本次伤害的基础伤害',
     'snapshot': 'live',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:apply_directive_hit'},
    {'id': 'character:valeriy.shield', 'name': SHIELD_NAME, 'phase': 'action',
     'condition': '施放元素战技',
     'effect': '展开基于瓦列里攻击力的雷元素护盾（对雷伤 250% 吸收），持续 18 秒',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:cast_skill'},
    {'id': 'character:valeriy.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发',
     'effect': '造成雷元素范围伤害并持续 12 秒降下雷霰重弹（快照面板）',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:cast_burst'},
    {'id': 'character:valeriy.a1', 'name': A1_NAME, 'phase': 'battle observe_hit',
     'condition': '突破一，雷霰重弹下坠期间，当前场上其他角色的雷元素攻击命中敌人',
     'effect': '瓦列里获得 5 点冲击势能，每次爆发至多 80 点（四命 104 点）',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:trigger_a1'},
    {'id': 'character:valeriy.a4', 'name': A4_NAME, 'phase': 'before_hit / prepare_reaction_damage',
     'condition': '突破四，攻斥指令生效时',
     'effect': '依据特殊重击消耗的冲击势能进一步提升攻斥指令加成：辉映·星超导时每点 +0.9% 攻击力，否则 +0.3%',
     'snapshot': 'live',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:directive_attack_ratio'},
    {'id': 'character:valeriy.radiance', 'name': PASSIVE3_NAME, 'phase': 'battle adapter',
     'condition': '处于极星辉域中',
     'effect': '瓦列里进入辉映·星超导状态',
     'implementation': 'gi_simulator.skills.valeriy.battle:sync_radiance'},
    {'id': 'character:valeriy.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命，首次施放战技；或进行特殊重击（每 15 秒一次）',
     'effect': '首次战技额外获得 150% 冲击势能（×2.5）；特殊重击恢复 6 点能量，超过 40 点部分每 10 点额外恢复 1.5 点，至多 15 点',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:cast_special_charged'},
    {'id': 'character:valeriy.c2', 'name': C2_NAME, 'phase': 'action / momentum overflow',
     'condition': '二命，施放战技后 18 秒；或护盾庇护下冲击势能溢出',
     'effect': '全队元素精通 +100；溢出的冲击势能转为护盾吸收量（每点 +8% 攻击力，至多转化 20 点）',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:gain_momentum'},
    {'id': 'character:valeriy.c4', 'name': C4_NAME, 'phase': 'momentum',
     'condition': '四命',
     'effect': '冲击势能上限 +30（至 130）、获取效率 +30%；突破一每次爆发获取上限提升至 104 点',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:momentum_cap'},
    {'id': 'character:valeriy.c6', 'name': C6_NAME, 'phase': 'before_hit / after_hit / prepare_reaction_damage',
     'condition': '六命，特殊重击与雷霰重弹自身及其命中后的 7 秒内',
     'effect': '特殊重击与雷霰重弹伤害 +100%；命中后 7 秒内敌人受到雷元素伤害暴击率 +10%，星超导反应伤害暴击伤害 +40%',
     'implementation': 'gi_simulator.skills.valeriy.mechanics:apply_c6_hit'},
    {'id': 'character:valeriy.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座或队伍天赋加成',
     'effect': '普攻在 3 命提升 3 级；战技在 5 命提升 3 级；总等级封顶 15',
     'implementation': 'gi_simulator.skills.valeriy.definition:talent_level'},
    # 非战斗探索天赋「冰原行动情报」（至冬探索派遣奖励 +25%）不模拟。
)
