"""申鹤：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import SHENHE

CHARACTER_ID = SHENHE.character_id
CONSTELLATION_RECORD_ID = 6301
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(SHENHE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill_press': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'burst_tick': DamageComponent('combat3', 'param3', 'cryo', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'quill_attack_ratio': ('combat2', 'param3'),
    'quill_press_duration': ('combat2', 'param4'),
    'quill_hold_duration': ('combat2', 'param5'),
    'quill_press_stacks': ('combat2', 'param6'),
    'quill_hold_stacks': ('combat2', 'param7'),
    'skill_press_cooldown': ('combat2', 'param8'),
    'skill_hold_cooldown': ('combat2', 'param9'),
    'burst_resistance_shred': ('combat3', 'param2'),
    'burst_duration': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '仰灵威召将役咒'  # combat2
BURST_NAME = '神女遣灵真诀'  # combat3
A1_NAME = '大洞弥罗尊法'  # passive1
A4_NAME = '缚灵通真法印'  # passive2
C1_NAME = '心斋'
C2_NAME = '定蒙'
C4_NAME = '洞观'
C6_NAME = '忘玄'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
QUILL_NAME = '冰翎'
MANTRA_NAME = '霜霄诀'
SPIRIT_NAME = '箓灵'
TERMS = {QUILL_NAME: ('talents', 'combat2'), MANTRA_NAME: ('constellations', 'c4'),
         SPIRIT_NAME: ('talents', 'combat3')}

# 冰翎生效的伤害类型；六命时其中普攻与重击不再消耗次数。
QUILL_DAMAGE_TYPES = ('normal', 'charged', 'plunge', 'skill', 'burst')
C6_FREE_DAMAGE_TYPES = ('normal', 'charged')

# 天赋与命座描述中的数值（百分点或秒）；业务代码只引用这些名称。
A1_CRYO_BONUS = 15
A4_DAMAGE_BONUS = 15
A4_PRESS_DURATION = 10
A4_HOLD_DURATION = 15
A4_PRESS_TYPES = ('skill', 'burst')
A4_HOLD_TYPES = ('normal', 'charged', 'plunge')
C1_SKILL_CHARGES = 2
C2_DURATION_EXTENSION = 6
C2_CRYO_CRIT_DAMAGE = 15
C4_BONUS_PER_STACK = 5
C4_MAX_STACKS = 50
C4_DURATION = 60
# 按帧战斗：领域每次持续伤害的数量。gcsim 从爆发第 47 帧起安排 6 组、每组 2 次（二命再加 3 组），
# 首跳在施放后 47 + 82 = 129 帧，第 12 跳在 748 帧；本项目用首跳 129 帧、均匀间隔 619 / 11 帧
# （battle_timings.json 的 periods['shenhe.burst_field']）近似，首末跳与 gcsim 对齐。
BURST_TICKS = 12
C2_EXTRA_TICKS = 6


def burst_duration(level: int, cons: int) -> float:
    return DEFINITION.named_parameter('burst_duration', level) + (C2_DURATION_EXTENSION if cons >= 2 else 0)


MECHANISMS = (
    {
        'id': 'character:shenhe.quill_grant',
        'name': '冰翎施加',
        'phase': 'action',
        'condition': '施放点按或长按元素战技',
        'effect': '全队各自获得冰翎：点按五次十秒、长按七次十五秒，记录本次战技等级',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:grant_quill',
    },
    {
        'id': 'character:shenhe.quill_consume',
        'name': '冰翎增伤',
        'phase': 'before_hit',
        'condition': '持有冰翎次数的角色以普攻、重击、下落、战技或爆发造成冰元素伤害命中',
        'effect': '追加申鹤当前攻击力乘以冰翎倍率的基础伤害，并消耗该角色一次（六命普攻与重击不消耗）',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:apply_quill',
    },
    {
        'id': 'character:shenhe.quill_expire',
        'name': '冰翎到期',
        'phase': 'expiry',
        'condition': '调用方确认冰翎持续时间结束',
        'effect': '清除所有角色剩余的冰翎次数',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:expire_shenhe',
    },
    {
        'id': 'character:shenhe.a4_press',
        # gcsim 在伤害时结算（攻击修正），锁面板不冻结。
        'snapshot': 'live',
        'name': '缚灵通真法印·点按',
        'phase': 'action',
        'condition': '突破四，点按施放元素战技',
        'effect': '全队元素战技与元素爆发伤害提高百分之十五，持续十秒',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:grant_a4',
    },
    {
        'id': 'character:shenhe.a4_hold',
        # gcsim 在伤害时结算（攻击修正），锁面板不冻结。
        'snapshot': 'live',
        'name': '缚灵通真法印·长按',
        'phase': 'action',
        'condition': '突破四，长按施放元素战技',
        'effect': '全队普攻、重击与下落攻击伤害提高百分之十五，持续十五秒',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:grant_a4',
    },
    {
        'id': 'character:shenhe.burst_field',
        'name': '箓灵领域',
        'phase': 'action',
        'condition': '施放元素爆发',
        'effect': '领域持续期间降低敌人冰与物理抗性，并安排持续冰元素伤害（锁定施放时的面板；领域增益、突破四增伤与减抗实时读取）；二命延长六秒',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:open_burst_field',
    },
    {
        'id': 'character:shenhe.a1_field',
        'name': '大洞弥罗尊法',
        'phase': 'buffs',
        'condition': '突破一，箓灵领域存在，且角色为当前场上角色',
        'effect': '冰元素伤害加成提高百分之十五',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:collect_buffs',
    },
    {
        'id': 'character:shenhe.c2_field',
        'name': '定蒙',
        'phase': 'buffs',
        'condition': '二命，箓灵领域存在，且角色为当前场上角色',
        'effect': '冰元素伤害的暴击伤害提高百分之十五',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:collect_buffs',
    },
    {
        'id': 'character:shenhe.field_expire',
        'name': '箓灵领域到期',
        'phase': 'expiry',
        'condition': '调用方确认领域持续时间结束',
        'effect': '结束突破一与二命的场上角色增益',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:expire_shenhe',
    },
    {
        'id': 'character:shenhe.c1_charges',
        'name': '心斋',
        'phase': 'battle',
        'condition': '一命，按帧战斗中施放元素战技',
        'effect': '元素战技拥有两次可使用次数，冷却依次恢复',
        'implementation': 'gi_simulator.skills.shenhe.battle:charges',
    },
    {
        'id': 'character:shenhe.c4_stack',
        'name': '霜霄诀叠层',
        'phase': 'before_hit',
        'condition': '四命，冰翎触发增伤（在该次伤害结算之后计入）',
        'effect': '申鹤获得一层霜霄诀，至多五十层，持续六十秒并在获得时刷新',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:apply_quill',
    },
    {
        'id': 'character:shenhe.c4_consume',
        'name': '霜霄诀释放',
        'phase': 'action / before_hit',
        'condition': '四命施放元素战技且有霜霄诀层数',
        'effect': '清除所有层数，本次战技伤害每层提高百分之五',
        'implementation': 'gi_simulator.skills.shenhe.mechanics:consume_mantra',
    },
    {
        'id': 'character:shenhe.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.shenhe.definition:talent_level',
    },
)
