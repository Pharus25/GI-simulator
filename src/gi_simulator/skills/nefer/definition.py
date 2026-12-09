"""奈芙尔：身份、语义参数与机制索引；导入时不读取资源。

未查到的机制/帧数说明（按 AGENTS.md 使用默认值并注释）：
- 幻戏消耗草露数量：本地描述未写明，参考 KQM/Wiki 按每次 1 枚草露。
- 伪秘之帷持续时间：本地描述未写明基础时长（二命写明延长 5 秒），参考 KQM/Wiki 为 9 秒（二命 14 秒）；未查到突破一属性表官方数值来源，作为默认值。
- 伪秘之帷每层增伤：每层 +8%（3 层 +24%，二命 5 层 +40% 对应二命描述“至多使幻戏造成原本 140% 的伤害”）。
- 突破二「尘沙的女儿」蛇行额外提供草露速率：本地描述与 KQM 未给出精确数值，使用默认值基准 2.5 秒/枚（150 帧，与常规草露一致），受超过 500 精通的部分及四命加速影响。
- 动作帧数：gcsim 未实现奈芙尔，普攻/重击/战技/爆发帧数借用 gcsim 法器角色（lauma / nahida），均标记 provisional=true。
- 探索天赋「金室的密谋」（挪德卡莱 20 小时探索派遣奖励 +25%）与战斗无关，不实现。
"""
from gi_simulator.catalog.characters import NEFER
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = NEFER.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(NEFER, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'dendro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'dendro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'dendro', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'dendro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'dendro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'dendro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'dendro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'dendro', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
    'phantasm_self_1': DamageComponent('combat2', 'param5', 'dendro', 'attack', 'charged'),
    'phantasm_self_2': DamageComponent('combat2', 'param7', 'dendro', 'attack', 'charged'),
    'phantasm_shade_1': DamageComponent('combat2', 'param9', 'dendro', 'elemental_mastery', None),
    'phantasm_shade_2': DamageComponent('combat2', 'param10', 'dendro', 'elemental_mastery', None),
    'phantasm_shade_3': DamageComponent('combat2', 'param11', 'dendro', 'elemental_mastery', None),
    'c6_phantasm_self_2': DamageComponent(
        None, None, 'dendro', 'elemental_mastery', None, fixed_multiplier=85, name='幻戏自身二段·月绽放'
    ),
    'c6_phantasm_extra': DamageComponent(
        None, None, 'dendro', 'elemental_mastery', None, fixed_multiplier=120, name='幻戏终结·月绽放'
    ),
    'burst_1': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst'),
    'burst_2': DamageComponent('combat3', 'param3', 'dendro', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'slither_stamina_per_sec': ('combat1', 'param6'),
    'charged_stamina': ('combat1', 'param7'),
    'shadow_dance_charged_stamina': ('combat1', 'param11'),
    'skill_mastery': ('combat2', 'param2'),
    'phantasm_charges': ('combat2', 'param3'),
    'shadow_dance_duration': ('combat2', 'param4'),
    'phantasm_self_1_mastery': ('combat2', 'param6'),
    'phantasm_self_2_mastery': ('combat2', 'param8'),
    'skill_cooldown': ('combat2', 'param12'),
    'burst_1_mastery': ('combat3', 'param2'),
    'burst_2_mastery': ('combat3', 'param4'),
    'burst_veil_bonus': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param6'),
    'burst_energy': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '弈术·千夜一舞'
BURST_NAME = '圣约·真眸幻戏'
A1_NAME = '月下的豪赌'
A4_NAME = '尘沙的女儿'
LUNAR_PASSIVE_NAME = '月兆祝赐·廊下暮影'
TALENT_NAMES = {
    'combat1': '游虵吐信',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
    'passive3': LUNAR_PASSIVE_NAME,
}
C1_NAME = '谋篇乃成败之始'
C2_NAME = '明察为筹算之先'
C4_NAME = '眩惑入谜局之网'
C6_NAME = '决胜于逆转之时'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}

SHADOW_DANCE_NAME = '影舞'
PHANTASM_NAME = '幻戏'
VEIL_NAME = '伪秘之帷'
SLITHER_NAME = '蛇行'
DECEIT_NAME = '诳言之核'
TERMS = {
    SHADOW_DANCE_NAME: ('talents', 'combat2'),
    PHANTASM_NAME: ('talents', 'combat2'),
    VEIL_NAME: ('talents', 'combat3'),
    SLITHER_NAME: ('talents', 'combat1'),
    '草露': ('talents', 'combat2'),
    DECEIT_NAME: ('talents', 'passive1'),
    '月兆·满辉': ('talents', 'passive1'),
}

# 天赋与命座常量
SKILL_CHARGES = 2
PHANTASM_DEW_COST = 1
SLITHER_MAX_FRAMES = 150
SLITHER_DEFAULT_FRAMES = 60

A1_DECEIT_DURATION = 15.0
# 未查到突破一属性表官方数值来源，持续时间使用默认值 9 秒；每层 +8% 与二命“至多 140%”一致。
VEIL_BASE_DURATION = 9.0
VEIL_C2_EXTRA_DURATION = 5.0
VEIL_BASE_MAX = 3
VEIL_C2_MAX = 5
VEIL_BONUS_PER_STACK = 0.08
VEIL_EM_DURATION = 8.0
A1_VEIL_EM_BONUS = 100.0
C2_VEIL_EM_BONUS = 200.0
C2_SKILL_VEIL_STACKS = 2

A4_WINDOW_SECONDS = 5.0
A4_EM_THRESHOLD = 500.0
A4_EM_STEP = 100.0
A4_SPEED_PER_STEP = 0.10
A4_SPEED_MAX = 0.50
# 未查到蛇行额外提供草露的精确速率，使用默认值 150 帧（2.5 秒/枚，与常规草露一致）。
A4_DEW_BASE_INTERVAL_FRAMES = 150

LUNAR_BASE_PER_EM = 0.0175
LUNAR_BASE_MAX = 14.0

C1_BASE_EM_BONUS = 60.0
C4_DEW_SPEED_BONUS = 0.25
C4_DENDRO_SHRED = 20.0
C4_SHRED_LINGER = 4.5
C6_SELF_2_EM = 85.0
C6_EXTRA_EM = 120.0
C6_GLEAM_ELEVATION = 15.0

# 产球：ellen.wiki 战技命中产 2~3 个草微粒（1:2），即 1/3 概率 2 个、2/3 概率 3 个。
PARTICLE_TWO_CHANCE = 1.0 / 3.0
# 帧表（借用 lauma/nahida，provisional=true）中 C6 幻戏终结追加攻击相对前一段的帧差。
C6_EXTRA_HIT_OFFSET_FRAMES = 6.0

MECHANISMS = (
    {
        'id': 'character:nefer.lunar_enable',
        'name': LUNAR_PASSIVE_NAME,
        'phase': 'reaction_capabilities',
        'condition': '奈芙尔在队伍中',
        'effect': '队伍的绽放转为月绽放；奈芙尔计为月兆角色，队伍月兆提升一级',
        'implementation': 'gi_simulator.skills.nefer.mechanics:reaction_capabilities',
    },
    {
        'id': 'character:nefer.lunar_base',
        'name': '月绽放基础伤害提升',
        'phase': 'prepare_reaction_damage',
        'condition': '队伍角色造成月绽放伤害',
        'effect': '基于奈芙尔元素精通，每点提升 0.0175% 基础伤害，至多 14%',
        'implementation': 'gi_simulator.skills.nefer.mechanics:prepare_reaction_damage',
    },
    {
        'id': 'character:nefer.skill',
        'name': SKILL_NAME,
        'phase': 'action',
        'condition': '施放元素战技（初始 2 次可用次数）',
        'effect': '造成攻击力与元素精通计算的草元素战技伤害，进入影舞状态 9 秒并获得 3 次幻戏可用次数',
        'implementation': 'gi_simulator.skills.nefer.mechanics:build_effects',
    },
    {
        'id': 'character:nefer.phantasm',
        'name': PHANTASM_NAME,
        'phase': 'action',
        'condition': '影舞状态下且拥有至少 1 枚草露时施放重击',
        'effect': '不消耗体力并消耗 1 枚草露，自身两段重击与虚影三段直接月绽放伤害（六命将自身二段改为 85% 精通月绽放并在结束时追加 120% 精通月绽放）',
        'implementation': 'gi_simulator.skills.nefer.mechanics:build_effects',
    },
    {
        'id': 'character:nefer.a1_deceit',
        'name': A1_NAME,
        'phase': 'battle / action / before_hit',
        'condition': '解锁突破一且队伍处于月兆·满辉',
        'effect': '施放战技后 15 秒内将草原核转为诳言之核；重击或幻戏吸收诳言之核获得伪秘之帷（每层使幻戏伤害 +8%，上限 3 层/二命 5 层），叠至上限或刷新时精通 +100（二命 +200），持续 8 秒',
        'implementation': 'gi_simulator.skills.nefer.mechanics:gain_veil',
    },
    {
        'id': 'character:nefer.a4_dew',
        'name': A4_NAME,
        'phase': 'battle / on_event',
        'condition': '解锁突破二、影舞状态且队伍触发月绽放后 5 秒内处于蛇行状态',
        'effect': '蛇行额外提供草露，精通超过 500 的部分每 100 点使该速率提升 10%，至多 +50%',
        'implementation': 'gi_simulator.skills.nefer.battle:battle_adapter',
    },
    {
        'id': 'character:nefer.burst',
        'name': BURST_NAME,
        'phase': 'action / before_hit',
        'condition': '施放元素爆发',
        'effect': '消耗全部伪秘之帷，每层提升本次元素爆发造成的伤害，造成两段攻击力与元素精通计算的草元素爆发伤害',
        'implementation': 'gi_simulator.skills.nefer.mechanics:build_effects',
    },
    {
        'id': 'character:nefer.c1',
        'name': C1_NAME,
        'phase': 'before_hit',
        'condition': '解锁一命',
        'effect': '幻戏造成的月绽放反应伤害基础伤害提升 60% 元素精通，并受伪秘之帷加成',
        'implementation': 'gi_simulator.skills.nefer.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:nefer.c2',
        'name': C2_NAME,
        'phase': 'action / before_hit',
        'condition': '解锁二命且突破一可用',
        'effect': '伪秘之帷持续时间延长 5 秒、上限升至 5 层（至多使幻戏造成 140% 伤害）、叠至 5 层精通改为 +200；施放战技立刻获得 2 层',
        'implementation': 'gi_simulator.skills.nefer.mechanics:gain_veil',
    },
    {
        'id': 'character:nefer.c4',
        'name': C4_NAME,
        'phase': 'action / verdant_dew_speed',
        'condition': '解锁四命且处于影舞状态',
        'effect': '场上影舞中获取草露速度 +25%；附近敌人草元素抗性降低 20%，离开影舞 4.5 秒后移除',
        'implementation': 'gi_simulator.skills.nefer.mechanics:verdant_dew_speed',
    },
    {
        'id': 'character:nefer.c6',
        'name': C6_NAME,
        'phase': 'action / prepare_reaction_damage',
        'condition': '解锁六命',
        'effect': '幻戏自身二段改为 85% 精通月绽放并结束时追加 120% 精通月绽放；月兆·满辉时奈芙尔的月绽放伤害擢升 15%',
        'implementation': 'gi_simulator.skills.nefer.mechanics:prepare_reaction_damage',
    },
)
