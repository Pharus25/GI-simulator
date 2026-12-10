"""林尼：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import LYNEY
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = LYNEY.character_id
ENERGY_MAX = 60

TALENT_NAMES = {
    'combat1': '迫牌易位式',
    'combat2': '眩惑光戏法',
    'combat3': '大魔术·灵迹巡游',
    'passive1': '惊险演出',
    'passive2': '完场喝彩',
}
CONSTELLATION_NAMES = {
    'c1': '空取奇思的手艺',
    'c2': '巧言贴耳的诱引',
    'c3': '玄迷灵敏的指法',
    'c4': '熟稔习练的筹谋',
    'c5': '穿越隐秘的通术',
    'c6': '违心的笑',
}
TERMS = {
    '隐具魔术箭': ('talents', 'combat1'),
    '怪笑猫猫帽': ('talents', 'combat1'),
    '隐具余数': ('talents', 'combat1'),
    '礼花术弹': ('talents', 'combat1'),
    '灵息之刺': ('talents', 'combat1'),
    '怪笑帽帽猫': ('talents', 'combat3'),
    '集意专注': ('constellations', 'c2'),
    '礼花术弹·重奏': ('constellations', 'c6'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

PROP_SURPLUS_TERM = '隐具余数'
HAT_TERM = '怪笑猫猫帽'
PYROTECHNIC_TERM = '礼花术弹'
THORN_TERM = '灵息之刺'
C2_TERM = '集意专注'
C6_TERM = '礼花术弹·重奏'

# 机制数值常量（本地天赋/命座描述及 gcsim）
PROP_MAX_STACKS = 5
PROP_HP_THRESHOLD = 0.6
PROP_HP_TOLERANCE = 1e-7
PROP_OUT_OF_COMBAT_SECONDS = 30.0

HAT_MAX_BASE = 1
HAT_MAX_C1 = 2
HAT_AIMED_DURATION_FRAMES = 238
HAT_BURST_DURATION_FRAMES = 245

A1_ENERGY_RESTORE = 3.0
A1_ATK_BONUS_PERCENT = 80.0

A4_BASE_BONUS = 60.0
A4_EXTRA_PER_PYRO = 20.0
A4_MAX_BONUS = 100.0

C1_ICD_SECONDS = 15.0
C1_ICD_FRAMES = 900

C2_INTERVAL_SECONDS = 2.0
C2_INTERVAL_FRAMES = 120
C2_CRIT_DAMAGE_PER_STACK = 20.0
C2_MAX_STACKS = 3

C4_PYRO_RES_SHRED = 20.0
C4_DURATION = 6.0

C6_DAMAGE_RATIO = 0.8

# 帧数据与动作参数（gcsim）
DEFAULT_TRAVEL = 10
DEFAULT_C6_TRAVEL = 10
DEFAULT_PYROTECHNIC_TRAVEL = 36

NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel', 'c6_travel', 'pyrotechnic_travel', 'weakspot'))

AIMED_HITMARKS = {0: 15, 1: 72, 2: 103}
AIMED_DURATIONS = {0: 23, 1: 80, 2: 111}

THORN_DELAY_FRAMES = 42
THORN_ICD_FRAMES = 360  # 6s

SKILL_HITMARK = 18
SKILL_EXPLODE_DELAY = 13
SKILL_CD_START = 15
SKILL_CD_FRAMES = 900
SKILL_PARTICLE_COUNT = 5
SKILL_PARTICLE_ICD_FRAMES = 18  # 0.3s

BURST_START_FRAME = 100
BURST_FIRST_TICK_DELAY = 12
BURST_TICK_INTERVAL = 9  # 0.15s * 60
BURST_DURATION_FRAMES = 182
BURST_EXPLOSION_DELAY = 6
BURST_CD_FRAMES = 900
BURST_ENERGY_FRAME = 8

PYROTECHNIC_ICD_GROUP = 'lyney.pyrotechnic'
PYROTECHNIC_ENHANCED_ICD_GROUP = 'lyney.pyrotechnic_enhanced'
PYROTECHNIC_ICD_FRAMES = 150.0
PYROTECHNIC_ICD_HITS = 3

DEFINITION = CharacterDefinition.for_character(
    LYNEY,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'plunge_collision': DamageComponent('combat1', 'param6', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
        'aimed_shot': DamageComponent('combat1', 'param9', 'none', 'attack', 'charged'),
        'charged_attack_1': DamageComponent('combat1', 'param10', 'pyro', 'attack', 'charged'),
        'prop_arrow': DamageComponent('combat1', 'param11', 'pyro', 'attack', 'charged'),
        'pyrotechnic_strike': DamageComponent('combat1', 'param15', 'pyro', 'attack', 'charged'),
        'spiritbreath_thorn': DamageComponent('combat1', 'param16', 'pyro', 'attack', 'charged'),
        'skill': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
        'burst': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
        'explosive_firework': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
    },
    talent_upgrades={'combat1': 3, 'combat3': 5},
    extra_parameters={
        'prop_hp_cost': ('combat1', 'param12'),
        'hat_hp_ratio': ('combat1', 'param13'),
        'hat_duration': ('combat1', 'param14'),
        'thorn_interval': ('combat1', 'param17'),
        'skill_bonus_per_stack': ('combat2', 'param2'),
        'skill_heal_per_stack': ('combat2', 'param3'),
        'skill_cooldown': ('combat2', 'param5'),
        'burst_duration': ('combat3', 'param3'),
        'burst_cooldown': ('combat3', 'param4'),
        'burst_energy': ('combat3', 'param5'),
    },
)

MECHANISMS = (
    {
        'id': 'character:lyney.prop_arrow',
        'name': '隐具魔术箭与隐具余数',
        'phase': 'build_effects / sample_cast',
        'condition': '二段蓄力发射隐具魔术箭时，当前生命值高于 60%',
        'effect': '消耗 20% 生命值上限（最低降至 60%），获得 1 层「隐具余数」（上限 5 层），并在命中时召唤怪笑猫猫帽',
        'implementation': 'gi_simulator.skills.lyney.mechanics:drain_for_prop_arrow',
    },
    {
        'id': 'character:lyney.grin_malkin_hat',
        'name': '怪笑猫猫帽与礼花术弹',
        'phase': 'followup / battle_adapter',
        'condition': '隐具魔术箭或爆发礼花召唤；到期、被顶替或被战技引爆时',
        'effect': '按创建时快照面板发射礼花术弹造成火元素重击伤害（战技引爆改为钝击与独立附着冷却）',
        'implementation': 'gi_simulator.skills.lyney.battle:battle_adapter',
    },
    {
        'id': 'character:lyney.spiritbreath_thorn',
        'name': '始基力：芒性 · 灵息之刺',
        'phase': 'battle_adapter',
        'condition': '隐具魔术箭命中后，每 6 秒至多一次',
        'effect': '42 帧后降下灵息之刺造成 0U 火元素重击伤害',
        'implementation': 'gi_simulator.skills.lyney.battle:battle_adapter',
    },
    {
        'id': 'character:lyney.skill',
        'name': '眩惑光戏法',
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素战技（非怪笑帽帽猫状态）',
        'effect': '清除全部「隐具余数」，每层提高战技倍率并恢复 20% 生命值上限；引爆场上全部怪笑猫猫帽',
        'implementation': 'gi_simulator.skills.lyney.mechanics:build_effects',
    },
    {
        'id': 'character:lyney.burst',
        'name': '大魔术·灵迹巡游',
        'phase': 'build_effects / battle_adapter',
        'condition': '施放元素爆发，持续 3 秒（可提前施放战技解除）',
        'effect': '化形为怪笑帽帽猫对身边敌人造成至多一次火伤；结束时引爆礼花造成火元素爆发伤害、召唤 1 顶帽子并获得 1 层隐具余数',
        'implementation': 'gi_simulator.skills.lyney.mechanics:build_effects',
    },
    {
        'id': 'character:lyney.a1',
        'name': '惊险演出（突破一）',
        'phase': 'before_hit / after_hit',
        'condition': '隐具魔术箭消耗了生命值时召唤的怪笑猫猫帽命中敌人',
        'effect': '该顶帽子造成的礼花术弹倍率提高 80% 攻击力，并在命中时恢复 3 点元素能量（每顶一次）',
        'implementation': 'gi_simulator.skills.lyney.mechanics:after_hit',
    },
    {
        'id': 'character:lyney.a4',
        'name': '完场喝彩（突破二）',
        'phase': 'before_hit',
        'condition': '林尼对处于火元素影响下的敌人造成伤害',
        'effect': '伤害提升 60%，队伍中每名其他火元素角色额外提升 20%，上限 100%（命中时实时判定）',
        'implementation': 'gi_simulator.skills.lyney.mechanics:before_hit',
        'snapshot': 'live',
    },
    {
        'id': 'character:lyney.c1',
        'name': '空取奇思的手艺（一命）',
        'phase': 'battle_adapter / mechanics',
        'condition': '解锁一命；隐具魔术箭命中（15 秒冷却）',
        'effect': '怪笑猫猫帽上限提升至 2 顶；隐具魔术箭额外召唤 1 顶帽子并额外获得 1 层隐具余数',
        'implementation': 'gi_simulator.skills.lyney.mechanics:summon_hat',
    },
    {
        'id': 'character:lyney.c2',
        'name': '巧言贴耳的诱引（二命）',
        'phase': 'collect_buffs / battle_adapter',
        'condition': '解锁二命且林尼在场上，每 2 秒叠 1 层（至多 3 层），退场清除',
        'effect': '每层「集意专注」提高 20% 暴击伤害',
        'implementation': 'gi_simulator.skills.lyney.mechanics:collect_buffs',
    },
    {
        'id': 'character:lyney.c4',
        'name': '熟稔习练的筹谋（四命）',
        'phase': 'after_hit',
        'condition': '解锁四命，火元素重击命中敌人后',
        'effect': '目标火元素抗性降低 20%，持续 6 秒',
        'implementation': 'gi_simulator.skills.lyney.mechanics:after_hit',
    },
    {
        'id': 'character:lyney.c6',
        'name': '违心的笑（六命）',
        'phase': 'build_effects / battle_adapter',
        'condition': '解锁六命，发射隐具魔术箭时',
        'effect': '额外发射一枚礼花术弹·重奏，造成礼花术弹 80% 的火元素重击伤害',
        'implementation': 'gi_simulator.skills.lyney.mechanics:before_hit',
    },
)
