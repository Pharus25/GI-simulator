"""旅行者（雷）：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import TRAVELERELECTRO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.skills.traveler import BASIC_COMPONENTS, BASIC_PARAMETERS

CHARACTER_ID = TRAVELERELECTRO.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(
    TRAVELERELECTRO,
    {
        **BASIC_COMPONENTS,
        'skill_blade': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
        'burst_initial': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
        'falling_thunder': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        **BASIC_PARAMETERS,
        'skill_energy': ('combat2', 'param2'),
        'amulet_duration': ('combat2', 'param3'),
        'skill_er_bonus': ('combat2', 'param4'),
        'skill_er_duration': ('combat2', 'param5'),
        'skill_cooldown': ('combat2', 'param6'),
        'burst_energy_regen': ('combat3', 'param3'),
        'burst_duration': ('combat3', 'param4'),
        'burst_cooldown': ('combat3', 'param5'),
        'burst_energy': ('combat3', 'param6'),
    },
)

TALENT_NAMES = {
    'combat1': '异邦惊雷',
    'combat2': '雷影剑',
    'combat3': '雷轰电转',
}

CONSTELLATION_NAMES = {
    'c1': '丰穰的春雷',
    'c2': '震怒的苍雷',
    'c3': '连延的远雷',
    'c4': '难测的云雷',
    'c5': '荒野的霆雷',
    'c6': '撼世的神雷',
}

TERMS = {
    '丰穰勾玉': ('talents', 'combat2'),
    '雷霆绕身': ('talents', 'combat3'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = '转瞬的迅雷'
A4_NAME = '回响的轰雷'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 战技与勾玉常量（帧数、产球与拾取延迟参考 gcsim internal/characters/traveler/common/electro/skill.go）
SKILL_PARAMS = frozenset({'hits', 'max_amulets', 'amulet_delay'})
SKILL_DEFAULT_HITS = 1
SKILL_MAX_HITS = 3
SKILL_HIT_FRAME = 21
SKILL_CD_START_FRAME = 20
SKILL_CD_FRAMES = 810  # 13.5 秒
SKILL_PARTICLES_PER_HIT = 1
SKILL_MAX_AMULETS = 2
C1_MAX_AMULETS = 3
AMULET_MIN_DELAY_FRAMES = 107  # ~1.79 秒
# 注：gcsim skill.go 中勾玉回能使用未含五命 +3 的 c.Talents.Skill；本项目按本地描述与面板战技有效等级结算（含五命 +3）。

# 突破与命座常量
A1_CD_REDUCTION_SECONDS = 1.5
A1_CD_REDUCTION_FRAMES = 90
A4_ER_SHARE_RATIO = 0.10
C2_ELECTRO_RES_SHRED = 15.0
C2_DURATION = 8.0
C4_ENERGY_THRESHOLD = 0.35
C4_ENERGY_MULTIPLIER = 2.0
C6_TRIGGER_INTERVAL = 3
C6_DAMAGE_MULTIPLIER = 2.0
C6_EXTRA_ENERGY = 1.0

# 爆发与威光落雷常量（参考 gcsim burst.go / cons.go）
BURST_DURATION = 12.0
BURST_DURATION_FRAMES = 720
BURST_TRIGGER_ICD_FRAMES = 30  # 0.5 秒
BURST_LIGHTNING_DELAY_FRAMES = 1  # gcsim QueueAttackEvent(&atk, 1)

MECHANISMS = (
    {
        'id': 'character:travelerelectro.basic_attacks',
        'name': TALENT_NAMES['combat1'],
        'phase': 'action',
        'condition': '施放普攻、重击或下落攻击',
        'effect': '5 段普攻、2 段重击及下落攻击；与普攻共用标准附着冷却（空 / 荧帧数与重击第二段倍率随版本区分）',
        'implementation': 'gi_simulator.skills.traveler_electro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerelectro.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '施放雷影剑（hits=1~3，默认 1；清除已有丰穰勾玉）',
        'effect': '第 21 帧斩出迅捷雷影造成雷元素伤害（施放时锁面板，共用战技附着冷却），每道命中产 1 颗雷元素微粒并生成 1 枚丰穰勾玉（上限 2 枚）；延迟至少 107 帧后由当前场上角色一次全部拾取，按战技有效等级每枚恢复元素能量并在 6 秒内提供 +20% Extra 元素充能效率',
        'implementation': 'gi_simulator.skills.traveler_electro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerelectro.burst',
        'name': BURST_NAME,
        'phase': 'action / observe_hit / battle',
        'condition': '施放雷轰电转（雷霆绕身持续 12 秒，从施放起算且不随顿帧延长）',
        'effect': '第 37 帧造成无附着冷却的雷元素范围伤害，并进入雷霆绕身状态（施放时锁旅行者面板）；当前场上角色普攻或重击命中后 1 帧召唤威光落雷（0.5 秒限频，不触发自身），命中时为当前场上角色恢复元素能量',
        'implementation': 'gi_simulator.skills.traveler_electro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerelectro.a1',
        'name': A1_NAME,
        'phase': 'battle',
        'condition': '突破等级 >= 1 且其他角色拾取丰穰勾玉',
        'effect': '每枚使雷影剑剩余冷却时间缩短 1.5 秒（90 帧）',
        'implementation': 'gi_simulator.skills.traveler_electro.battle:battle_adapter',
    },
    {
        'id': 'character:travelerelectro.a4',
        'name': A4_NAME,
        'phase': 'action / battle',
        'condition': '突破等级 >= 4 且角色拾取丰穰勾玉',
        'effect': '基于旅行者自身非 Extra 元素充能效率的 10%，额外提高丰穰勾玉提供的 Extra 元素充能效率',
        'implementation': 'gi_simulator.skills.traveler_electro.mechanics:collect_amulets_effects',
    },
    {
        'id': 'character:travelerelectro.c1',
        'name': C1_NAME,
        'phase': 'action / battle',
        'condition': '解锁一命',
        'effect': '雷影剑可生成的丰穰勾玉上限提升至 3 枚',
        'implementation': 'gi_simulator.skills.traveler_electro.mechanics:cast_skill',
    },
    {
        'id': 'character:travelerelectro.c2',
        'name': C2_NAME,
        'phase': 'after_hit',
        'condition': '解锁二命且威光落雷命中敌人',
        'effect': '使受击敌人的雷元素抗性降低 15%，持续 8 秒',
        'implementation': 'gi_simulator.skills.traveler_electro.mechanics:after_hit',
    },
    {
        'id': 'character:travelerelectro.c4',
        'name': C4_NAME,
        'phase': 'action / battle',
        'condition': '解锁四命且拾取者拾取前元素能量低于 35%',
        'effect': '本次丰穰勾玉恢复的元素能量提高 100%（翻倍）',
        'implementation': 'gi_simulator.skills.traveler_electro.mechanics:collect_amulets_effects',
    },
    {
        'id': 'character:travelerelectro.c6',
        'name': C6_NAME,
        'phase': 'before_hit / after_hit',
        'condition': '解锁六命，雷轰电转每引发 2 次威光落雷后的下一次（每第 3 次）威光落雷',
        'effect': '该次威光落雷伤害变为原本的 200%，并在命中时为当前场上角色额外恢复 1 点元素能量',
        'implementation': 'gi_simulator.skills.traveler_electro.mechanics:before_hit',
    },
)
