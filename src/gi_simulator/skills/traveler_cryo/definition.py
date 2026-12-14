"""旅行者（冰）：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import TRAVELERCRYO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.skills.traveler import BASIC_COMPONENTS, BASIC_PARAMETERS

CHARACTER_ID = TRAVELERCRYO.character_id
ENERGY_MAX = 60
CONSTELLATION_ID = 705

# 直接星超导/星扩散伤害在 mechanics 中标记 reaction_damage，damage_type 为 None。
DEFINITION = CharacterDefinition.for_character(
    TRAVELERCRYO,
    components={
        **BASIC_COMPONENTS,
        'skill': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
        'crystal': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
        'burst': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
        'burst_conduct': DamageComponent('combat3', 'param8', 'cryo', 'attack', None),
        'burst_swirl': DamageComponent('combat3', 'param10', 'cryo', 'attack', None),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        **BASIC_PARAMETERS,
        'skill_cooldown': ('combat2', 'param3'),
        'skill_duration': ('combat2', 'param4'),
        'burst_frostglow_bonus': ('combat3', 'param2'),
        'burst_hits': ('combat3', 'param3'),
        'burst_extra_hits': ('combat3', 'param4'),
        'burst_max_stacks': ('combat3', 'param5'),
        'burst_cooldown': ('combat3', 'param6'),
        'burst_energy': ('combat3', 'param7'),
        'burst_conduct_frostglow_bonus': ('combat3', 'param9'),
        'burst_swirl_frostglow_bonus': ('combat3', 'param11'),
    },
)

talent_level = DEFINITION.talent_level

SKILL_NAME = '冰雾剑'
BURST_NAME = '聚冰成锋'
A1_NAME = '自锐的凛冰'
A4_NAME = '通明的冽冰'
STELLAR_PASSIVE_NAME = '星耀祝礼·幻变冰镜'
TALENT_NAMES = {
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
    'passive3': STELLAR_PASSIVE_NAME,
}
CONSTELLATION_NAMES = {
    'c1': '渐肃的凝冰',
    'c2': '嗡鸣的陨冰',
    'c4': '不化的顽冰',
    'c6': '肃杀的熙冰',
}
FROSTGLOW_NAME = '寒辉'
STAR_NAME = '栗烈寒星'
TERMS = {
    FROSTGLOW_NAME: ('talents', 'combat2'),
    '极星辉域': ('talents', 'passive3'),
}

# 数值常量（百分点、比例、秒或帧）；业务代码只引用这些名称。
FROSTGLOW_MAX = 8
A1_MULT_BONUS = 80.0
A4_ATK_TO_EM_RATIO = 0.08
A4_EM_CAP = 160.0
STELLAR_BASE_PER_100 = 0.35
STELLAR_BASE_MAX = 7.0
C1_ENERGY = 5.0
C1_ICD = 0.5
C2_EM_BASE = 60.0
C2_EM_UPGRADED = 120.0
C2_DURATION = 5.0
C4_DURATION_MULT = 1.25
C6_BONUS_PER_STACK = 5.0
C6_DURATION = 15.0

# 重击·真月（Icepoint / Charged Attack: Freezing Ice）：本地 genshin-db 描述未载，
# 按 gcsim (internal/characters/traveler/common/cryo/charge.go) 默认开启（trueMoonBuff=1）实现。
ICEPOINT_MAX = 3
ICEPOINT_ICD = 2.0
TRUE_MOON_MULT_BONUS = 140.0
TRUE_MOON_FROSTGLOW_GAIN = 2
TRUE_MOON_CD = 15.0

# 按帧战斗（gcsim）：
SKILL_HITMARK = 19
SKILL_FIRST_TICK_DELAY = 178
SKILL_INTERVAL = 176
SKILL_TICK_OFFSETS = (0, 13)
SKILL_TRAVEL_DEFAULT = 9
SKILL_SSC_DELAY = 3
SKILL_SSC_ICD_FRAMES = 12
SKILL_PARTICLE_COUNT = 3
SKILL_PARTICLE_ICD_FRAMES = 18

BURST_SPAWN_FRAME = 36
BURST_TICK_HITMARKS = (0, 33, 38, 35, 42)
BURST_TRAVEL_DEFAULT = 6

MECHANISMS = (
    {
        'id': 'character:travelercryo.stellar_enable',
        'name': STELLAR_PASSIVE_NAME,
        'phase': 'reaction_capabilities',
        'condition': '旅行者（冰）在队伍中',
        'effect': '队伍的超导/冰扩散转为星超导/星扩散',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:reaction_capabilities',
    },
    {
        'id': 'character:travelercryo.stellar_base',
        'name': '星烁基础伤害提升',
        'phase': 'prepare_reaction_damage',
        'condition': '队伍角色造成星超导或星扩散伤害',
        'effect': '基于旅行者攻击力，每 100 点提升 0.35% 基础伤害，至多 7%',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:prepare_reaction_damage',
    },
    {
        'id': 'character:travelercryo.skill',
        'name': SKILL_NAME,
        'phase': 'action',
        'condition': '施放元素战技',
        'effect': '造成冰元素伤害并凝结栗烈寒星（12 秒，四命延长 25%）；冰晶命中积攒寒辉（至多 8 层；脱战 30 秒清除仅作说明）',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:build_effects',
    },
    {
        'id': 'character:travelercryo.burst',
        'name': BURST_NAME,
        'phase': 'action',
        'condition': '施放元素爆发',
        'effect': '第 36 帧生成投矛并消耗全部寒辉提高倍率（满 8 层由 3 段增至 5 段）；辉映时改为直接星超导/星扩散伤害',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:build_effects',
    },
    {
        'id': 'character:travelercryo.a1',
        'name': A1_NAME,
        'phase': 'before_hit',
        'condition': '突破一，处于辉映·星超导且栗烈寒星在场',
        'effect': '普通攻击、重击、下落攻击转为无法覆盖的冰元素伤害，倍率 +80% 攻击力',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:travelercryo.a4',
        'name': A4_NAME,
        'phase': 'buffs',
        'condition': '突破四',
        'effect': '基于自身攻击力提升元素精通（8%，至多 160 点，Extra 属性）',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:collect_buffs',
    },
    {
        'id': 'character:travelercryo.c1',
        'name': CONSTELLATION_NAMES['c1'],
        'phase': 'on_reaction_damage',
        'condition': '一命，旅行者造成星烁反应伤害，0.5 秒限频',
        'effect': '恢复 5 点元素能量',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:on_reaction_damage',
    },
    {
        'id': 'character:travelercryo.c2',
        'name': CONSTELLATION_NAMES['c2'],
        'phase': 'after_hit / buffs / on_reaction_damage',
        'condition': '二命，冰晶命中敌人',
        'effect': '当前场上角色元素精通 +60（5 秒），触发星烁反应或造成星烁伤害后升为 +120',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:after_own_hit',
    },
    {
        'id': 'character:travelercryo.c4',
        'name': CONSTELLATION_NAMES['c4'],
        'phase': 'action',
        'condition': '四命，施放元素战技',
        'effect': '栗烈寒星持续时间延长 25%',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:build_effects',
    },
    {
        'id': 'character:travelercryo.c6',
        'name': CONSTELLATION_NAMES['c6'],
        'phase': 'action / prepare_reaction_damage',
        'condition': '六命，生成投矛消耗寒辉',
        'effect': '每层使队伍其他角色星烁反应伤害提升 5%（至多 40%），持续 15 秒',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:prepare_reaction_damage',
    },
    {
        'id': 'character:travelercryo.true_moon',
        'name': '重击·真月',
        'phase': 'on_reaction_damage / action',
        'condition': '全队造成星烁伤害每 2 秒叠 1 层冰点（上限 3）；3 层且寒星在场时重击（15 秒冷却）',
        'effect': '消耗全部冰点，重击转为冰/星烁伤害（倍率 +140% 攻击力，+2 寒辉，不吃突破一）',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:build_effects',
    },
    {
        'id': 'character:travelercryo.expire',
        'name': '状态到期',
        'phase': 'expiry',
        'condition': '栗烈寒星、限频或命座增益到期',
        'effect': '清除或重置对应状态',
        'implementation': 'gi_simulator.skills.traveler_cryo.mechanics:expire_traveler_cryo',
    },
    {
        'id': 'character:travelercryo.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座或队伍天赋加成',
        'effect': '爆发在 3 命提升 3 级；战技在 5 命提升 3 级；总等级封顶 15',
        'implementation': 'gi_simulator.skills.traveler_cryo.definition:talent_level',
    },
)
