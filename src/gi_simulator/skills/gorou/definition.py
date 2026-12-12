"""五郎：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import GOROU
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = GOROU.character_id

DEFINITION = CharacterDefinition.for_character(GOROU, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),   # 呲牙裂扇箭 · 一段伤害
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),   # 呲牙裂扇箭 · 二段伤害
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),   # 呲牙裂扇箭 · 三段伤害
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),   # 呲牙裂扇箭 · 四段伤害
    'aimed_shot': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),       # 呲牙裂扇箭 · 瞄准射击
    'charged_attack': DamageComponent('combat1', 'param6', 'geo', 'attack', 'charged'),    # 呲牙裂扇箭 · 满蓄力瞄准射击
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),  # 呲牙裂扇箭 · 下坠期间伤害
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),        # 呲牙裂扇箭 · 低空坠地冲击伤害
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),       # 呲牙裂扇箭 · 高空坠地冲击伤害
    'skill': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill'),               # 犬坂吠吠方圆阵 · 技能伤害
    'burst_initial': DamageComponent('combat3', 'param1', 'geo', 'defense', 'burst'),      # 兽牙逐突形胜战法 · 技能伤害
    'crystal_collapse': DamageComponent('combat3', 'param2', 'geo', 'defense', 'burst'),   # 兽牙逐突形胜战法 · 岩晶崩破伤害
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_def_bonus': ('combat2', 'param2'),
    'skill_geo_bonus': ('combat2', 'param3'),
    'skill_duration': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

TALENT_NAMES = {
    'combat1': '呲牙裂扇箭',
    'combat2': '犬坂吠吠方圆阵',
    'combat3': '兽牙逐突形胜战法',
    'passive1': '不畏风雨',
    'passive2': '报恩之守',
}
CONSTELLATION_NAMES = {
    'c1': '犬奔·疾如风',
    'c2': '犬坐·稳如钟',
    'c3': '犬爪·势如火',
    'c4': '犬舐·温如水',
    'c5': '犬突·动如雷',
    'c6': '犬勇·忠如山',
}
TERMS = {
    '大将旗指物': ('talents', 'combat2'),
    '大将威仪': ('talents', 'combat3'),
    '坚牢': ('talents', 'combat2'),
    '难破': ('talents', 'combat2'),
    '摧碎': ('talents', 'combat2'),
}

DEFAULT_TRAVEL = 10
NORMAL_HITMARKS = (17, 12, 27, 31)
AIMED_HITMARKS = (15, 86)
AIMED_DURATIONS = (23, 94)
NORMAL_PARAMS = frozenset({'travel'})
AIM_PARAMS = frozenset({'hold', 'travel', 'weakspot'})

SKILL_HITMARK = 34
BURST_HITMARK = 31
PARTICLE_COUNT = 2
PARTICLE_GATE_FRAMES = 12

FIELD_FIRST_DELAY = 17
FIELD_INTERVAL = 18
FIELD_LINGER_DURATION = 2.0
COLLAPSE_INTERVAL = 1.5

A1_DURATION = 12.0
A1_DEF_PERCENT = 25.0
A4_SKILL_DEF_RATIO = 1.56
A4_BURST_DEF_RATIO = 0.156

C1_ICD_FRAMES = 600
C1_CD_REDUCTION_FRAMES = 120
C2_ICD_FRAMES = 6
C2_EXTEND_SECONDS = 1.0
C2_MAX_EXTENSIONS = 3
C4_HEAL_DEF_PERCENT = 50.0
C6_DURATION = 12.0
C6_CRIT_DAMAGE = (10.0, 20.0, 40.0)

MECHANISMS = (
    {
        'id': 'character:gorou.banner',
        'name': '大将旗指物 / 大将威仪',
        'phase': 'build_effects / battle tick',
        'condition': '施放犬坂吠吠方圆阵（未处于大将威仪时）或兽牙逐突形胜战法后，按施放时队伍岩元素角色数判定档位',
        'effect': '1/2/3 名及以上岩元素角色分别赋予「坚牢」（固定防御力提升）/「难破」（追加抗打断，不模拟）/「摧碎」（追加岩元素伤害加成），每 0.3 秒对当前场上角色刷新 2 秒',
        'implementation': 'gi_simulator.skills.gorou.mechanics:activate_skill_effects',
    },
    {
        'id': 'character:gorou.burst_collapse',
        'name': '岩晶崩破与晶片吸引',
        'phase': 'battle tick',
        'condition': '大将威仪持续期间每 1.5 秒一次',
        'effect': '造成基于防御力的岩元素范围伤害，并拾取领域内 1 枚可拾取的结晶晶片',
        'implementation': 'gi_simulator.skills.gorou.battle:battle_adapter',
    },
    {
        'id': 'character:gorou.a1',
        'name': TALENT_NAMES['passive1'],
        'phase': 'build_effects / battle sample_cast',
        'condition': '突破一以上，施放兽牙逐突形胜战法后',
        'effect': '全队防御力提升 25%，持续 12 秒',
        'implementation': 'gi_simulator.skills.gorou.mechanics:a1_applied_effects',
    },
    {
        'id': 'character:gorou.a4',
        'name': TALENT_NAMES['passive2'],
        'phase': 'before_hit',
        'condition': '突破四以上，五郎造成战技或爆发伤害时',
        'effect': '犬坂吠吠方圆阵技能伤害提高防御力的 156%；兽牙逐突形胜战法技能伤害与岩晶崩破伤害提高防御力的 15.6%',
        'implementation': 'gi_simulator.skills.gorou.mechanics:before_hit',
    },
    {
        'id': 'character:gorou.c1',
        'name': CONSTELLATION_NAMES['c1'],
        'phase': 'battle observe_hit',
        'condition': '一命以上，大将旗指物或大将威仪期间，除五郎外的当前场上角色造成岩元素伤害（每 10 秒至多一次）',
        'effect': '五郎元素战技冷却时间减少 2 秒',
        'implementation': 'gi_simulator.skills.gorou.battle:battle_adapter',
    },
    {
        'id': 'character:gorou.c2',
        'name': CONSTELLATION_NAMES['c2'],
        'phase': 'battle on_event',
        'condition': '二命以上，大将威仪持续期间，当前场上角色获取结晶晶片或触发月结晶反应（每 0.1 秒至多一次，至多 3 次）',
        'effect': '大将威仪持续时间延长 1 秒',
        'implementation': 'gi_simulator.skills.gorou.battle:battle_adapter',
    },
    {
        'id': 'character:gorou.c4',
        'name': CONSTELLATION_NAMES['c4'],
        'phase': 'battle tick',
        'condition': '四命以上，大将威仪具有「难破」或「摧碎」效果时每 1.5 秒一次',
        'effect': '为当前场上角色恢复相当于五郎施放时防御力 50% 的生命值',
        'implementation': 'gi_simulator.skills.gorou.mechanics:c4_healing_effect',
    },
    {
        'id': 'character:gorou.c6',
        'name': CONSTELLATION_NAMES['c6'],
        'phase': 'build_effects / battle sample_cast',
        'condition': '六命，施放犬坂吠吠方圆阵或兽牙逐突形胜战法后',
        'effect': '依据领域等级（「坚牢」/「难破」/「摧碎」），全队岩元素伤害暴击伤害提高 10% / 20% / 40%，持续 12 秒，不叠加',
        'snapshot': 'live',
        'implementation': 'gi_simulator.skills.gorou.mechanics:c6_applied_effects',
    },
)
