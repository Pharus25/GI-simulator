"""旅行者·风：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import TRAVELERANEMO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.skills.traveler import BASIC_COMPONENTS, BASIC_PARAMETERS

CHARACTER_ID = TRAVELERANEMO.character_id

# 战技附加元素伤害倍率本地数据未单独列出，按 gcsim stats.go（skill*Absorb / skill* = 0.25）取主倍率的 25%。
SKILL_ABSORB_RATIO = 0.25
# 突破一风刃固定倍率（60% 攻击力）。
A1_RATIO = 60.0

DEFINITION = CharacterDefinition.for_character(
    TRAVELERANEMO,
    {
        **BASIC_COMPONENTS,
        'skill_initial_cutting': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
        'skill_initial_cutting_absorb': DamageComponent(
            'combat2', 'param1', 'none', 'attack', 'skill', ratio=SKILL_ABSORB_RATIO
        ),
        'skill_max_cutting': DamageComponent('combat2', 'param2', 'anemo', 'attack', 'skill'),
        'skill_max_cutting_absorb': DamageComponent(
            'combat2', 'param2', 'none', 'attack', 'skill', ratio=SKILL_ABSORB_RATIO
        ),
        'skill_initial_storm': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'skill'),
        'skill_initial_storm_absorb': DamageComponent(
            'combat2', 'param3', 'none', 'attack', 'skill', ratio=SKILL_ABSORB_RATIO
        ),
        'skill_max_storm': DamageComponent('combat2', 'param4', 'anemo', 'attack', 'skill'),
        'skill_max_storm_absorb': DamageComponent(
            'combat2', 'param4', 'none', 'attack', 'skill', ratio=SKILL_ABSORB_RATIO
        ),
        # 注：本地 combat3 param1/param2 为 80.8%/24.8%（10 级 145.44%/44.64%），
        # gcsim stats.go 为 37.6%/18.8%（10 级 67.68%/33.84%）；以本地数据为准。
        'burst_dot': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
        'burst_absorb': DamageComponent('combat3', 'param2', 'none', 'attack', 'burst'),
        'a1_wind_blade': DamageComponent(
            None, None, 'anemo', 'attack', 'normal', fixed_multiplier=A1_RATIO, name='裂空之风'
        ),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        **BASIC_PARAMETERS,
        'skill_cooldown_base': ('combat2', 'param5'),
        'skill_cooldown_max': ('combat2', 'param6'),
        'burst_duration': ('combat3', 'param3'),
        'burst_cooldown': ('combat3', 'param4'),
        'burst_energy': ('combat3', 'param5'),
    },
)

TALENT_NAMES = {
    'combat1': '异邦铁风',
    'combat2': '风涡剑',
    'combat3': '风息激荡',
}

CONSTELLATION_NAMES = {
    'c1': '回转的怒风',
    'c2': '革新的旋风',
    'c3': '天地的刚风',
    'c4': '眷护的和风',
    'c5': '群星的涡风',
    'c6': '纠缠的信风',
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = '裂空之风'
A4_NAME = '复苏之风'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 战技参数与时序常量（来自 gcsim internal/characters/traveler/common/anemo/skill.go）
SKILL_PARAMS = frozenset({'hold', 'hold_ticks'})
SKILL_HOLD_MIN = 1
SKILL_HOLD_MAX = 6
SKILL_HOLD_DEFAULT = 6
SKILL_PRESS_HITMARK = 34
SKILL_HOLD_FIRST_TICK = 31
SKILL_HOLD_TICK_INTERVAL = 15
SKILL_HOLD_TRANSITION_EXTRA = 5  # 第 2 -> 3 段额外 5 帧
SKILL_HOLD_STORM_OFFSET = 5      # 末段切割后 5 帧引爆
SKILL_HOLD_COOLDOWN_OFFSET = 5   # 冷却在爆风前 5 帧（即末段切割帧）起算
SKILL_ABSORB_FIRST_CHECK = 32    # 首段切割后 1 帧开始检测
SKILL_ABSORB_INTERVAL_FRAMES = 18
SKILL_PARTICLES_PRESS = 2
SKILL_PARTICLES_HOLD_BASE = 3
SKILL_PARTICLES_HOLD_EXTRA_CHANCE = 0.33
SKILL_PARTICLE_ICD_FRAMES = 36   # 0.6 * 60
ABSORB_PRIORITY = ('cryo', 'pyro', 'hydro', 'electro')

# 爆发时序常量（来自 gcsim internal/characters/traveler/common/anemo/burst.go）
BURST_TICKS = 9
BURST_FIRST_TICK = 94
BURST_TICK_INTERVAL = 30
BURST_HITMARK_AETHER = 96
BURST_HITMARK_LUMINE = 94
BURST_ABSORB_START = 39
BURST_ABSORB_INTERVAL = 18

# 突破与命座常量
A1_HITMARK_AETHER = 19
A1_HITMARK_LUMINE = 21
A4_HEAL_PERCENT = 2.0
A4_HEAL_TICKS = 5
A4_HEAL_INTERVAL_SECONDS = 1.0
A4_ICD_SECONDS = 5.0
C2_ER_BONUS = 16.0
C4_DMG_REDUCTION = 10.0
C6_RES_SHRED = 20.0
C6_DURATION = 10.0

MECHANISMS = (
    {
        'id': 'character:traveleranemo.basic_attacks',
        'name': TALENT_NAMES['combat1'],
        'phase': 'action',
        'condition': '施放普攻、重击或下落攻击',
        'effect': '5 段普攻、2 段重击及下落攻击（空与荧动作帧与重击第 2 段倍率不同）；与普攻共用标准附着冷却',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:build_effects',
    },
    {
        'id': 'character:traveleranemo.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '施放点按（skill）或长按战技（skill_hold，hold_ticks=1~6，默认 6）',
        'effect': '点按造成初始爆风伤害（5 秒冷却，命中产 2 球）；长按持续切割（前 2 次初始切割，第 3~6 次最大切割），结束时造成爆风（>=2 次为最大爆风、8 秒冷却、命中产 3 球且 33% 额外 1 球；1 次为初始爆风、5 秒冷却、产 2 球）；长按首段后 1 帧起每 18 帧检测元素转化（仅一次），转化后各切割与爆风额外造成 25% 主倍率的对应元素伤害',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:build_effects',
    },
    {
        'id': 'character:traveleranemo.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放元素爆发，施放时锁定面板，第 94 帧起每 30 帧造成一次风伤（共 9 次）',
        'effect': '第 39 帧起每 18 帧检测元素转化（仅一次），转化后每次风伤同帧额外造成 2U、无附着冷却的对应元素附加伤害（沿用爆发锁面板）',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:build_effects',
    },
    {
        'id': 'character:traveleranemo.a1',
        'name': A1_NAME,
        'phase': 'action / battle',
        'condition': '突破等级 >= 1 且施放第 5 段普通攻击',
        'effect': '额外打出一道风刃（空 19 帧、荧 21 帧），造成 60% 攻击力的风元素普通攻击伤害（1U、无附着冷却）',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:build_effects',
    },
    {
        'id': 'character:traveleranemo.a4',
        'name': A4_NAME,
        'phase': 'after_hit',
        'condition': '突破等级 >= 4 且用风涡剑击败敌人（每 5 秒至多触发一次）',
        'effect': '之后 5 秒内每秒恢复 2% 最大生命值；单目标按帧战斗模型不模拟敌人被击败，显式动作通过 enemy_defeated=True 触发',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:after_hit',
    },
    {
        'id': 'character:traveleranemo.c1',
        'name': C1_NAME,
        'phase': 'action',
        'condition': '解锁一命',
        'effect': '风涡剑可缓慢牵引周围 5 米内的敌人与物体；无伤害数值变化，单目标模型下不模拟',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:build_effects',
    },
    {
        'id': 'character:traveleranemo.c2',
        'name': C2_NAME,
        'phase': 'buffs',
        'condition': '解锁二命',
        'effect': '元素充能效率提升 16%（常驻面板属性）',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:collect_buffs',
    },
    {
        'id': 'character:traveleranemo.c4',
        'name': C4_NAME,
        'phase': 'action',
        'condition': '解锁四命，风涡剑持续期间',
        'effect': '受到的伤害降低 10%；无对敌伤害影响，仅登记为机制说明',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:build_effects',
    },
    {
        'id': 'character:traveleranemo.c6',
        'name': C6_NAME,
        'phase': 'after_hit',
        'condition': '解锁六命且风息激荡命中敌人',
        'effect': '使目标风元素抗性降低 20%（10 秒）；若发生元素转化，附加元素伤害命中时也使目标对应元素抗性降低 20%（10 秒，两者独立）',
        'implementation': 'gi_simulator.skills.traveler_anemo.mechanics:after_hit',
    },
)
