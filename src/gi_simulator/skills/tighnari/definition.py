"""提纳里：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import TIGHNARI
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = TIGHNARI.character_id
ENERGY_MAX = 40

TALENT_NAMES = {
    'combat1': '藏蕴破障',
    'combat2': '识果种雷',
    'combat3': '造生缠藤箭',
    'passive1': '眼识殊明',
    'passive2': '诸叶辨通',
}
CONSTELLATION_NAMES = {
    'c1': '由根须断定肇始',
    'c2': '由茎干剖析来缘',
    'c3': '由枝节知晓造化',
    'c4': '由片叶管窥枯荣',
    'c5': '由繁花明了悟觉',
    'c6': '由硕实品论应果',
}
TERMS = {
    '花筥箭': ('talents', 'combat1'),
    '藏蕴花矢': ('talents', 'combat1'),
    '识种心雷': ('talents', 'combat2'),
    '识蕴领域': ('talents', 'combat2'),
    '通塞识': ('talents', 'combat2'),
    '缠藤箭': ('talents', 'combat3'),
    '次级缠藤箭': ('talents', 'combat3'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']
WREATH_TERM = '花筥箭'
CLUSTERBLOOM_TERM = '藏蕴花矢'
SUFFUSION_TERM = '通塞识'
FIELD_TERM = '识蕴领域'

# 伤害与状态数值常量
CLUSTERBLOOM_COUNT = 4
BURST_SHAFT_COUNT = 6
BURST_SECONDARY_COUNT = 6
SUFFUSION_ARROWS = 3
SUFFUSION_CHARGE_REDUCTION_DESC = 2.4
SKILL_FIELD_DURATION = 8.0
SUFFUSION_DURATION = 12.0
SKILL_COOLDOWN = 12.0
BURST_COOLDOWN = 12.0

A1_MASTERY = 50.0
A1_DURATION = 4.0
A1_DURATION_FRAMES = 240

A4_BONUS_PER_MASTERY = 0.06
A4_BONUS_MAX = 60.0

C1_CRIT_RATE = 15.0

C2_DENDRO_BONUS = 20.0
C2_LINGER_DURATION = 6.0
# gcsim：识蕴领域在 8 秒内每 30 帧检查一次（i = 0, 30, ..., 450），每次续期 6 秒（360 帧），共 810 帧（13.5 秒）。
C2_CHECK_LAST_FRAME = 450
C2_LINGER_FRAMES = 360
C2_TOTAL_FRAMES = C2_CHECK_LAST_FRAME + C2_LINGER_FRAMES
C2_TOTAL_DURATION = C2_TOTAL_FRAMES / 60.0

C4_MASTERY_BASE = 60.0
C4_MASTERY_ENHANCED = 120.0
C4_DURATION = 8.0
C4_REACTIONS = ('burning', 'bloom', 'lunar_bloom', 'quicken', 'spread')

C6_CHARGE_REDUCTION_DESC = 0.9
C6_EXTRA_MULTIPLIER = 150.0

# 帧数据与动作参数（gcsim）
DEFAULT_TRAVEL = 10
DEFAULT_WREATH_TRAVEL = 35
DEFAULT_SKILL_TRAVEL = 5
DEFAULT_BURST_TRAVEL = 0

NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel', 'wreath'))
SKILL_PARAMS = frozenset(('travel',))
BURST_PARAMS = frozenset(('travel',))

AIMED_HITMARKS = {0: 14, 1: 86, 2: 175}
AIMED_DURATIONS = {0: 23, 1: 94, 2: 183}
SUFFUSION_SKIP_FRAMES = 142   # gcsim aimed.go: skip = 142
C6_SKIP_FRAMES = 54           # gcsim aimed.go: 0.9 * 60

SKILL_EFFECT_FRAME = 13
SKILL_RELEASE_FRAME = 15
SKILL_PARTICLE_MIN = 3
SKILL_PARTICLE_MAX = 4
SKILL_PARTICLE_MAX_CHANCE = 0.5
SKILL_PARTICLE_ICD_FRAMES = 18

BURST_RELEASE_FRAME = 77
BURST_HITMARKS = (112, 117, 120, 121, 126, 128)
BURST_SECOND_HITMARKS = (147, 153, 160, 161, 171, 175)

CLUSTERBLOOM_ICD_GROUP = 'tighnari.clusterbloom'
CLUSTERBLOOM_ICD_FRAMES = 150.0
CLUSTERBLOOM_ICD_SEQUENCE = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0)

DEFINITION = CharacterDefinition.for_character(
    TIGHNARI,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_2': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'aimed_shot': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
        'charged_attack_1': DamageComponent('combat1', 'param6', 'dendro', 'attack', 'charged'),
        'wreath_arrow': DamageComponent('combat1', 'param7', 'dendro', 'attack', 'charged'),
        'clusterbloom_arrow': DamageComponent('combat1', 'param8', 'dendro', 'attack', 'charged'),
        'c6_clusterbloom_arrow': DamageComponent(
            None, None, 'dendro', 'attack', 'charged',
            fixed_multiplier=C6_EXTRA_MULTIPLIER, name=f'{C6_NAME}·{CLUSTERBLOOM_TERM}',
        ),
        'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        'skill': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
        'tanglevine_shaft': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst'),
        'secondary_tanglevine_shaft': DamageComponent('combat3', 'param2', 'dendro', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'field_duration': ('combat2', 'param2'),
        'suffusion_duration': ('combat2', 'param3'),
        'skill_cooldown': ('combat2', 'param4'),
        'burst_cooldown': ('combat3', 'param3'),
        'burst_energy': ('combat3', 'param4'),
    },
)
talent_level = DEFINITION.talent_level

MECHANISMS = (
    {
        'id': 'character:tighnari.wreath_arrow',
        'name': f'{WREATH_TERM}与{CLUSTERBLOOM_TERM}',
        'phase': 'action',
        'condition': '二段蓄力重击（charged_attack / hold=2，或处于通塞识状态下瞄准）',
        'effect': '发射 1 枚花筥箭（放箭帧锁面板、独立弱草附着），命中后产生 4 枚藏蕴花矢（命中帧锁面板、4 次 / 2.5 秒弱草附着）',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:build_effects',
    },
    {
        'id': 'character:tighnari.skill',
        'name': SKILL_NAME,
        'phase': 'action',
        'condition': '施放元素战技',
        'effect': '造成草元素范围伤害（命中产 3 或 4 颗草元素微粒，各 50%），并赋予 12 秒通塞识（至多 3 次花筥箭蓄力减少 2.4 秒 / gcsim 142 帧）；嘲讽不模拟',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:build_effects',
    },
    {
        'id': 'character:tighnari.burst',
        'name': BURST_NAME,
        'phase': 'action',
        'condition': '施放元素爆发（消耗 40 点元素能量）',
        'effect': '发射 6 枚缠藤箭（第 77 帧锁面板），命中后各自产生 1 枚次级缠藤箭（对应初段命中帧锁面板）；12 枚箭矢共用标准 3 次 / 2.5 秒弱草附着',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:build_effects',
    },
    {
        'id': 'character:tighnari.a1',
        'name': A1_NAME,
        'phase': 'action / buffs',
        'condition': '突破一，发射花筥箭后（按帧战斗在放箭后 1 帧生效）',
        'effect': '提纳里元素精通提升 50 点，持续 4 秒',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:collect_buffs',
    },
    {
        'id': 'character:tighnari.a4',
        'name': A4_NAME,
        'phase': 'before_hit',
        'condition': '突破四，提纳里的重击与造生缠藤箭造成伤害',
        'effect': '每点实时元素精通使伤害提升 0.06%，至多 60%（命中时按实时精通读取）',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:before_hit',
        'snapshot': 'live',
    },
    {
        'id': 'character:tighnari.c1',
        'name': C1_NAME,
        'phase': 'buffs',
        'condition': '一命，提纳里的重击（瞄准射击、一段蓄力、花筥箭与藏蕴花矢）',
        'effect': '重击暴击率提高 15%',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:collect_buffs',
    },
    {
        'id': 'character:tighnari.c2',
        'name': C2_NAME,
        'phase': 'buffs / battle',
        'condition': '二命，识果种雷产生识蕴领域（单目标默认敌人位于领域内）',
        'effect': '提纳里获得 20% 草元素伤害加成；领域 8 秒每 0.5 秒续期 6 秒，总计 13.5 秒（810 帧）',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:collect_buffs',
    },
    {
        'id': 'character:tighnari.c4',
        'name': C4_NAME,
        'phase': 'action / event',
        'condition': '四命，施放造生缠藤箭；或造生缠藤箭触发燃烧、绽放、月绽放、原激化或蔓激化反应',
        'effect': '施放时全队元素精通提升 60 点，持续 8 秒；触发上述反应时提升至 120 点并刷新持续时间为 8 秒',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:on_event',
    },
    {
        'id': 'character:tighnari.c6',
        'name': C6_NAME,
        'phase': 'action / battle',
        'condition': '六命，发射花筥箭',
        'effect': '花筥箭蓄力时间额外减少 0.9 秒（54 帧，总计最多减至 0 帧），命中后额外产生 1 枚 150% 攻击力倍率且独立弱草附着的藏蕴花矢',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:build_effects',
    },
    {
        'id': 'character:tighnari.expire',
        'name': '状态到期',
        'phase': 'expiry',
        'condition': '通塞识（12 秒或消耗 3 次）、眼识殊明（4 秒）或二命识蕴领域加成到期',
        'effect': '清除对应状态与层数',
        'implementation': 'gi_simulator.skills.tighnari.mechanics:expire_in_place',
    },
    {
        'id': 'character:tighnari.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成',
        'effect': '爆发在 3 命提升三级，战技在 5 命提升三级；总等级封顶 15，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.tighnari.definition:talent_level',
    },
)
