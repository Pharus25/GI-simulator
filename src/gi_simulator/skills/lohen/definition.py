"""洛恩：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import LOHEN
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = LOHEN.character_id
CONSTELLATION_ID = 12901
ENERGY_MAX = 60

# 奇谋状态下的普攻、重击、下落攻击倍率来自 combat2（param1..param11），
# 伤害类型仍为 normal / charged / plunge，元素转为冰元素（与 ellen.wiki 及本地描述一致）。
DEFINITION = CharacterDefinition.for_character(
    LOHEN,
    {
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
        'qimou_normal_attack_1': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'normal'),
        'qimou_normal_attack_2': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'normal'),
        'qimou_normal_attack_3': DamageComponent('combat2', 'param3', 'cryo', 'attack', 'normal'),
        'qimou_normal_attack_4': DamageComponent('combat2', 'param4', 'cryo', 'attack', 'normal'),
        'qimou_normal_attack_5_hit_1': DamageComponent('combat2', 'param5', 'cryo', 'attack', 'normal'),
        'qimou_normal_attack_5_hit_2': DamageComponent('combat2', 'param6', 'cryo', 'attack', 'normal'),
        'qimou_charged_attack': DamageComponent('combat2', 'param7', 'cryo', 'attack', 'charged'),
        'qimou_plunge_collision': DamageComponent('combat2', 'param9', 'cryo', 'attack', 'plunge'),
        'qimou_low_plunge': DamageComponent('combat2', 'param10', 'cryo', 'attack', 'plunge'),
        'qimou_high_plunge': DamageComponent('combat2', 'param11', 'cryo', 'attack', 'plunge'),
        'skill_etched': DamageComponent('combat2', 'param17', 'cryo', 'attack', 'skill'),
        'burst': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
        # 二命「破邪之刃」追加攻击：攻击力 500% 冰元素范围伤害
        'c2_blade': DamageComponent(
            None, None, 'cryo', 'attack', None,
            fixed_multiplier=500.0, name='破邪之刃',
        ),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'qimou_duration': ('combat2', 'param12'),
        'joy_normal_gain': ('combat2', 'param13'),
        'joy_charged_gain': ('combat2', 'param14'),
        'will_threshold_mult': ('combat2', 'param15'),
        'will_high_gain': ('combat2', 'param16'),
        'skill_will_bonus_per_point': ('combat2', 'param18'),
        'skill_cooldown': ('combat2', 'param19'),
        'burst_will_bonus_per_point': ('combat3', 'param2'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)

talent_level = DEFINITION.talent_level

NORMAL_NAME = '西风枪术·破誓'
SKILL_NAME = '奇兵诡出'
BURST_NAME = '裁罚遂成'
A1_NAME = '禁问的训诫'
A4_NAME = '戏言的杰作'
A3_NAME = '兴尽且去来'
TALENT_NAMES = {
    'combat1': NORMAL_NAME,
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
    'passive3': A3_NAME,
}

C1_NAME = '往昔微风，载满悲歌'
C2_NAME = '凡飞翔者，皆为靶标'
C3_NAME = '唯有锋刃，能愈此伤'
C4_NAME = '爱若流光，逝如欢歌'
C5_NAME = '无可窥探，无可质疑'
C6_NAME = '身沦魂销，唯余欢悦'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}

QIMOU_TERM = '奇谋'
JOY_TERM = '欢悦'
WILL_TERM = '争胜'
ETCHED_TERM = '镂骨彻心'
EXCITED_TERM = '乘兴'
BLADE_TERM = '破邪之刃'
TERMS = {
    QIMOU_TERM: ('talents', 'combat2'),
    JOY_TERM: ('talents', 'combat2'),
    WILL_TERM: ('talents', 'combat2'),
    ETCHED_TERM: ('talents', 'combat2'),
    EXCITED_TERM: ('talents', 'passive3'),
    BLADE_TERM: ('constellations', 'c2'),
}

# 机制数值常量（本地上游描述 + 游戏内术语说明）
QIMOU_DURATION = 13.0
JOY_MAX = 100
JOY_GAIN_CD = 0.1  # 每 0.1 秒至多通过普攻/重击命中获得一次欢悦
JOY_GAIN_CD_FRAMES = 6
ETCHED_MAX_CASTS = 3
ETCHED_HITS = 4
BURST_HITS = 6
BURST_QIMOU_EXTEND = 1.65

WILL_BASE_CAP = 100
WILL_BASE_GAIN = 1  # 未达到 1000% 基础攻击力阈值时每段获得 1 点争胜
WILL_GAIN_CD = 0.1  # 每名其他角色每 0.1 秒至多积攒一次争胜
WILL_GAIN_CD_FRAMES = 6

A1_THRESHOLD_RATIO = 30.0  # 3000% 基础攻击力
A1_EXTRA_WILL = 60

A4_ATK_PERCENT = 15.0
A4_DURATION = 8.0

A3_BASE_DURATION = 9.0
A3_EXTRA_DURATION = 6.0
A3_COOLDOWN = 18.0
A3_SKILL_LEVEL_BONUS = 1

C1_CAP_MULT = 3
C1_GAIN_MULT = 5

C2_BLADE_DURATION = 4.0
C2_BLADE_COOLDOWN = 4.0
C2_EM_BONUS = 200.0
C2_EM_DURATION = 8.0

C4_ENERGY_RESTORE = 15.0
C4_PENDING_DURATION = 15.0

C6_CRIT_DAMAGE = 175.0
C6_EXTRA_CASTS = 2
C6_QIMOU_EXTEND = 1.25
C6_EXTEND_COOLDOWN = 7.0

# ellen.wiki：奇谋中普攻/重击命中产 1 个冰微粒，冷却 2 秒（120 帧）
PARTICLE_COUNT = 1
PARTICLE_GATE_FRAMES = 120

# gcsim 未实现洛恩：普通五段长柄普攻与下落帧借用雷电将军（polearm 5-hit），重击/战技/爆发/特殊战技使用暂定默认值（timings.json 均标 provisional=true）。
MECHANISMS = (
    {'id': 'character:lohen.skill', 'name': SKILL_NAME, 'phase': 'action / resolve_action / battle adapter',
     'condition': '施放元素战技「奇兵诡出」',
     'effect': '切换至持续 13 秒的「奇谋」状态：普攻、重击与下落攻击转为冰元素伤害并改用战技倍率，普攻/重击命中积攒「欢悦」并产球',
     'implementation': 'gi_simulator.skills.lohen.mechanics:build_effects'},
    {'id': 'character:lohen.skill_etched', 'name': ETCHED_TERM, 'phase': 'action / before_hit / after_hit',
     'condition': '奇谋状态中「欢悦」达到 100 点且本次奇谋施放次数未达上限（基础 3 次）',
     'effect': '消耗全部欢悦与争胜造成 4 段冰元素战技伤害；每点「争胜」提升原本伤害 0.40%',
     'implementation': 'gi_simulator.skills.lohen.mechanics:build_effects'},
    {'id': 'character:lohen.will_to_win', 'name': WILL_TERM, 'phase': 'on_party_damage',
     'condition': '奇谋状态中，队伍中附近其他角色造成伤害（每名角色每 0.1 秒至多一次）',
     'effect': '单次伤害不低于洛恩基础攻击力 1000% 时获得 20 点争胜，否则获得 1 点，基础上限 100 点',
     'implementation': 'gi_simulator.skills.lohen.mechanics:on_party_damage'},
    {'id': 'character:lohen.burst', 'name': BURST_NAME, 'phase': 'action / before_hit',
     'condition': '施放元素爆发「裁罚遂成」',
     'effect': '消耗所有争胜造成 6 段冰元素爆发伤害，每点争胜提升原本伤害 0.40%；奇谋状态中施放时延长奇谋 1.65 秒',
     'implementation': 'gi_simulator.skills.lohen.mechanics:build_effects'},
    {'id': 'character:lohen.a1', 'name': A1_NAME, 'phase': 'on_party_damage',
     'condition': '突破一，奇谋状态中其他角色单次伤害不低于洛恩基础攻击力的 3000%',
     'effect': '为洛恩额外积攒 60 点争胜',
     'implementation': 'gi_simulator.skills.lohen.mechanics:on_party_damage'},
    {'id': 'character:lohen.a4', 'name': A4_NAME, 'phase': 'on_event / buffs',
     'condition': '突破四，奇谋状态中其他角色对敌人触发冰元素相关反应',
     'effect': '接下来 8 秒内该角色与洛恩的攻击力各提升 15%',
     'implementation': 'gi_simulator.skills.lohen.mechanics:on_event'},
    {'id': 'character:lohen.a3', 'name': A3_NAME, 'phase': 'action / skill_level_bonuses',
     'condition': '固有天赋「兴尽且去来」，施放元素战技后（每 18 秒至多一次）',
     'effect': '获得「乘兴」效果使战技等级提高 1 级，持续 9 秒；若队伍其他角色任一技能等级不低于洛恩战技等级，持续时间额外延长 6 秒',
     'implementation': 'gi_simulator.skills.lohen.mechanics:skill_level_bonuses'},
    {'id': 'character:lohen.c1', 'name': C1_NAME, 'phase': 'on_party_damage',
     'condition': '一命',
     'effect': '争胜上限提升至 300 点（300%），奇谋中其他角色造成伤害积攒的争胜提升至 500%',
     'implementation': 'gi_simulator.skills.lohen.mechanics:on_party_damage'},
    {'id': 'character:lohen.c2', 'name': C2_NAME, 'phase': 'after_hit / action / buffs',
     'condition': '二命，奇谋状态中镂骨彻心命中或施放元素爆发后 4 秒内（每 4 秒至多一次）',
     'effect': '获得「破邪之刃」：下次奇谋普攻或重击命中额外造成 500% 攻击力冰元素范围伤害，并使附近其他角色元素精通提升 200 点，持续 8 秒',
     'implementation': 'gi_simulator.skills.lohen.mechanics:after_hit'},
    {'id': 'character:lohen.c4', 'name': C4_NAME, 'phase': 'action',
     'condition': '四命',
     'effect': '奇谋中施放元素爆发时直接将争胜积攒至上限；切入奇谋时能量未满则回 15 点能量，已满则 15 秒内施放元素爆发后回 15 点能量',
     'implementation': 'gi_simulator.skills.lohen.mechanics:build_effects'},
    {'id': 'character:lohen.c6', 'name': C6_NAME, 'phase': 'action / before_hit / after_hit / buffs',
     'condition': '六命',
     'effect': '镂骨彻心命中或奇谋中施放元素爆发不消耗争胜且使欢悦回满；镂骨彻心与奇谋爆发暴伤 +175%；镂骨彻心最大次数 +2；下次镂骨彻心命中延长奇谋 1.25 秒（每 7 秒一次）',
     'implementation': 'gi_simulator.skills.lohen.mechanics:before_hit'},
    {'id': 'character:lohen.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受乘兴/队伍天赋加成',
     'effect': '战技在 3 命提升 3 级；爆发在 5 命提升 3 级；总等级封顶 15',
     'implementation': 'gi_simulator.skills.lohen.definition:talent_level'},
)
