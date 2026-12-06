"""杜林：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import DURIN
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = DURIN.character_id

SKILL_WINDOW_DURATION = 6.0
FORM_DURATION = 30.0
SKILL_ENERGY_ICD = 6.0
SKILL_PARTICLE_COUNT = 4
SKILL_PARTICLE_ICD_FRAMES = 18  # 0.3s，同 gcsim particleICDKey

# gcsim burstDuration = 20.5 * 60（自首段命中帧 97 起算），确保末跳 DoT（第 1273 / 1280+travel 帧）仍受状态加成
BURST_DURATION = 20.5
BURST_WHITE_TICKS = 20
BURST_BLACK_TICKS = 16
DEFAULT_BURST_TRAVEL = 9  # gcsim burst.go 默认 travel=9 帧
BURST_PARAMS = frozenset(('travel',))

A1_SHRED_BASE = 20.0
A1_SHRED_DURATION = 6.0
A1_REACT_BASE = 40.0
A1_HEXEREI_MULT = 1.75

A4_MAX_STACKS = 10
A4_ATK_STEP = 100.0
A4_BONUS_PER_STEP = 0.03
A4_MAX_BONUS = 0.75

C1_MAX_STACKS = 20
C1_DURATION = 20.0
C1_WHITE_RATIO = 0.60
C1_WHITE_CONSUME = 1
C1_BLACK_RATIO = 1.50
C1_BLACK_CONSUME = 2

C2_DURATION = 20.0
C2_BUFF_DURATION = 6.0
C2_DMG_BONUS = 50.0

C4_BURST_DMG_BONUS = 40.0
C4_NO_CONSUME_CHANCE = 0.30

C6_DEF_IGNORE = 30.0
C6_WHITE_DEF_SHRED = 30.0
C6_WHITE_SHRED_DURATION = 6.0
C6_BLACK_DEF_IGNORE = 40.0

DEFINITION = CharacterDefinition.for_character(
    DURIN,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        # 下坠期间伤害（low/high_plunge[collision=1]）：gcsim 没有碰撞帧，按惯例取低空下落命中前 6 帧（timings.json 第 35 帧）。
        'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'skill_white': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
        'skill_black_1': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill'),
        'skill_black_2': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill'),
        'skill_black_3': DamageComponent('combat2', 'param4', 'pyro', 'attack', 'skill'),
        'burst_white_1': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
        'burst_white_2': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
        'burst_white_3': DamageComponent('combat3', 'param3', 'pyro', 'attack', 'burst'),
        'burst_black_1': DamageComponent('combat3', 'param4', 'pyro', 'attack', 'burst'),
        'burst_black_2': DamageComponent('combat3', 'param5', 'pyro', 'attack', 'burst'),
        'burst_black_3': DamageComponent('combat3', 'param6', 'pyro', 'attack', 'burst'),
        'burst_white_dot': DamageComponent('combat3', 'param7', 'pyro', 'attack', 'burst'),
        'burst_black_dot': DamageComponent('combat3', 'param8', 'pyro', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'skill_energy': ('combat2', 'param5'),
        'skill_cooldown': ('combat2', 'param6'),
        'burst_white_duration': ('combat3', 'param9'),
        'burst_black_duration': ('combat3', 'param10'),
        'burst_cooldown': ('combat3', 'param11'),
    },
)

TALENT_NAMES = {
    'combat1': '芒焰之翼斩',
    'combat2': '二元式·聚分熔炼',
    'combat3': '白化法·如光流变',
    'passive1': '光灵遵神数显现',
    'passive2': '混沌如黑夜构成',
}
CONSTELLATION_NAMES = {
    'c1': '红土之逆',
    'c2': '无底之想',
    'c3': '焰镜之显',
    'c4': '流溢之原',
    'c5': '苦火之裂',
    'c6': '双重诞生',
}
TERMS = {
    '白化之是': ('talents', 'combat2'),
    '黑度之否': ('talents', 'combat2'),
    '白焰之龙': ('talents', 'combat3'),
    '黑蚀之龙': ('talents', 'combat3'),
    '黑度法·如星阴燃': ('talents', 'combat3'),
    '肇象': ('talents', 'passive2'),
    '轮变启迪': ('constellations', 'c1'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

MECHANISMS = (
    {
        'id': 'character:durin.skill_window',
        'name': '精质转变',
        'phase': 'build_effects',
        'condition': '施放元素战技且未处于精质转变窗口',
        'effect': '开启 6 秒精质转变窗口，期间再次施放战技触发白化之是，普攻触发黑度之否',
        'implementation': 'gi_simulator.skills.durin.mechanics:build_effects',
    },
    {
        'id': 'character:durin.skill_recast',
        'name': '转变·白化之是 / 黑度之否',
        'phase': 'build_effects',
        'condition': '精质转变窗口内施放战技或普攻',
        'effect': '切换至白化之是或黑度之否状态（30 秒），每 6 秒至多恢复一次元素能量',
        'implementation': 'gi_simulator.skills.durin.mechanics:build_effects',
    },
    {
        'id': 'character:durin.burst',
        'name': '白化法·如光流变 / 黑度法·如星阴燃',
        'phase': 'build_effects',
        'condition': '施放元素爆发',
        'effect': '依据当前形态造成三段初始火伤并召唤白焰之龙（20 跳）或黑蚀之龙（16 跳）周期攻击',
        'implementation': 'gi_simulator.skills.durin.mechanics:build_effects',
    },
    {
        'id': 'character:durin.a1_white',
        'name': '光灵遵神数显现·白焰减抗',
        'phase': 'on_event',
        'condition': '突破一、白焰之龙期间触发燃烧/超载/火扩散/火结晶，或对燃烧敌人造成火/草伤害',
        'effect': '降低敌人火元素及对应反应元素抗性 20%（魔导·秘仪下 35%），持续 6 秒',
        'implementation': 'gi_simulator.skills.durin.mechanics:handle_reaction_event',
    },
    {
        'id': 'character:durin.a1_black',
        'name': '光灵遵神数显现·黑蚀反应增伤',
        'phase': 'collect_buffs',
        'condition': '突破一、黑蚀之龙期间',
        'effect': '杜林触发蒸发与融化伤害提升 40%（魔导·秘仪下 70%）',
        'implementation': 'gi_simulator.skills.durin.mechanics:collect_buffs',
    },
    {
        'id': 'character:durin.a4',
        'name': '混沌如黑夜构成',
        'phase': 'before_hit',
        'condition': '突破四、白焰之龙或黑蚀之龙间歇攻击命中时消耗 1 层肇象（初始 10 层）',
        'effect': '每 100 攻击力使本次原本伤害提升 3%，至多 75%',
        'implementation': 'gi_simulator.skills.durin.mechanics:apply_a4_bonus',
    },
    {
        'id': 'character:durin.c1_white',
        'name': '红土之逆·白化',
        'phase': 'before_hit',
        'condition': '一命、白焰之龙期间其他场上角色普攻/重击/下落/战技/爆发命中',
        'effect': '消耗 1 层轮变启迪（每人 20 层），附加杜林攻击力 60% 的基础伤害',
        'implementation': 'gi_simulator.skills.durin.mechanics:apply_c1_bonus',
    },
    {
        'id': 'character:durin.c1_black',
        'name': '红土之逆·黑度',
        'phase': 'before_hit',
        'condition': '一命、黑蚀之龙期间杜林元素爆发命中',
        'effect': '消耗 2 层轮变启迪（20 层），附加杜林攻击力 150% 的基础伤害',
        'implementation': 'gi_simulator.skills.durin.mechanics:apply_c1_bonus',
    },
    {
        'id': 'character:durin.c2',
        'name': '无底之想',
        'phase': 'on_event',
        'condition': '二命、施放爆发后 20 秒内触发火相关反应或对燃烧敌人造成火/草伤害',
        'effect': '全队火元素与对应反应元素伤害提升 50%，持续 6 秒',
        'implementation': 'gi_simulator.skills.durin.mechanics:handle_reaction_event',
    },
    {
        'id': 'character:durin.c4',
        'name': '流溢之原',
        'phase': 'collect_buffs',
        'condition': '四命',
        'effect': '杜林元素爆发伤害提升 40%；消耗轮变启迪时有 30% 几率不消耗层数',
        'implementation': 'gi_simulator.skills.durin.mechanics:collect_buffs',
    },
    {
        'id': 'character:durin.c6',
        'name': '双重诞生',
        'phase': 'collect_buffs',
        'condition': '六命',
        'effect': '爆发伤害无视 30% 防御；白化命中降防 30%（6 秒）；黑度额外无视 40% 防御',
        'implementation': 'gi_simulator.skills.durin.mechanics:collect_buffs',
    },
)
