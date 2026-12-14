"""旅行者（火）：身份、语义参数、常量与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import TRAVELERPYRO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.skills.traveler import BASIC_COMPONENTS, BASIC_PARAMETERS

CHARACTER_ID = TRAVELERPYRO.character_id

DEFINITION = CharacterDefinition.for_character(
    TRAVELERPYRO,
    {
        **BASIC_COMPONENTS,
        'blazing_threshold': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill', nightsoul=True),
        'skill_hold': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill', nightsoul=True),
        'scorching_threshold': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill', nightsoul=True),
        'burst': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst', nightsoul=True),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        **BASIC_PARAMETERS,
        'nightsoul_max': ('combat2', 'param4'),
        'skill_cooldown': ('combat2', 'param5'),
        'burst_cooldown': ('combat3', 'param2'),
        'burst_energy': ('combat3', 'param3'),
    },
)

TALENT_NAMES = {
    'combat1': '异邦烈焰',
    'combat2': '流火剑',
    'combat3': '灼火燎原',
}

CONSTELLATION_NAMES = {
    'c1': '流光的星火',
    'c2': '长明的烛火',
    'c3': '燧传的烽火',
    'c4': '燎灼的烈火',
    'c5': '不灭的薪火',
    'c6': '永燃的圣火',
}

TERMS = {
    '焰烈之槛': ('talents', 'combat2'),
    '灼火之槛': ('talents', 'combat2'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = '爁炎的真火'
A4_NAME = '未烬的余火'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 夜魂与战技时序常量（来自 gcsim internal/characters/traveler/common/pyro/skill.go）
NIGHTSOUL_GAIN_SKILL = 42.0
NIGHTSOUL_DURATION = 12.0
NIGHTSOUL_DURATION_FRAMES = 720
NIGHTSOUL_DRAIN_PER_TICK = 0.7
NIGHTSOUL_DRAIN_INTERVAL_FRAMES = 6
NIGHTSOUL_EXIT_THRESHOLD = 0.00001
SKILL_TAP_NIGHTSOUL_DELAY = 19
SKILL_HOLD_NIGHTSOUL_DELAY = 48
BLAZING_FIRST_HIT_FRAME = 24
BLAZING_INTERVAL_FRAMES = 66
SCORCHING_HIT_DELAY_FRAMES = 12
SCORCHING_ICD_SECONDS = 3.0
SCORCHING_ICD_FRAMES = 180
PARTICLE_ICD_FRAMES = 174  # int(2.9 * 60)
SKILL_PARTICLES = 1

# 爆发时序常量（来自 gcsim internal/characters/traveler/common/pyro/burst.go）
BURST_NIGHTSOUL_GAIN = 7.0
BURST_NIGHTSOUL_DELAYS = (42, 52, 59, 59)  # 第 42、94、153、212 帧

# 突破与命座常量
A4_REACTION_ENERGY = 5.0
A4_REACTION_ICD_SECONDS = 12.0
A4_REACTION_ICD_FRAMES = 720
A4_BURST_ENERGY = 4.0

C1_BASE_BONUS = 6.0
C1_NIGHTSOUL_BONUS = 9.0
C2_DURATION_SECONDS = 12.0
C2_NIGHTSOUL_GAIN = 14.0
C2_MAX_ACTIVATIONS = 2
C4_DURATION_SECONDS = 9.0
C4_PYRO_BONUS = 20.0
C6_CRIT_DAMAGE = 40.0

MECHANISMS = (
    {
        'id': 'character:travelerpyro.basic_attacks',
        'name': TALENT_NAMES['combat1'],
        'phase': 'action',
        'condition': '施放普攻、重击或下落攻击',
        'effect': '5 段普攻、2 段重击（空与荧倍率与帧数不同）及下落攻击；与普攻共用标准附着冷却',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerpyro.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '点按（第 19 帧）或长按（第 48 帧）进入夜魂加持，至多持续 12 秒，每 6 帧消耗 0.7 点夜魂值',
        'effect': '点按获得/刷新 42 点夜魂值并唤出焰烈之槛（第 24 帧起每 66 帧攻击）；长按造成火元素夜魂伤害，获得/刷新 42 点夜魂值并唤出灼火之槛（当前场上角色对敌人造成非零非燃烧非扩散水伤害后 12 帧协同，3 秒限频）。两种槛各自独立标准附着冷却，共用 2.9 秒产 1 球限频；夜魂加持结束时清零并移除槛',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerpyro.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放元素爆发灼火燎原',
        'effect': '第 40 帧造成火元素夜魂范围伤害（无附着冷却），并从第 42 帧起以 52/59/59 帧间隔恢复 4 次 7 点夜魂值',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerpyro.a1',
        'name': A1_NAME,
        'phase': 'note',
        'condition': '突破等级 >= 1 且拥有超过 20 点夜魂值',
        'effect': '焰烈之槛与灼火之槛的攻击影响范围提升（单目标模拟下无伤害影响）',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerpyro.a4',
        'name': A4_NAME,
        'phase': 'on_event',
        'condition': '突破等级 >= 4；当前场上处于槛中的角色触发火元素相关反应，或队伍触发夜魂迸发',
        'effect': '火相关反应为旅行者恢复 5 点元素能量（12 秒限频）；夜魂迸发恢复 4 点元素能量',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:on_event',
    },
    {
        'id': 'character:travelerpyro.c1',
        'name': C1_NAME,
        'phase': 'before_hit',
        'condition': '一命，焰烈之槛或灼火之槛存在期间，当前场上角色造成伤害',
        'effect': '伤害提升 6%；若当前场上角色处于夜魂加持状态，伤害额外提升 9%（命中时读取）',
        'snapshot': 'live',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:before_hit',
    },
    {
        'id': 'character:travelerpyro.c2',
        'name': C2_NAME,
        'phase': 'on_event',
        'condition': '二命，施放流火剑后 12 秒内，队伍中附近的角色触发火元素相关反应',
        'effect': '为旅行者恢复 14 点夜魂值，每次施放流火剑至多触发 2 次（共 28 点）',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:on_event',
    },
    {
        'id': 'character:travelerpyro.c4',
        'name': C4_NAME,
        'phase': 'buffs',
        'condition': '四命，施放灼火燎原后 9 秒内',
        'effect': '旅行者获得 20% 火元素伤害加成',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:collect_buffs',
    },
    {
        'id': 'character:travelerpyro.c6',
        'name': C6_NAME,
        'phase': 'action',
        'condition': '六命，处于夜魂加持状态下，旅行者施放普攻、重击或下落攻击',
        'effect': '转为具有夜魂性质且不可被附魔覆盖的火元素伤害，且暴击伤害提升 40%（荧的重击使用独立附着冷却）',
        'implementation': 'gi_simulator.skills.traveler_pyro.mechanics:build_effects',
    },
)
