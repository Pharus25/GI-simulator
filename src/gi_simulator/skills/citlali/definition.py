"""茜特菈莉：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import CITLALI

CHARACTER_ID = CITLALI.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(CITLALI, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'cryo', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'cryo', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'cryo', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'cryo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'cryo', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'cryo', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'cryo', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill', nightsoul=True),
    'frostfall': DamageComponent('combat2', 'param5', 'cryo', 'attack', 'skill', nightsoul=True),
    'ice_storm': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst', nightsoul=True),
    'burst_skull': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst', nightsoul=True),
    # 四命宿灵之髑·黑星：元素精通的 1800%，不视为元素爆发伤害。
    'c4_skull': DamageComponent(None, None, 'cryo', 'elemental_mastery', None,
                                fixed_multiplier=1800, name='宿灵之髑·黑星', nightsoul=True),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'shield_em_ratio': ('combat2', 'param2'),
    'shield_flat': ('combat2', 'param3'),
    'itzpapa_duration': ('combat2', 'param4'),
    'skill_nightsoul': ('combat2', 'param6'),
    'opal_drain_per_second': ('combat2', 'param7'),
    'skill_cooldown': ('combat2', 'param8'),
    'nightsoul_max': ('combat2', 'param9'),
    'ice_storm_nightsoul': ('combat3', 'param3'),
    'skull_nightsoul': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '霜昼黑星'
BURST_NAME = '诸曜饬令'
A1_NAME = '五重天的寒雨'
A4_NAME = '白燧蝶的星衣'
C1_NAME = '四百星的芒刃'
C2_NAME = '吞心者的巡行'
C4_NAME = '拒亡者的灵髑'
C6_NAME = '原动天的密契'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
ITZPAPA_NAME = '伊兹帕帕'
OPAL_FIRE_NAME = '白燧'
SHIELD_NAME = '白曜护盾'
BLADE_NAME = '星刃'
C6_STACK_NAME = '秘律之数'
C4_SKULL_NAME = '宿灵之髑·黑星'
TERMS = {ITZPAPA_NAME: ('talents', 'combat2'), OPAL_FIRE_NAME: ('talents', 'combat2'),
         SHIELD_NAME: ('talents', 'combat2'), BLADE_NAME: ('constellations', 'c1'),
         C6_STACK_NAME: ('constellations', 'c6'), C4_SKULL_NAME: ('constellations', 'c4')}

# 天赋与命座描述中的数值（百分点、点数或秒）；业务代码只引用这些名称。
OPAL_FIRE_THRESHOLD = 50
A1_RESISTANCE_SHRED = 20
A1_DURATION = 12
A1_NIGHTSOUL = 16
REACTION_GATE = 8  # 突破一回复夜魂值、一命追加星刃、四命黑星各自每 8 秒至多一次
A4_FROSTFALL_EM_RATIO = .9
A4_ICE_STORM_EM_RATIO = 12
A4_NIGHTSOUL = 4
C1_BLADES = 10
C1_REACTION_BLADES = 3
C1_BLADE_EM_RATIO = 2
C2_SELF_EM = 125
C2_OTHER_EM = 250
C2_EXTRA_SHRED = 20
C4_NIGHTSOUL = 16
C4_ENERGY = 8
C6_MAX_STACKS = 40
C6_PYRO_HYDRO_PER_STACK = 1.5
C6_SELF_DAMAGE_PER_STACK = 2.5
A1_REACTIONS = ('freeze', 'melt')
BLADE_DAMAGE_TYPES = ('normal', 'charged', 'plunge', 'skill', 'burst')

# 按帧战斗（gcsim）：白燧每 6 帧消耗 0.8 点夜魂值；霜陨风暴每 59 帧一次；
# 四命黑星召唤后 57 帧爆炸；宿灵之髑在冰风暴命中后 87～117 帧（均匀随机）爆炸。
OPAL_DRAIN_INTERVAL_FRAMES = 6
FROSTFALL_INTERVAL_FRAMES = 59
C4_SKULL_DELAY_FRAMES = 57
SHIELD_FRAME = 37  # gcsim：战技开始后第 37 帧展开白曜护盾（黑曜星魔第 20 帧命中，伊兹帕帕第 18 帧召唤）
BURST_SKULL_DELAY_FRAMES = (87, 117)


MECHANISMS = (
    {
        'id': 'character:citlali.itzpapa',
        'name': '伊兹帕帕与夜魂加持',
        'phase': 'action',
        'condition': '施放元素战技',
        'effect': '获得二十四点夜魂值并进入二十秒夜魂加持；展开按元素精通计算的白曜护盾并发出护盾事件',
        'implementation': 'gi_simulator.skills.citlali.mechanics:summon_itzpapa',
    },
    {
        'id': 'character:citlali.opal_fire',
        'name': '白燧状态',
        'phase': 'action / on_event',
        'condition': '夜魂加持期间夜魂值达到五十点（六命始终满足）',
        'effect': '进入白燧，持续消耗夜魂值并卷起霜陨风暴；夜魂值耗尽时结束（六命不结束）',
        'implementation': 'gi_simulator.skills.citlali.mechanics:update_opal_fire',
    },
    {
        'id': 'character:citlali.nightsoul_drain',
        'name': '白燧夜魂值消耗',
        'phase': 'battle',
        'condition': '白燧状态期间，调用方推进时间或按帧战斗每六帧',
        'effect': '每秒消耗八点夜魂值；六命时消耗的点数转为秘律之数',
        'implementation': 'gi_simulator.skills.citlali.mechanics:drain_points',
    },
    {
        'id': 'character:citlali.frostfall',
        'name': '霜陨风暴',
        'phase': 'action',
        'condition': '白燧状态，调用方执行或按帧战斗每五十九帧',
        'effect': '按施放战技时的等级造成冰元素战技伤害',
        'implementation': 'gi_simulator.skills.citlali.mechanics:build_effects',
    },
    {
        'id': 'character:citlali.burst_nightsoul',
        'name': '诸曜饬令夜魂值',
        'phase': 'after_hit',
        'condition': '冰风暴或宿灵之髑命中',
        'effect': '冰风暴恢复二十四点、每个宿灵之髑恢复三点夜魂值；冰风暴命中后安排宿灵之髑',
        'implementation': 'gi_simulator.skills.citlali.mechanics:after_own_hit',
    },
    {
        'id': 'character:citlali.blessing_expire',
        'name': '伊兹帕帕退场',
        'phase': 'expiry',
        'condition': '夜魂加持持续时间结束',
        'effect': '结束夜魂加持与白燧，移除星刃与秘律之数',
        'implementation': 'gi_simulator.skills.citlali.mechanics:expire_citlali',
    },
    {
        'id': 'character:citlali.shield_expire',
        'name': '白曜护盾到期',
        'phase': 'expiry',
        'condition': '护盾持续时间结束',
        'effect': '护盾失效；不模拟护盾吸收与破盾',
        'implementation': 'gi_simulator.skills.citlali.mechanics:expire_citlali',
    },
    {
        'id': 'character:citlali.a1_shred',
        'name': '五重天的寒雨',
        'phase': 'on_event',
        'condition': '突破一，伊兹帕帕存在期间队伍触发冻结或融化',
        'effect': '敌人火与水抗性降低百分之二十，持续十二秒；二命再降低百分之二十',
        'implementation': 'gi_simulator.skills.citlali.mechanics:on_reaction',
    },
    {
        'id': 'character:citlali.a1_nightsoul',
        'name': '五重天的寒雨·夜魂值',
        'phase': 'on_event',
        'condition': '同上，且八秒内未通过此方式恢复',
        'effect': '恢复十六点夜魂值',
        'implementation': 'gi_simulator.skills.citlali.mechanics:on_reaction',
    },
    {
        'id': 'character:citlali.a4_damage',
        'name': '白燧蝶的星衣·增伤',
        'phase': 'before_hit',
        'condition': '突破四，霜陨风暴或冰风暴命中',
        'effect': '分别追加元素精通百分之九十与百分之一千二百的基础伤害',
        'implementation': 'gi_simulator.skills.citlali.mechanics:apply_a4',
    },
    {
        'id': 'character:citlali.a4_nightsoul',
        'name': '白燧蝶的星衣·夜魂值',
        'phase': 'on_event',
        'condition': '突破四，队伍触发夜魂迸发事件',
        'effect': '恢复四点夜魂值',
        'implementation': 'gi_simulator.skills.citlali.mechanics:on_nightsoul_burst',
    },
    {
        'id': 'character:citlali.c1_blades',
        'name': '星刃',
        'phase': 'action / on_event',
        'condition': '一命施放战技获得十层；夜魂加持期间队伍冻结或融化时追加三层（每八秒一次）',
        'effect': '星刃层数刷新或增加，伊兹帕帕退场时移除',
        'implementation': 'gi_simulator.skills.citlali.mechanics:on_reaction',
    },
    {
        'id': 'character:citlali.c1_consume',
        'name': '星刃增伤',
        'phase': 'before_hit',
        'condition': '其他当前场上角色的普攻、重击、下落、战技或爆发造成伤害，且有星刃',
        'effect': '消耗一层，追加茜特菈莉元素精通百分之二百的基础伤害',
        'implementation': 'gi_simulator.skills.citlali.mechanics:apply_blade',
    },
    {
        'id': 'character:citlali.c2_mastery',
        'name': '吞心者的巡行',
        'phase': 'buffs',
        'condition': '二命；其他角色需为当前场上角色且处于护盾或伊兹帕帕跟随下',
        'effect': '茜特菈莉元素精通提高一百二十五点，其他角色提高二百五十点',
        'implementation': 'gi_simulator.skills.citlali.mechanics:collect_buffs',
    },
    {
        'id': 'character:citlali.c4_skull',
        'name': '宿灵之髑·黑星',
        'phase': 'after_hit',
        'condition': '四命，霜陨风暴命中且八秒内未召唤',
        'effect': '恢复十六点夜魂值与八点元素能量，稍后造成元素精通百分之一千八百的冰元素伤害',
        'implementation': 'gi_simulator.skills.citlali.mechanics:after_own_hit',
    },
    {
        'id': 'character:citlali.c6_stacks',
        'name': '秘律之数',
        'phase': 'action / buffs',
        'condition': '六命施放战技消耗全部夜魂值，白燧期间持续消耗',
        'effect': '每点使全队火水伤害加成提高百分之一点五，茜特菈莉伤害提高百分之二点五，至多四十点',
        'implementation': 'gi_simulator.skills.citlali.mechanics:collect_buffs',
    },
    {
        'id': 'character:citlali.nightsoul_status',
        'name': '夜魂加持状态',
        'phase': 'statuses',
        'condition': '伊兹帕帕存在',
        'effect': '茜特菈莉触发的反应事件标记为夜魂加持状态下触发',
        'implementation': 'gi_simulator.skills.citlali.mechanics:statuses',
    },
    {
        'id': 'character:citlali.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.citlali.definition:talent_level',
    },
)
