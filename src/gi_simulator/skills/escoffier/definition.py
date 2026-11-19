"""角色身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ESCOFFIER

CHARACTER_ID = ESCOFFIER.character_id

DEFINITION = CharacterDefinition.for_character(ESCOFFIER, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'skill_initial': DamageComponent('combat2', 'param1', 'ice', 'attack', 'skill'),
    'skill_tick': DamageComponent('combat2', 'param2', 'ice', 'attack', 'skill'),
    # 流涌之刃视为元素战技伤害。
    'arkhe': DamageComponent('combat2', 'param4', 'ice', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'ice', 'attack', 'burst'),
    'c6_followup': DamageComponent(
        None,
        None,
        'ice',
        damage_type='skill',
        fixed_multiplier=500,
        name='特级冻霜芭菲'  # 与 PARFAIT_NAME 一致
    ),
}, extra_parameters={
    'burst_heal_percent': ('combat3', 'param2'),
    'burst_heal_flat': ('combat3', 'param3'),
})

talent_level = DEFINITION.talent_level

# 日志、治疗与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '低温烹饪'  # combat2
BURST_NAME = '花刀技法'  # combat3
RECOVERY_NAME = '美食胜过良药'  # passive1
INSPIRATION_NAME = '灵感浸入调味'  # passive2
C1_NAME = '味蕾绽放的餐前旋舞'  # c1
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': RECOVERY_NAME, 'passive2': INSPIRATION_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME}
# 描述中的效果名称，日志与 Buff 使用；校验它们仍出现在对应描述中。
COLD_STORAGE_NAME = '低温冷藏模式'
RECOVERY_EFFECT_NAME = '康复食疗'
COLD_COOK_NAME = '冷煮'
PARFAIT_NAME = '特级冻霜芭菲'
TERMS = {COLD_STORAGE_NAME: ('talents', 'combat2'), RECOVERY_EFFECT_NAME: ('talents', 'passive1'),
         COLD_COOK_NAME: ('constellations', 'c2'), PARFAIT_NAME: ('constellations', 'c6')}

RECOVERY_PERCENT = 138.24

RECOVERY_DURATION = 9

RECOVERY_INTERVAL = 1

RESISTANCE_SHRED = (5, 10, 15, 55)

SHRED_DURATION = 12

# 命座描述给出的机制数值；业务代码只引用这些名称。
C1_CRIT_DAMAGE = 60
C1_DURATION = 15
C2_STACKS = 5
C2_DURATION = 15
C2_ATTACK_RATIO = 2.4  # 冷煮追加爱可菲攻击力的 240%
C4_RECOVERY_EXTENSION = 6
C4_USES = 7
C4_HEALING_MULTIPLIER = 2  # 治疗量提升 100%
C4_ENERGY = 2
C6_USES = 6
C6_INTERVAL = 0.5
COLD_STORAGE_TICKS = 21  # 按帧战斗：一次低温冷藏模式的冻霜芭菲次数
ARKHE_HITMARK_FRAMES = 83  # 按帧战斗：施放点按战技后流涌之刃出手的帧数

# 业务代码只引用语义名，上游 param 位置集中维护。
PARAMETERS = {
    'cold_storage_duration': ('combat2', 'param3'),
    'arkhe_interval': ('combat2', 'param5'),
}

def parameter(name: str, level: int) -> float:
    combat, upstream_name = PARAMETERS[name]
    return DEFINITION.parameter(combat, upstream_name, level)


# 角色机制目录：条件、效果与对应业务实现。


MECHANISMS = (
    {
        'id': 'character:escoffier.c1_cast',
        'name': '一命水冰协奏',
        'phase': 'prepare_action',
        'condition': '一命、突破四、四人队伍全为水冰，施放战技或爆发',
        'effect': '全队获得十五秒冰元素暴击伤害加成',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:c1_on_cast',
    },
    {
        'id': 'character:escoffier.c2_grant',
        'name': '二命冷煮备餐',
        'phase': 'prepare_action',
        'condition': '二命施放战技',
        'effect': '获得五次十五秒冷煮增伤机会',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:c2_on_skill',
    },
    {
        'id': 'character:escoffier.c2_consume',
        'name': '二命冷煮增伤',
        'phase': 'before_hit',
        'condition': '其他前台角色造成适用的冰元素命中且有剩余次数',
        'effect': '消耗一次，追加爱可菲攻击力百分之二百四十的基础伤害',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:c2_additive_damage',
    },
    {
        'id': 'character:escoffier.c4_grant',
        'name': '四命康复食疗次数',
        'phase': 'prepare_action',
        'condition': '四命且突破一，施放元素爆发',
        'effect': '获得七次康复食疗强化机会',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:c4_on_burst',
    },
    {
        'id': 'character:escoffier.c4_recovery',
        'name': '四命康复食疗强化',
        'phase': 'prepare_action',
        'condition': '康复食疗治疗且有剩余次数，使用已确认触发或期望模式',
        'effect': '治疗翻倍并回能，或按暴击率计算期望值',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:c4_on_recovery',
    },
    {
        'id': 'character:escoffier.c6_grant',
        'name': '六命芭菲备餐',
        'phase': 'prepare_action',
        'condition': '六命施放战技',
        'effect': '刷新六次特级冻霜芭菲机会',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:c6_on_skill',
    },
    {
        'id': 'character:escoffier.c6_followup',
        'name': '六命特级冻霜芭菲',
        'phase': 'prepare_action',
        'condition': '六命有剩余次数且调用方确认追击就绪',
        'effect': '消耗一次芭菲机会',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:c6_on_followup',
    },
    {
        'id': 'character:escoffier.inspiration',
        'name': '灵感浸入调味',
        'phase': 'action',
        'condition': '突破四，战技或爆发适用命中，队伍有水冰角色',
        'effect': '按水冰角色人数施加水冰抗性降低',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:apply_inspiration_shred',
    },
    {
        'id': 'character:escoffier.cold_storage',
        'name': '低温冷藏模式厨艺机关',
        'phase': 'action',
        'condition': '施放元素战技',
        'effect': '安排低温冷藏模式厨艺机关持续冰元素攻击，间隔由调用方推进',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:build_effects',
    },
    {
        'id': 'character:escoffier.arkhe',
        'name': '始基力：荒性流涌之刃',
        'phase': 'action',
        'condition': '点按施放低温烹饪且流涌之刃冷却就绪；显式动作由调用方执行 arkhe，按帧战斗按上游冷却间隔自动触发',
        'effect': '造成荒性冰元素范围伤害，视为元素战技伤害',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:build_effects',
    },
    {
        'id': 'character:escoffier.burst_recovery',
        'name': '花刀技法与康复食疗',
        'phase': 'action',
        'condition': '施放元素爆发',
        'effect': '治疗全队；突破一安排康复食疗前台治疗，四命延长持续时间',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:prepare_burst_recovery',
    },
    {
        'id': 'character:escoffier.recovery_heal',
        'name': '康复食疗持续治疗',
        'phase': 'action',
        'condition': '突破一且调用方执行康复食疗治疗周期',
        'effect': '按爱可菲攻击力治疗当前前台角色',
        'implementation': 'gi_simulator.skills.escoffier.mechanics:build_effects',
    },
    {
        'id': 'character:escoffier.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.escoffier.definition:talent_level',
    },
)
