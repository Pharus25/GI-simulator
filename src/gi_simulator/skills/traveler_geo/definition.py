"""旅行者（岩）：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import TRAVELERGEO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.skills.traveler import BASIC_COMPONENTS, BASIC_PARAMETERS

CHARACTER_ID = TRAVELERGEO.character_id

DEFINITION = CharacterDefinition.for_character(
    TRAVELERGEO,
    {
        **BASIC_COMPONENTS,
        'skill': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill'),
        'c2_explosion': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill', name='不稳的熔岩'),
        'a4_collapse': DamageComponent(None, None, 'geo', 'attack', 'normal', fixed_multiplier=60.0, name='狂乱的崩岩'),
        'burst_wave': DamageComponent('combat3', 'param1', 'geo', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        **BASIC_PARAMETERS,
        'meteorite_duration': ('combat2', 'param2'),
        'skill_cooldown': ('combat2', 'param3'),
        'wall_duration': ('combat3', 'param2'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)

TALENT_NAMES = {
    'combat1': '异邦岩锋',
    'combat2': '星陨剑',
    'combat3': '岩潮叠嶂',
}

CONSTELLATION_NAMES = {
    'c1': '巍然的青岩',
    'c2': '不稳的熔岩',
    'c3': '八方之岩',
    'c4': '险峻的重岩',
    'c5': '天坠之岩',
    'c6': '永世的磐岩',
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = '破碎的绝岩'
A4_NAME = '狂乱的崩岩'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 战技参数与时序常量（来自 gcsim internal/characters/traveler/common/geo/skill.go）
SKILL_PARAMS = frozenset({'no_meteorite'})
SKILL_SNAPSHOT_FRAME = 24
SKILL_HITMARKS = (62, 29)  # 点按 62 帧，短长按（skill_hold）29 帧
SKILL_CD_STARTS = (23, 25)
SKILL_PARTICLE_BASE = 3
SKILL_PARTICLE_BONUS_CHANCE = 0.33
METEORITE_LIMIT = 3

# 突破与命座常量（来自 gcsim asc.go / burst.go / cons.go 与本地描述）
A1_CD_REDUCTION_SECONDS = 2.0
A1_CD_REDUCTION_FRAMES = 120
A4_HITMARK_AETHER = 18
A4_HITMARK_LUMINE = 20

BURST_PARAMS = frozenset({'hits', 'construct_limit'})
BURST_START_FRAME = 35
BURST_ENERGY_FRAME = 37
BURST_HITMARK_BASE = 51
BURST_WAVE_INTERVAL = 15
BURST_DEFAULT_HITS = 4
BURST_MAX_WALLS = 4

C1_CRIT_RATE = 10.0
C1_BUFF_DURATION = 2.0
C1_TICK_INTERVAL_FRAMES = 60
C1_MAX_TICKS = 15
C1_MAX_TICKS_C6 = 20

C4_ENERGY_PER_ENEMY = 5.0
C4_MAX_ENEMIES = 5

C6_WALL_BONUS_SECONDS = 5.0
C6_METEORITE_BONUS_SECONDS = 10.0

MECHANISMS = (
    {
        'id': 'character:travelergeo.basic_attacks',
        'name': TALENT_NAMES['combat1'],
        'phase': 'action',
        'condition': '施放普攻、重击或下落攻击',
        'effect': '5 段普攻、2 段重击（空/荧第二段倍率不同）及下落攻击；与普攻共用标准附着冷却',
        'implementation': 'gi_simulator.skills.traveler_geo.mechanics:build_effects',
    },
    {
        'id': 'character:travelergeo.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '施放点按（skill）或短长按（skill_hold），可传 no_meteorite=1 跳过生成荒星',
        'effect': '第 24 帧锁面板造成 2 单位岩元素范围伤害（钝击），命中产 3 颗岩微粒（33% 概率 4 颗）；并在命中帧生成存在 30 秒的岩元素创造物荒星（最多同时存在 3 个，第 4 个生成时顶掉最早的）',
        'implementation': 'gi_simulator.skills.traveler_geo.mechanics:build_effects',
    },
    {
        'id': 'character:travelergeo.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放元素爆发，可传 hits（默认 4）与 construct_limit（默认 4）',
        'effect': '施放时锁面板引发 4 次震荡波（51+15*(i+1) 帧），每次造成 2 单位岩元素范围伤害（独立附着标签，钝击）；第 35 帧在外围生成存在 15 秒的 4 面岩嶂（不计入 3 个造物上限）',
        'implementation': 'gi_simulator.skills.traveler_geo.mechanics:build_effects',
    },
    {
        'id': 'character:travelergeo.a1',
        'name': A1_NAME,
        'phase': 'battle',
        'condition': '突破等级 >= 1',
        'effect': '星陨剑的冷却时间减少 2 秒（8 秒降至 6 秒）',
        'implementation': 'gi_simulator.skills.traveler_geo.battle:battle_adapter',
    },
    {
        'id': 'character:travelergeo.a4',
        'name': A4_NAME,
        'phase': 'action / battle',
        'condition': '突破等级 >= 4 且施放第 5 段普通攻击',
        'effect': '施放后第 18 帧（空）/ 20 帧（荧）附带崩毁，造成 60% 攻击力的 1 单位岩元素普通攻击伤害（独立附着、钝击）',
        'implementation': 'gi_simulator.skills.traveler_geo.mechanics:build_effects',
    },
    {
        'id': 'character:travelergeo.c1',
        'name': C1_NAME,
        'phase': 'buffs / battle',
        'condition': '解锁一命且场上存在岩潮叠嶂的岩嶂',
        'effect': '岩嶂生成后每 1 秒检查一次（至多 15 次，六命 20 次），使当前场上角色暴击率提升 10%，持续 2 秒',
        'implementation': 'gi_simulator.skills.traveler_geo.mechanics:c1_effect',
    },
    {
        'id': 'character:travelergeo.c2',
        'name': C2_NAME,
        'phase': 'action / battle',
        'condition': '解锁二命且荒星被摧毁（到期或被新荒星顶掉）',
        'effect': '再度发生爆炸，立即锁定面板并造成等同于星陨剑伤害的 2 单位岩元素范围伤害（与战技共用附着冷却）',
        'implementation': 'gi_simulator.skills.traveler_geo.mechanics:build_effects',
    },
    {
        'id': 'character:travelergeo.c4',
        'name': C4_NAME,
        'phase': 'battle / resolved',
        'condition': '解锁四命且岩潮叠嶂震荡波命中敌人',
        'effect': '每击中一名不同的敌人恢复 5 点元素能量，单次爆发至多恢复 25 点（单目标模型中至多恢复 5 点）',
        'implementation': 'gi_simulator.skills.traveler_geo.battle:battle_adapter',
    },
    {
        'id': 'character:travelergeo.c6',
        'name': C6_NAME,
        'phase': 'battle',
        'condition': '解锁六命',
        'effect': '岩潮叠嶂的岩嶂持续时间延长 5 秒（至 20 秒），星陨剑的荒星持续时间延长 10 秒（至 40 秒）',
        'implementation': 'gi_simulator.skills.traveler_geo.battle:battle_adapter',
    },
)
