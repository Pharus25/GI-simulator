"""千织：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import CHIORI
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = CHIORI.character_id

DEFINITION = CharacterDefinition.for_character(CHIORI, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    # 下坠期间伤害（low/high_plunge[collision=1]）：gcsim 没有碰撞帧，按惯例取低空下落命中前 6 帧（timings.json 第 35 帧）。
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill_upward_sweep': DamageComponent('combat2', 'param5', 'geo', 'attack', 'skill'),
    'tamoto': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill'),
    'tamoto_construct': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill'),
    'a1_tapestry': DamageComponent('combat2', 'param5', 'geo', 'attack', 'skill'),
    'kinu': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'geo', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'tamoto_def_ratio': ('combat2', 'param2'),
    'tamoto_duration': ('combat2', 'param3'),
    'tamoto_interval': ('combat2', 'param4'),
    'upward_sweep_def_ratio': ('combat2', 'param6'),
    'skill_cooldown': ('combat2', 'param7'),
    'burst_def_ratio': ('combat3', 'param2'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

SKILL_NAME = '羽袖一触'
BURST_NAME = '二刀之形·比翼'
A1_NAME = '量体裁衣'
A4_NAME = '锦上添花'
C1_NAME = '正绢六通'
C2_NAME = '落染五色'
C3_NAME = '缀锦四分'
C4_NAME = '衣裁三礼'
C5_NAME = '绫羽二重'
C6_NAME = '万理一空'

TALENT_NAMES = {
    'combat1': '心织刀流',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
CONSTELLATION_NAMES = {
    'c1': C1_NAME,
    'c2': C2_NAME,
    'c3': C3_NAME,
    'c4': C4_NAME,
    'c5': C5_NAME,
    'c6': C6_NAME,
}
TERMS = {
    '织锦': ('talents', 'passive1'),
    '裁锦': ('talents', 'passive1'),
    '当意即妙': ('talents', 'passive1'),
    '袖': ('talents', 'combat2'),
    '绢': ('constellations', 'c2'),
}

# 战技与人偶帧参数（来自 gcsim）
SKILL_PARAMS = frozenset({'hold'})
SKILL_HITMARKS = (21, 37)  # 点按 / 长按上挑攻击命中帧
SKILL_CD_STARTS = (19, 34)  # 点按 / 长按开始冷却与唤出第一只「袖」的帧
A1_WINDOW_STARTS = (26, 42)  # 「量体裁衣」判定窗口起点
A1_WINDOW_DURATIONS = (78, 77)  # 「量体裁衣」判定窗口长度

# 「袖」存在时间按 gcsim 取 17.5 秒（1050 帧；上游参数记录为 17 秒，两者均完整攻击 5 次）。
TAMOTO_DURATION_FRAMES = 1050
TAMOTO_FIRST_TICK = 36  # 0.6s
TAMOTO_CONSTRUCT_FIRST_TICK = 72  # 1.2s
TAMOTO_INTERVAL = 216  # 3.6s
TAMOTO_ATTACK_DELAY = 5  # 0.08s
TAMOTO_CONSTRUCT_CHECK_INTERVAL = 30  # 0.5s
PARTICLE_GATE_FRAMES = 180  # 3s 产球冷却
PARTICLE_DOUBLE_CHANCE = 0.2  # 20% 概率产出 2 颗微粒，否则 1 颗

# 突破天赋
A1_TAPESTRY_DURATION = 8.0
A1_TAPESTRY_ICD = 2.0
A1_TAPESTRY_MAX_HITS = 2
A1_TAPESTRY_DELAY = 1
A1_TAILORING_DURATION = 5.0
A4_GEO_BONUS = 20.0
A4_DURATION = 20.0

# 爆发与命座
BURST_SNAPSHOT_FRAME = 91
BURST_HITMARK = 92
KINU_DMG_RATIO = 1.7
KINU_DURATION_FRAMES = 180
KINU_FIRST_TICK = 36
KINU_ATTACK_DELAY = 5
C2_DURATION_FRAMES = 600
C2_INTERVAL_FRAMES = 180
C4_DURATION = 8.0
C4_LOCKOUT = 15.0
C4_ICD = 1.0
C4_MAX_HITS = 3
C6_SKILL_CDR = 12.0
C6_NA_DEF_RATIO = 2.35

# 按帧战斗中用于识别岩元素创造物的技能来源（当前仓库已实现的岩造物创造技能）
CONSTRUCT_SOURCE_DURATIONS = {
    'zhongli.stele': 1860,
    'albedo.skill': 1800,
    'aratakiitto.skill': 360,
}

MECHANISMS = (
    {
        'id': 'character:chiori.skill',
        'name': SKILL_NAME,
        'phase': 'build_effects / before_hit',
        'condition': '施放战技（支持 hold=0 点按 / hold=1 长按）',
        'effect': '突进造成上挑攻击岩元素伤害（基于攻击力与防御力），并唤出自动制御人形「袖」定期斩切；'
                  '存在期间若附近存在或创造岩元素创造物，额外唤出一名「袖」（至多 1 名）；「袖」命中每 3 秒产 1 颗岩微粒（20% 概率 2 颗）',
        'implementation': 'gi_simulator.skills.chiori.mechanics:build_effects',
    },
    {
        'id': 'character:chiori.a1',
        'name': A1_NAME,
        'phase': 'build_effects / after_hit / before_hit',
        'condition': '解锁突破一并在战技上挑后的短窗口内再次点按战技（织锦）或普攻/超时（裁锦）',
        'effect': '织锦：切换至下一名角色，并施加 8 秒「当意即妙」，场上角色普攻/重击/下落命中时触发「袖」协同攻击'
                  '（相当于上挑攻击 100% 的战技伤害，每 2 秒至多 1 次，至多 2 次）；裁锦：千织获得 5 秒不可覆盖的岩元素附魔',
        'implementation': 'gi_simulator.skills.chiori.mechanics:after_hit',
    },
    {
        'id': 'character:chiori.a4',
        'name': A4_NAME,
        'phase': 'on_party_damage / battle_adapter',
        'condition': '解锁突破四且队伍附近角色创造岩元素创造物（或一命队伍有其他岩角色时施放战技）',
        'effect': '千织获得 20% 岩元素伤害加成，持续 20 秒',
        'implementation': 'gi_simulator.skills.chiori.mechanics:apply_a4_buff',
    },
    {
        'id': 'character:chiori.burst',
        'name': BURST_NAME,
        'phase': 'build_effects / before_hit',
        'condition': '施放元素爆发',
        'effect': '基于攻击力与防御力造成岩元素范围伤害（按第 91 帧锁定面板）',
        'implementation': 'gi_simulator.skills.chiori.mechanics:build_effects',
    },
    {
        'id': 'character:chiori.c1',
        'name': C1_NAME,
        'phase': 'skill / battle_adapter',
        'condition': '解锁一命',
        'effect': '「袖」攻击范围提升 50%；若队伍中存在千织以外的岩元素角色，突进结束时直接额外唤出一名「袖」并触发「锦上添花」',
        'implementation': 'gi_simulator.skills.chiori.mechanics:has_other_geo_member',
    },
    {
        'id': 'character:chiori.c2',
        'name': C2_NAME,
        'phase': 'burst / battle_adapter',
        'condition': '解锁二命并施放元素爆发',
        'effect': '施放爆发后 10 秒内每 3 秒唤出一名「绢」，造成相当于「袖」170% 的岩元素战技伤害后退场',
        'implementation': 'gi_simulator.skills.chiori.battle:battle_adapter',
    },
    {
        'id': 'character:chiori.c4',
        'name': C4_NAME,
        'phase': 'after_hit / battle_adapter',
        'condition': '解锁四命并在触发「量体裁衣」后续效果后的 8 秒内，场上角色普攻/重击/下落命中（每 15 秒至多触发一次）',
        'effect': '每 1 秒至多唤出 1 名「绢」（至多 3 名），造成相当于「袖」170% 的岩元素战技伤害',
        'implementation': 'gi_simulator.skills.chiori.mechanics:after_hit',
    },
    {
        'id': 'character:chiori.c6',
        'name': C6_NAME,
        'phase': 'a1 / before_hit',
        'condition': '解锁六命',
        'effect': '触发「量体裁衣」后续效果后战技冷却减少 12 秒；此外千织自身普攻伤害提升，提升值相当于自身防御力的 235%',
        'implementation': 'gi_simulator.skills.chiori.mechanics:before_hit',
    },
)
