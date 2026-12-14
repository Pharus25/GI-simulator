"""旅行者（草）：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import TRAVELERDENDRO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.skills.traveler import BASIC_COMPONENTS, BASIC_PARAMETERS

CHARACTER_ID = TRAVELERDENDRO.character_id

DEFINITION = CharacterDefinition.for_character(
    TRAVELERDENDRO,
    {
        **BASIC_COMPONENTS,
        'skill': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
        'lamp_tick': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst'),
        'lamp_explode': DamageComponent('combat3', 'param2', 'dendro', 'attack', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        **BASIC_PARAMETERS,
        'skill_cooldown': ('combat2', 'param2'),
        'burst_duration': ('combat3', 'param5'),
        'burst_cooldown': ('combat3', 'param6'),
        'burst_energy': ('combat3', 'param7'),
    },
)

TALENT_NAMES = {
    'combat1': '异邦草翦',
    'combat2': '草缘剑',
    'combat3': '偃草若化',
}

CONSTELLATION_NAMES = {
    'c1': '寄身的倚草',
    'c2': '健韧的劲草',
    'c4': '如饴的蜜草',
    'c6': '蕴思的霜草',
}

TERMS = {
    '草灯莲': ('talents', 'combat3'),
    '莲光幻变': ('talents', 'combat3'),
    '莲光遍照': ('talents', 'passive1'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = '蔓生的埜草'
A4_NAME = '繁庑的丛草'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 战技参数与时序常量（来自 gcsim internal/characters/traveler/common/dendro/skill.go）
SKILL_PARTICLE_ICD_FRAMES = 18  # 0.3 * 60
SKILL_PARTICLES_BASE = 2
SKILL_PARTICLES_EXTRA_CHANCE = 0.5

# 爆发与草灯莲时序常量（来自 gcsim burst.go / lealotus.go）
BURST_SPAWN_FRAME = 54
BURST_FIRST_TICK_FRAME = 91
BURST_TICK_INTERVAL_FRAMES = 90
TRANSFIG_FIRST_TICK_FRAMES = 15
HYDRO_TICK_INTERVAL_FRAMES = 90
ELECTRO_TICK_INTERVAL_FRAMES = 54
PYRO_EXPLODE_DELAY_FRAMES = 60
SWIRL_CONTACT_FRAMES = 5

# 突破与命座常量
A1_STACK_INTERVAL_FRAMES = 60  # 每秒 1 层（第 0 秒即 1 层）
A1_BUFF_INTERVAL_FRAMES = 18  # 0.3 * 60
A1_BUFF_DURATION_FRAMES = 60  # 1.0 * 60
A1_MAX_STACKS = 10
A1_EM_PER_STACK = 6.0

A4_SKILL_DMG_PER_EM = 0.15
A4_BURST_DMG_PER_EM = 0.10

C1_ENERGY_RESTORE = 3.5
C2_EXTRA_DURATION = 3.0
C4_EXTRA_STACKS = 5
C6_DMG_BONUS = 12.0

MECHANISMS = (
    {
        'id': 'character:travelerdendro.basic_attacks',
        'name': TALENT_NAMES['combat1'],
        'phase': 'action',
        'condition': '施放普攻、重击或下落攻击',
        'effect': '5 段普攻、2 段重击及下落攻击；重击第二段按空/荧区分倍率',
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerdendro.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '施放元素战技',
        'effect': '在前方造成草元素范围伤害（无附着冷却），命中敌人产生 2 个草元素微粒（50% 概率额外产 1 个）',
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerdendro.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放元素爆发，第 54 帧生成草灯莲并锁面板，持续 12 秒（同时仅存在一个）',
        'effect': (
            '第 91 帧起每 90 帧造成草元素伤害；接触队伍水/雷/火附着攻击（受草灯莲独立 ICD 与命中范围限制，含扩散 5 帧后范围伤害）'
            '发生一次莲光幻变：水→15 帧起每 90 帧攻击并扩大范围；雷→15 帧起每 54 帧攻击；'
            '火→60 帧后造成 2 单位强草激烈爆发伤害（无 ICD）并结束草灯莲'
        ),
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerdendro.a1',
        'name': A1_NAME,
        'phase': 'buffs / battle',
        'condition': '突破等级 >= 1 且草灯莲存在期间',
        'effect': '每秒获得 1 层莲光遍照（第 0 秒即 1 层，上限 10 层），每 0.3 秒为当前场上角色刷新 1 秒的 6×层数元素精通；切人时移除',
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:collect_buffs',
    },
    {
        'id': 'character:travelerdendro.a4',
        'name': A4_NAME,
        'phase': 'before_hit',
        'condition': '突破等级 >= 4',
        'effect': '每点元素精通使草缘剑伤害提升 0.15%，偃草若化伤害提升 0.1%（命中时按实时精通计算）',
        'snapshot': 'live',
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:before_hit',
    },
    {
        'id': 'character:travelerdendro.c1',
        'name': C1_NAME,
        'phase': 'battle / action',
        'condition': '解锁一命且草缘剑命中敌人',
        'effect': '为旅行者恢复 3.5 点元素能量（每次施放至多触发一次）',
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerdendro.c2',
        'name': C2_NAME,
        'phase': 'action / battle',
        'condition': '解锁二命',
        'effect': '草灯莲存在时间延长 3 秒（总计 15 秒）',
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:burst_duration_seconds',
    },
    {
        'id': 'character:travelerdendro.c4',
        'name': C4_NAME,
        'phase': 'battle / action',
        'condition': '解锁四命、突破等级 >= 1 且草灯莲发生莲光幻变',
        'effect': '立即获得 5 层莲光遍照效果（仍受 10 层上限限制）',
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:transfig_lamp',
    },
    {
        'id': 'character:travelerdendro.c6',
        'name': C6_NAME,
        'phase': 'buffs / battle',
        'condition': '解锁六命且处于莲光遍照效果影响下',
        'effect': '当前场上角色获得 12% 草元素伤害加成；若草灯莲已发生莲光幻变，额外获得 12% 幻变元素伤害加成（随莲光遍照节奏刷新，切人移除）',
        'implementation': 'gi_simulator.skills.traveler_dendro.mechanics:collect_buffs',
    },
)
