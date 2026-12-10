"""希格雯：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import SIGEWINNE
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = SIGEWINNE.character_id
ENERGY_MAX = 70
SOURCE = 'character:sigewinne'

DEFINITION = CharacterDefinition.for_character(
    SIGEWINNE,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'plunge_collision': DamageComponent('combat1', 'param4', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param5', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param6', 'none', 'attack', 'plunge'),
        'aimed_shot': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
        'charged_attack_1': DamageComponent('combat1', 'param8', 'hydro', 'attack', 'charged'),
        'mini_stration_bubble': DamageComponent('combat1', 'param9', 'hydro', 'attack', 'charged'),
        'bubblebalm': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'skill'),
        'surging_blade': DamageComponent('combat2', 'param7', 'hydro', 'hp', 'skill'),
        'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        'bubble_heal_percent': ('combat2', 'param2'),
        'bubble_heal_flat': ('combat2', 'param3'),
        'final_heal_percent': ('combat2', 'param4'),
        'surging_blade_interval': ('combat2', 'param8'),
        'skill_cooldown': ('combat2', 'param9'),
        'burst_cooldown': ('combat3', 'param2'),
        'burst_energy': ('combat3', 'param3'),
        'burst_duration': ('combat3', 'param4'),
    },
)

SKILL_NAME = '弹跳水疗法'
BURST_NAME = '过饱和心意注射'
A1_NAME = '应有适当的休憩'
A4_NAME = '细致入微的诊疗'
TALENT_NAMES = {
    'combat1': '靶向治疗',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
C1_NAME = '「最快乐的精灵，可否懂得焦虑」'
C2_NAME = '「最仁慈的精灵，可否化解仇敌」'
C4_NAME = '「最美丽的精灵，可否拒绝衰朽」'
C6_NAME = '「最光辉的精灵，可否为我祷告」'
CONSTELLATION_NAMES = {
    'c1': C1_NAME,
    'c2': C2_NAME,
    'c4': C4_NAME,
    'c6': C6_NAME,
}
BUBBLE_NAME = '激愈水球'
MINI_BUBBLE_NAME = '小小关心气泡'
SURGING_BLADE_NAME = '流涌之刃'
DROPLET_NAME = '源水之滴'
CONVALESCENCE_NAME = '半强制静养'
C2_SHIELD_NAME = '水球护盾'
TERMS = {
    BUBBLE_NAME: ('talents', 'combat2'),
    MINI_BUBBLE_NAME: ('talents', 'combat1'),
    SURGING_BLADE_NAME: ('talents', 'combat2'),
    DROPLET_NAME: ('talents', 'combat2'),
    CONVALESCENCE_NAME: ('talents', 'passive1'),
    C2_SHIELD_NAME: ('constellations', 'c2'),
}

# 战技弹跳与生命之契常量（gcsim / 上游描述）
BASE_BOUNCES = 5
C1_EXTRA_BOUNCES = 3
BUBBLE_TIER_MAX = 2
BUBBLE_TIER_BONUS = 5.0  # 每级 +5% 激愈水球伤害与治疗量
DROPLETS_PER_SKILL = 2
DROPLET_DURATION = 15.0  # 秒；源水之滴存在时间（同那维莱特）
BOND_PCT_PER_DROPLET = 0.10  # 每枚源水之滴赋予生命值上限 10% 的生命之契
BOND_ENERGY_RATIO = 2000.0  # 每清除 2000 点生命之契恢复 1 点能量
BOND_ENERGY_CAP = 5.0

# 突破一：半强制静养
A1_DURATION = 18.0
A1_HYDRO_BONUS = 8.0
A1_INITIAL_STACKS = 10
A1_HP_THRESHOLD = 30000.0
A1_FLAT_PER_1000_HP = 80.0
A1_FLAT_CAP = 2800.0
C1_FLAT_PER_1000_HP = 100.0
C1_FLAT_CAP = 3500.0

# 突破四：细致入微的诊疗
A4_HEAL_PER_1000_BOND = 3.0  # 每 1000 点生命之契 +3% 治疗加成
A4_HEAL_CAP = 30.0

# 二命 / 六命
C2_SHIELD_HP_RATIO = 0.30
C2_SHIELD_DURATION = 15.0
C2_HYDRO_SHRED = 35.0
C2_SHRED_DURATION = 8.0
C6_CRIT_RATE_PER_1000_HP = 0.4
C6_CRIT_RATE_CAP = 20.0
C6_CRIT_DMG_PER_1000_HP = 2.2
C6_CRIT_DMG_CAP = 110.0
C6_DURATION = 15.0

# 按帧战斗时序常量（均取自 ../gcsim/internal/characters/sigewinne/）
DEFAULT_TRAVEL = 10
NORMAL_HITMARKS = (12, 14, 38)
AIMED_HITMARKS = (14, 86, 103)
AIMED_DURATIONS = (23, 94, 112)
SKILL_CD_STARTS = (16, 40, 66)
SKILL_HITMARKS = (35, 66, 90)
SKILL_DURATIONS = (41, 56, 89)
BUBBLE_HIT_INTERVAL = 107
DROPLET_SPAWN_OFFSET = 4  # skillCDStart + 4 帧生成 2 枚源水之滴
SURGING_BLADE_HITMARK = 40
SURGING_BLADE_ICD_FRAMES = 600
SKILL_PARTICLES = 4

BURST_CHARGE_FRAMES = 99
BURST_TICK_INTERVAL = 25
BURST_MAX_DURATION_BASE = 241 - BURST_CHARGE_FRAMES  # 142 -> 6 波
BURST_MAX_DURATION_C4 = 425 - BURST_CHARGE_FRAMES    # 326 -> 14 波
BURST_END_LAG = {
    'normal': 269 - 241,
    'charged': 269 - 241,
    'skill': 271 - 241,
    'burst': 271 - 241,
    'walk': 258 - 241,
    'dash': 0,
    'jump': 0,
    'swap': 245 - 241,
}

NORMAL_PARAMS = frozenset({'travel'})
AIM_PARAMS = frozenset({'hold', 'travel', 'weakspot'})
SKILL_PARAMS = frozenset({'hold'})
BURST_PARAMS = frozenset({'ticks'})
DASH_PARAMS = frozenset({'pickup_droplets'})

MECHANISMS = (
    {
        'id': 'character:sigewinne.skill',
        'name': SKILL_NAME,
        'phase': 'action',
        'condition': '施放元素战技（可点按或两段长按蓄力）',
        'effect': '发射激愈水球弹跳 5 次，按生命值上限造成水伤、治疗除自身外全队并在末次治疗自身；产生 2 枚源水之滴并触发流涌之刃',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:cast_skill',
    },
    {
        'id': 'character:sigewinne.bubble_tier',
        'name': '蓄力激愈水球',
        'phase': 'before_hit / prepare_healing',
        'condition': '长按蓄力施放战技（1/2 级）',
        'effect': '每级使激愈水球伤害与治疗量提升 5%，每次弹跳降低 1 级',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:apply_hit_modifiers',
        'snapshot': 'live',
    },
    {
        'id': 'character:sigewinne.bond_energy',
        'name': '源水之滴与生命之契回能',
        'phase': 'action / on_health_events',
        'condition': '吸收源水之滴获得生命值上限 10% 的生命之契，且生命之契被清除时',
        'effect': '每清除 2000 点生命之契恢复 1 点元素能量，至多 5 点',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:on_health_events',
    },
    {
        'id': 'character:sigewinne.burst',
        'name': BURST_NAME,
        'phase': 'action',
        'condition': '施放元素爆发',
        'effect': '吸收附近源水之滴，并基于生命值上限持续造成水元素范围伤害',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:cast_burst',
    },
    {
        'id': 'character:sigewinne.a1',
        'name': A1_NAME,
        'phase': 'action / buffs / before_hit',
        'condition': '解锁突破一后施放战技，持续 18 秒（10 层静养计数）',
        'effect': '希格雯获得 8% 水元素伤害加成；后台队友元素战技命中时消耗 1 层，按希格雯超过 30000 的生命值上限每 1000 点提升 80 点伤害（上限 2800）',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:sigewinne.a4',
        'name': A4_NAME,
        'phase': 'buffs',
        'condition': '解锁突破四',
        'effect': '基于全队当前生命之契总和，每 1000 点提升希格雯 3% 治疗加成（上限 30%）',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:collect_buffs',
    },
    {
        'id': 'character:sigewinne.c1',
        'name': C1_NAME,
        'phase': 'action / before_hit',
        'condition': '解锁一命',
        'effect': '激愈水球额外弹跳 3 次且前 3 次不降级；每次弹跳增加 1 层静养计数；静养计数改为每 1000 点生命值上限提升 100 点伤害（上限 3500）',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:sigewinne.c2',
        'name': C2_NAME,
        'phase': 'action / after_hit',
        'condition': '解锁二命',
        'effect': '施放战技与爆发期间生成生命值上限 30% 的水球护盾；激愈水球或过饱和心意注射命中敌人后降低其 35% 水抗，持续 8 秒',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:after_hit',
    },
    {
        'id': 'character:sigewinne.c4',
        'name': C4_NAME,
        'phase': 'action',
        'condition': '解锁四命',
        'effect': '过饱和心意注射的持续时间延长 3 秒',
        'implementation': 'gi_simulator.skills.sigewinne.battle:battle_adapter',
    },
    {
        'id': 'character:sigewinne.c6',
        'name': C6_NAME,
        'phase': 'after_healing / before_hit',
        'condition': '解锁六命且希格雯进行治疗后 15 秒内',
        'effect': '基于生命值上限每 1000 点提升过饱和心意注射 0.4% 暴击率（上限 20%）与 2.2% 暴击伤害（上限 110%）',
        'implementation': 'gi_simulator.skills.sigewinne.mechanics:apply_hit_modifiers',
    },
)
