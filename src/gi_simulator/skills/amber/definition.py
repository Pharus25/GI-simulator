"""安柏：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import AMBER
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = AMBER.character_id
ENERGY_MAX = 40

TALENT_NAMES = {
    'combat1': '神射手',
    'combat2': '爆弹玩偶',
    'combat3': '箭雨',
    'passive1': '百发百中！',
    'passive2': '压制射击',
}
CONSTELLATION_NAMES = {
    'c1': '一箭双丘丘！',
    'c2': '一触即发',
    'c3': '烧起来啦！',
    'c4': '才不是普通的布偶',
    'c5': '是兔兔伯爵！',
    'c6': '疾如野火',
}
TERMS = {
    '兔兔伯爵': ('talents', 'combat2'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 机制数值常量（本地天赋/命座描述及 gcsim）
A1_BURST_CRIT_RATE = 10.0
A4_ATK_PERCENT = 15.0
A4_DURATION = 10.0

C1_SECOND_ARROW_RATIO = 0.2
C1_DELAY_FRAMES = 9

C2_MANUAL_DMG_BONUS = 200.0
C4_SKILL_CHARGES = 2
C4_SKILL_CD_FRAMES = 720
SKILL_CD_FRAMES = 900

C6_ATK_PERCENT = 15.0
# 本地命座描述为 10 秒（gcsim burst.go 使用 900 帧 / 15 秒）
C6_DURATION = 10.0

# 帧数据、附着与动作参数（gcsim）
DEFAULT_TRAVEL = 10
AIMED_HITMARKS = {0: 15, 1: 86}
AIMED_DURATIONS = {0: 25, 1: 96}

SKILL_START_FRAME = 5
BUNNY_LAND_FRAME = 45
BUNNY_DURATION_FRAMES = 484
BUNNY_PARTICLES = 4

BURST_ARROW_COUNT = 18
AIMED_ICD_GROUP = 'amber.aimed'
BURST_ICD_GROUP = 'amber.burst'
# gcsim ICDGroupAmber: 60 帧（1 秒），每 3 次命中附着 1 次
AMBER_ICD_FRAMES = 60.0
AMBER_ICD_HITS = 3

NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel', 'weakspot', 'bunny'))
SKILL_PARAMS = frozenset(('hold',))

DEFINITION = CharacterDefinition.for_character(
    AMBER,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'aimed_shot': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        'charged_attack': DamageComponent('combat1', 'param7', 'pyro', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'bunny_explode': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill'),
        'burst_arrow': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'bunny_hp_ratio': ('combat2', 'param1'),
        'skill_cooldown': ('combat2', 'param4'),
        'burst_total_ratio': ('combat3', 'param4'),
        'burst_duration': ('combat3', 'param5'),
        'burst_cooldown': ('combat3', 'param2'),
        'burst_energy': ('combat3', 'param3'),
    },
)

MECHANISMS = (
    {
        'id': 'character:amber.aimed_shot',
        'name': '瞄准射击与一命二连射',
        'phase': 'build_effects / battle_adapter',
        'condition': '进行未蓄力或满蓄力瞄准射击（非引爆兔兔伯爵）',
        'effect': '造成物理（hold=0）或 2U 火元素（hold=1）重击伤害；解锁一命时 9 帧后额外发射 1 支造成 20% 原伤害的箭矢',
        'implementation': 'gi_simulator.skills.amber.mechanics:build_effects',
    },
    {
        'id': 'character:amber.bunny',
        'name': '爆弹玩偶（兔兔伯爵）',
        'phase': 'battle_adapter / resolved',
        'condition': '施放元素战技，45 + hold 帧后召唤兔兔伯爵，持续 484 帧或被手动引爆',
        'effect': '结束时在创建帧锁定的面板下引爆，造成 2U 火元素钝击战技伤害，命中敌人产生 4 个火元素微粒',
        'implementation': 'gi_simulator.skills.amber.battle:battle_adapter',
    },
    {
        'id': 'character:amber.c2',
        'name': '一触即发（二命）',
        'phase': 'before_hit / battle_adapter',
        'condition': '解锁二命且使用满蓄力瞄准射击（bunny=1）或蓄力射击触发超载命中兔兔伯爵',
        'effect': '直接引爆兔兔伯爵，使其爆炸伤害提高 200%',
        'implementation': 'gi_simulator.skills.amber.mechanics:before_hit',
    },
    {
        'id': 'character:amber.burst',
        'name': '箭雨',
        'phase': 'build_effects',
        'condition': '施放元素爆发',
        'effect': '按施放时锁定的面板连续降下 18 段 1U 火元素爆发伤害（1 秒 / 3 命中附着冷却）',
        'implementation': 'gi_simulator.skills.amber.mechanics:build_effects',
    },
    {
        'id': 'character:amber.a1',
        'name': '百发百中！（突破一）',
        'phase': 'before_hit',
        'condition': '角色突破等级 ≥ 1 且箭雨命中敌人',
        'effect': '箭雨暴击率提高 10%（范围扩大 30% 在单目标战斗中无额外伤害差异）',
        'implementation': 'gi_simulator.skills.amber.mechanics:before_hit',
    },
    {
        'id': 'character:amber.a4',
        'name': '压制射击（突破四）',
        'phase': 'after_hit',
        'condition': '角色突破等级 ≥ 4 且主瞄准箭矢命中弱点（weakspot=1）',
        'effect': '安柏攻击力提高 15%，持续 10 秒',
        'implementation': 'gi_simulator.skills.amber.mechanics:after_hit',
    },
    {
        'id': 'character:amber.c4',
        'name': '才不是普通的布偶（四命）',
        'phase': 'battle_adapter',
        'condition': '解锁四命',
        'effect': '爆弹玩偶冷却时间减少 20%（15 秒 → 12 秒）并增加 1 次可使用次数',
        'implementation': 'gi_simulator.skills.amber.battle:battle_adapter',
    },
    {
        'id': 'character:amber.c6',
        'name': '疾如野火（六命）',
        'phase': 'build_effects',
        'condition': '解锁六命并施放箭雨',
        'effect': '队伍中所有角色攻击力提高 15%，持续 10 秒（移速提升不模拟）',
        'implementation': 'gi_simulator.skills.amber.mechanics:build_effects',
    },
)
