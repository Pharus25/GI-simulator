"""旅行者（水）：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import TRAVELERHYDRO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.skills.traveler import BASIC_COMPONENTS, BASIC_PARAMETERS

CHARACTER_ID = TRAVELERHYDRO.character_id
SOURCE = 'character:travelerhydro'

DEFINITION = CharacterDefinition.for_character(
    TRAVELERHYDRO,
    {
        **BASIC_COMPONENTS,
        'skill_dewdrop': DamageComponent('combat2', 'param1', 'hydro', 'attack', 'skill'),
        'skill_torrent': DamageComponent('combat2', 'param2', 'hydro', 'attack', 'skill'),
        'spiritbreath_thorn': DamageComponent('combat2', 'param3', 'hydro', 'attack', 'skill'),
        'burst_tick': DamageComponent('combat3', 'param1', 'hydro', 'attack', 'burst'),
    },
    talent_upgrades={'combat2': 3, 'combat3': 5},
    extra_parameters={
        **BASIC_PARAMETERS,
        'thorn_interval': ('combat2', 'param4'),
        'suffusion_hp_cost': ('combat2', 'param5'),
        'suffusion_bonus_hp': ('combat2', 'param6'),
        'suffusion_hp_threshold': ('combat2', 'param7'),
        'skill_cooldown': ('combat2', 'param8'),
        'skill_hold_max_duration': ('combat2', 'param9'),
        'burst_duration': ('combat3', 'param2'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)

TALENT_NAMES = {
    'combat1': '异邦激流',
    'combat2': '水纹剑',
    'combat3': '扬水制流',
}

CONSTELLATION_NAMES = {
    'c1': '微澜的湖水',
    'c2': '潺涓的碧水',
    'c3': '激荡的波水',
    'c4': '倾落的迸水',
    'c5': '洄旋的曲水',
    'c6': '公义的潮水',
}

TERMS = {
    '露滴': ('talents', 'combat2'),
    '喷发激流': ('talents', 'combat2'),
    '灵息之刺': ('talents', 'combat2'),
    '充盈': ('talents', 'combat2'),
    '源水之滴': ('talents', 'passive1'),
    '水纹护盾': ('constellations', 'c4'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = '无染的澈水'
A4_NAME = '澄明的净水'
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 战技参数与时序常量（来自 gcsim internal/characters/traveler/common/hydro/skill.go）
SKILL_PARAMS = frozenset({'hold', 'hold_ticks', 'travel'})
DASH_PARAMS = frozenset({'pickup_droplets'})
BURST_PARAMS = frozenset({'hits'})
SKILL_HOLD_TICKS_MIN = 0
SKILL_HOLD_TICKS_MAX = 22
SKILL_HOLD_DEFAULT_TICKS = 22
SKILL_DEFAULT_TRAVEL = 6

SKILL_PRESS_HITMARK_AETHER = 25
SKILL_PRESS_HITMARK_LUMINE = 26
SKILL_PRESS_CD_START = 24
SKILL_PRESS_THORN_HITMARK = 70

SKILL_HOLD_0_CD_START = 11
SKILL_HOLD_0_TORRENT_HITMARK = 13
SKILL_HOLD_0_THORN_HITMARK = 57

SKILL_HOLD_CD_START = 56
SKILL_FIRST_DEWDROP_FRAME = 54
SKILL_DEWDROP_INTERVAL = 15
SKILL_HOLD_TORRENT_HITMARK = 57
SKILL_HOLD_THORN_HITMARK = 103

SKILL_PARTICLES_BASE = 3
SKILL_PARTICLES_EXTRA = 4
SKILL_PARTICLES_EXTRA_CHANCE = 0.33
SKILL_PARTICLE_ICD_FRAMES = 18  # 0.3 * 60
THORN_ICD_FRAMES = 540  # 9 * 60
SUFFUSION_ICD_FRAMES = 54  # 0.9 * 60
# 充盈生命值消耗：本地 param5 标为「4.00%生命值上限」，gcsim 使用 0.04 * CurrentHP()；以本地描述为准。

# 突破一 / 源水之滴（到期时间来自 gcsim internal/template/sourcewaterdroplet/sourcewaterdroplet.go）
A1_DROPLET_ICD_FRAMES = 60  # 1 * 60
A1_DROPLET_MAX_PER_SKILL = 4
A1_HEAL_PERCENT = 7.0
DROPLET_DURATION = 878 / 60.0
DROPLET_MAX_COUNT = 20

# 突破四：本地描述「此次施放期间通过充盈消耗的生命值总和的45%加到结束时的喷发激流」，上限 5000。
# gcsim 在动作开始时读取 a4Bonus 而使其落到下一次施放；按本地描述做在本次收尾。
A4_DRAIN_BONUS_RATIO = 0.45
A4_BONUS_CAP = 5000.0

# 爆发时序常量（来自 gcsim internal/characters/traveler/common/hydro/burst.go）
BURST_BASE_TICKS = 8
C2_BURST_TICKS = 14
BURST_TICK_INTERVAL = 30
BURST_FIRST_HITMARK_AETHER = 34
BURST_FIRST_HITMARK_LUMINE = 36
BURST_ENERGY_FRAME_AETHER = 4
BURST_ENERGY_FRAME_LUMINE = 6

# 命座常量
C1_ENERGY_RESTORE = 2.0
C4_SHIELD_HP_RATIO = 0.10
C4_SHIELD_REFRESH_ICD_FRAMES = 120  # 2 * 60
C4_SHIELD_KEY = 'travelerhydro.c4_shield'
C4_SHIELD_NAME = '水纹护盾'
C6_HEAL_PERCENT = 6.0

MECHANISMS = (
    {
        'id': 'character:travelerhydro.basic_attacks',
        'name': TALENT_NAMES['combat1'],
        'phase': 'action',
        'condition': '施放普攻、重击或下落攻击',
        'effect': '5 段普攻、2 段重击（空与荧倍率与帧数不同）及下落攻击；共用标准附着冷却',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerhydro.skill',
        'name': SKILL_NAME,
        'phase': 'action / battle',
        'condition': '点按（skill）或长按（skill_hold，hold_ticks=0..22、travel 默认 6）',
        'effect': '点按或 hold_ticks=0 仅释放喷发激流；长按第 54 帧起每 15 帧发射露滴（0 帧快照、+1 帧命中，ICD 组 TravelerDewdrop 90 帧 1,0×7），结束时释放喷发激流并产 3 枚水微粒（33% 概率 4 枚）',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerhydro.suffusion',
        'name': '充盈',
        'phase': 'action / before_hit / battle',
        'condition': '长按水纹剑发射露滴时，生命值高于 50% 且每 0.9 秒一次',
        'effect': '消耗 4% 生命值上限，使该枚露滴附加基于生命值上限的伤害（10 级 1.152%）',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:apply_suffusion_drain',
    },
    {
        'id': 'character:travelerhydro.spiritbreath_thorn',
        'name': '灵息之刺',
        'phase': 'action / battle',
        'condition': '释放喷发激流后，9 秒限频',
        'effect': '造成具有芒性的水元素伤害（0 单位元素量）',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerhydro.burst',
        'name': BURST_NAME,
        'phase': 'action / battle',
        'condition': '施放元素爆发，施放时锁定面板',
        'effect': '每 30 帧造成水元素伤害，持续 8 段（二命 14 段）；ICD 组 TravelerBurst（480 帧，序列 1,0,0,0,1,0,0,0,1,0,0,0）',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerhydro.a1',
        'name': A1_NAME,
        'phase': 'battle',
        'condition': '突破等级 >= 1，长按露滴命中敌人（1 秒限频，每次施放至多 4 枚）；旅行者冲刺（pickup_droplets）拾取',
        'effect': '生成源水之滴（与那维莱特、希格雯共用）；每拾取 1 枚恢复旅行者 7% 生命值上限',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:pickup_droplets',
    },
    {
        'id': 'character:travelerhydro.a4',
        'name': A4_NAME,
        'phase': 'before_hit / battle',
        'condition': '突破等级 >= 4，长按水纹剑期间通过充盈消耗了生命值',
        'effect': '此次施放结束时的喷发激流伤害提高，提高值为消耗生命值总和的 45%（上限 5000）',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:travelerhydro.c1',
        'name': C1_NAME,
        'phase': 'battle',
        'condition': '解锁一命且突破等级 >= 1，旅行者拾取源水之滴',
        'effect': '每枚源水之滴恢复 2 点元素能量',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:pickup_droplets',
    },
    {
        'id': 'character:travelerhydro.c2',
        'name': C2_NAME,
        'phase': 'action / battle',
        'condition': '解锁二命',
        'effect': '浮水泡沫持续时间延长 3 秒（总计 14 段攻击）',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:build_effects',
    },
    {
        'id': 'character:travelerhydro.c4',
        'name': C4_NAME,
        'phase': 'battle',
        'condition': '解锁四命，施放水纹剑期间',
        'effect': '生成吸收量为生命值上限 10% 的水纹护盾（对水伤 250% 吸收），动作结束后 1 帧移除；露滴命中每 2 秒补满或重新生成',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:make_c4_shield_event',
    },
    {
        'id': 'character:travelerhydro.c6',
        'name': C6_NAME,
        'phase': 'battle',
        'condition': '解锁六命且突破等级 >= 1，旅行者拾取源水之滴',
        'effect': '为队伍中生命值百分比最低的角色恢复其生命值上限 6% 的生命值（受旅行者治疗加成影响）',
        'implementation': 'gi_simulator.skills.traveler_hydro.mechanics:pickup_droplets',
    },
)
