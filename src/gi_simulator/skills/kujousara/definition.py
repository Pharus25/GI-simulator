"""九条裟罗：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import KUJOUSARA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = KUJOUSARA.character_id

DEFINITION = CharacterDefinition.for_character(
    KUJOUSARA,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'aimed_shot': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        'charged_attack': DamageComponent('combat1', 'param7', 'electro', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'tengu_juurai_ambush': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
        'tengu_juurai_ambush_c2': DamageComponent(
            'combat2', 'param1', 'electro', 'attack', 'skill',
            name='鸦羽·天狗咒雷·伏 伤害', ratio=0.30,
        ),
        'tengu_juurai_titanbreaker': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
        'tengu_juurai_stormcluster': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'atk_bonus_ratio': ('combat2', 'param2'),
        'atk_bonus_duration': ('combat2', 'param3'),
        'skill_cooldown': ('combat2', 'param4'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)

TALENT_NAMES = {
    'combat1': '天狗传弓术',
    'combat2': '鸦羽天狗霆雷召咒',
    'combat3': '煌煌千道镇式',
    'passive1': '不动心',
    'passive2': '御公仪',
}
CONSTELLATION_NAMES = {
    'c1': '乌眼',
    'c2': '鸦羽',
    'c3': '心魔',
    'c4': '彻证',
    'c5': '咒咏',
    'c6': '我界',
}
TERMS = {
    '乌羽护持': ('talents', 'combat2'),
    '天狗咒雷·伏': ('talents', 'combat2'),
    '天狗咒雷·金刚坏': ('talents', 'combat3'),
    '天狗咒雷·雷砾': ('talents', 'combat3'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']
COVER_TERM = '乌羽护持'
AMBUSH_NAME = '天狗咒雷·伏'
TITANBREAKER_NAME = '天狗咒雷·金刚坏'
STORMCLUSTER_NAME = '天狗咒雷·雷砾'

# gcsim 帧数与机械常量
DEFAULT_TRAVEL = 10
NORMAL_HITMARKS = (14, 13, 19, 19, 32)
AIMED_HITMARKS = (15, 86)  # hold=0, hold=1
AIMED_DURATIONS = (25, 96)
AIMED_A1_HITMARK = 50  # 突破一：乌羽护持下蓄力时间减少 60%（gcsim aimedA1Hitmark=50）
AIMED_A1_DURATION = 60
AMBUSH_DELAY_FRAMES = 90  # 乌羽落地 1.5s 后引爆（gcsim 90 帧）
COVER_DURATION_SECONDS = 18.0
COVER_DURATION_FRAMES = 1080
SKILL_COOLDOWN_START_FRAME = 7
SKILL_PARTICLE_COUNT = 3
SKILL_PARTICLE_ICD_FRAMES = 6  # gcsim 0.1s

A4_ENERGY_PER_100_ER = 1.2
A4_ICD_SECONDS = 3.0
A4_ICD_FRAMES = 180

C1_CD_REDUCTION_SECONDS = 1.0
C1_CD_REDUCTION_FRAMES = 60
C1_ICD_SECONDS = 3.0
C1_ICD_FRAMES = 180

C2_DAMAGE_RATIO = 0.30
C2_SNAPSHOT_FRAME = 50
C2_HITMARK = 103

BURST_SNAPSHOT_FRAME = 47
BURST_TITANBREAKER_HITMARK = 51
BURST_CLUSTER_STRANDS = 4
BURST_CLUSTER_STRANDS_C4 = 6
# gcsim 单目标默认位置 (0, 2.4) radius=2 下，每道雷砾仅前 2 跳（100、118 帧）命中目标与玩家
BURST_CLUSTER_HITMARKS = (100, 118)
BURST_CLUSTER_ICD_GROUP = 'kujousara.stormcluster'
BURST_CLUSTER_ICD_FRAMES = 150
BURST_CLUSTER_ICD_HITS = 3

C6_ELECTRO_CRIT_DAMAGE = 60.0

NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel'))

MECHANISMS = (
    {
        'id': 'character:kujousara.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '施放鸦羽天狗霆雷召咒，并在「乌羽护持」期间发射满蓄力瞄准射击',
        'effect': '获得 18 秒「乌羽护持」；满蓄力命中消耗「乌羽护持」留下乌羽，1.5 秒后引发天狗咒雷·伏造成雷元素伤害并基于基础攻击力提升范围内前台角色攻击力 6 秒（各类天狗咒雷不叠加，后生效覆盖）',
        'implementation': 'gi_simulator.skills.kujousara.mechanics:cast_skill',
    },
    {
        'id': 'character:kujousara.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放煌煌千道镇式',
        'effect': '降下天狗咒雷·金刚坏并扩散 4 道连续天狗咒雷·雷砾（单目标默认距离下每道命中 2 跳），为范围内前台角色提供与战技相同的攻击力加成 6 秒',
        'implementation': 'gi_simulator.skills.kujousara.mechanics:cast_burst',
    },
    {
        'id': 'character:kujousara.a1',
        'name': A1_NAME,
        'phase': 'battle',
        'condition': '突破等级 >= 1 且处于「乌羽护持」状态',
        'effect': '瞄准射击蓄力时间减少 60%（满蓄力出手帧由 86 帧提前至 50 帧）',
        'implementation': 'gi_simulator.skills.kujousara.battle:battle_adapter',
    },
    {
        'id': 'character:kujousara.a4',
        'name': A4_NAME,
        'phase': 'after_hit / battle',
        'condition': '突破等级 >= 4 且天狗咒雷·伏（含二命）命中敌人，每 3 秒至多一次',
        'effect': '基于九条裟罗非 Extra 元素充能效率，每 100% 为全队所有角色恢复 1.2 点元素能量',
        'implementation': 'gi_simulator.skills.kujousara.mechanics:trigger_a4_energy',
    },
    {
        'id': 'character:kujousara.c1',
        'name': C1_NAME,
        'phase': 'after_hit / battle',
        'condition': '命座 >= 1 且天狗咒雷施加攻击力提升或命中敌人，每 3 秒至多一次',
        'effect': '鸦羽天狗霆雷召咒冷却时间减少 1 秒',
        'implementation': 'gi_simulator.skills.kujousara.battle:battle_adapter',
    },
    {
        'id': 'character:kujousara.c2',
        'name': C2_NAME,
        'phase': 'action / battle',
        'condition': '命座 >= 2 且施放鸦羽天狗霆雷召咒',
        'effect': '在原位置留下较弱的乌羽，引发造成原本 30% 伤害的天狗咒雷·伏（不产球）并施加攻击力加成',
        'implementation': 'gi_simulator.skills.kujousara.mechanics:ambush_c2_damage',
    },
    {
        'id': 'character:kujousara.c4',
        'name': C4_NAME,
        'phase': 'action',
        'condition': '命座 >= 4 且施放煌煌千道镇式',
        'effect': '释放的天狗咒雷·雷砾由 4 道增加至 6 道',
        'implementation': 'gi_simulator.skills.kujousara.mechanics:burst_cluster_strands',
    },
    {
        'id': 'character:kujousara.c6',
        'name': C6_NAME,
        'phase': 'before_hit',
        'snapshot': 'live',
        'condition': '命座 >= 6，攻击者处于天狗咒雷攻击力提升状态且造成雷元素伤害',
        'effect': '雷元素伤害的暴击伤害提高 60%',
        'implementation': 'gi_simulator.skills.kujousara.mechanics:apply_c6_crit_damage',
    },
)
