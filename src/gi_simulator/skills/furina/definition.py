"""角色身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import FURINA

CHARACTER_ID = FURINA.character_id

# 日志、治疗与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '孤心沙龙'  # combat2
BURST_NAME = '万众狂欢'  # combat3
OVERFLOW_HEAL_NAME = '停不了的圆舞'  # passive1
SALON_PASSIVE_NAME = '无人听的自白'  # passive2
SINGER_NAME = '众水的歌者'
SALON_MEMBER_NAME = '沙龙成员'
FANFARE_STATE_NAME = '普世欢腾'
FANFARE_NAME = '气氛值'
C6_STATE_NAME = '万众瞩目'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': OVERFLOW_HEAL_NAME, 'passive2': SALON_PASSIVE_NAME}
TERMS = {SINGER_NAME: ('talents', 'combat2'), SALON_MEMBER_NAME: ('talents', 'combat2'),
         FANFARE_STATE_NAME: ('talents', 'combat3'), FANFARE_NAME: ('talents', 'combat3'),
         C6_STATE_NAME: ('constellations', 'c6')}

PASSIVE_HEAL_PERCENT = 2

# 上游描述给出的机制数值；业务代码只引用这些名称。
SALON_HEALTH_THRESHOLD = 0.5  # 沙龙成员：生命值高于一半的角色计数并扣血
SALON_BONUS_PER_MEMBER = 0.1  # 每名满足条件的角色使沙龙攻击提升 10%
SALON_HP_BONUS_PER_1000 = 0.7  # 无人听的自白：每 1000 生命上限的沙龙增伤（百分点）
SALON_HP_BONUS_CAP = 28
SINGER_INTERVAL_REDUCTION_PER_1000 = 0.004
SINGER_INTERVAL_REDUCTION_CAP = 0.16
PASSIVE_HEAL_DURATION = 4
PASSIVE_HEAL_INTERVAL = 2
C1_INITIAL_FANFARE = 150
C1_FANFARE_CAP_BONUS = 100
C2_FANFARE_GAIN = 3.5  # 气氛值获取提升 250%
C2_HP_PER_OVERFLOW = 0.35
C2_OVERFLOW_CAP = 400  # 生命上限至多提升 140%
C4_ENERGY = 4
C4_INTERVAL = 5
C6_CHARGES = 6
C6_DURATION = 10
C6_HP_DAMAGE = 0.18
C6_PNEUMA_HP_DAMAGE = 0.25
C6_PNEUMA_HP_COST = 0.01
C6_HEAL_DURATION = 2.9
C6_HEAL_INTERVAL = 1
C6_TRIGGER_INTERVAL = 0.1

# 按帧战斗使用的时间参数（帧，60 FPS）。
PARTICLE_GATE_FRAMES = 150  # 沙龙成员命中每 2.5 秒产生 1 个水元素微粒
PARTICLE_COUNT = 1
ARKHE_DELAY_FRAMES = 30  # 普攻命中到降下灵息之刺/流涌之刃的延迟
CHARGED_AFTER_NORMAL_FRAMES = 11  # 普攻后接重击缩短的帧数

C6_HEAL_PERCENT = 4

DEFINITION = CharacterDefinition.for_character(FURINA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'arkhe': DamageComponent('combat1', 'param10', 'hydro', 'attack', 'normal'),
    'skill_initial': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'skill'),
    'usher': DamageComponent('combat2', 'param3', 'hydro', 'hp', 'skill'),
    'chevalmarin': DamageComponent('combat2', 'param4', 'hydro', 'hp', 'skill'),
    'crabaletta': DamageComponent('combat2', 'param5', 'hydro', 'hp', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
}, talent_upgrades={'combat2': 5, 'combat3': 3}, extra_parameters={
    'singer_heal_percent': ('combat2', 'param9'),
    'singer_heal_flat': ('combat2', 'param10'),
})

talent_level = DEFINITION.talent_level

# 业务代码只引用语义名，上游 param 位置集中维护。
PARAMETERS = {
    'arkhe_interval': ('combat1', 'param11'),
    'salon_duration': ('combat2', 'param2'),
    'usher_hp_cost': ('combat2', 'param6'),
    'chevalmarin_hp_cost': ('combat2', 'param7'),
    'crabaletta_hp_cost': ('combat2', 'param8'),
    'burst_duration': ('combat3', 'param2'),
    'fanfare_cap': ('combat3', 'param4'),
    'fanfare_damage_per_point': ('combat3', 'param5'),
    'fanfare_healing_per_point': ('combat3', 'param6')
}

def parameter(name: str, level: int) -> float:
    combat, upstream_name = PARAMETERS[name]
    return DEFINITION.parameter(combat, upstream_name, level)

# 角色机制目录：条件、效果与对应业务实现。


MECHANISMS = (
    {
        'id': 'character:furina.salon_damage',
        'name': '沙龙成员增伤',
        'phase': 'before_hit',
        'condition': '沙龙成员攻击，按生命值高于一半的队友人数与突破四判定',
        'effect': '提升沙龙成员天赋倍率并添加生命值增伤',
        'implementation': 'gi_simulator.skills.furina.mechanics:apply_salon_damage_bonus',
    },
    {
        'id': 'character:furina.cast_hp',
        'name': '出手时的生命值上限',
        'phase': 'before_hit',
        'condition': '按帧战斗中沙龙成员攻击、荒性泡沫与万众狂欢的伤害命中',
        'effect': '基础伤害按出手（沙龙成员发动攻击、施放战技或爆发）时的生命值上限计算，其余加成在命中时读取',
        'implementation': 'gi_simulator.skills.furina.mechanics:apply_cast_hp',
    },
    {
        'id': 'character:furina.c6_infusion',
        'name': '万众瞩目附魔',
        'phase': 'before_hit',
        'condition': '六命剩余次数内，普通、重击或下落攻击；始基力攻击只获得十八%生命值加伤，不获得芒性额外加伤',
        'effect': '水附魔并增加生命值倍率基础伤害',
        'implementation': 'gi_simulator.skills.furina.mechanics:apply_c6_infusion',
    },
    {
        'id': 'character:furina.fanfare_gain',
        'name': '气氛值获取',
        'phase': 'on_health_events',
        'condition': '爆发生效期间发生生命值变化',
        'effect': '获取气氛值，二命提高获取量并累积溢出生命加成',
        'implementation': 'gi_simulator.skills.furina.mechanics:grant_fanfare',
    },
    {
        'id': 'character:furina.c4_energy',
        'name': '四命回能',
        'phase': 'after_hit',
        'condition': '四命沙龙攻击或歌者治疗，已确认五秒间隔且能量未满',
        'effect': '恢复至多四点元素能量',
        'implementation': 'gi_simulator.skills.furina.mechanics:restore_c4_energy',
    },
    {
        'id': 'character:furina.c6_consume',
        'name': '万众瞩目命中',
        'phase': 'after_hit',
        'condition': '六命有剩余次数且适用攻击命中并通过间隔确认',
        'effect': '消耗次数，荒性延长治疗窗口，芒性执行扣血',
        'implementation': 'gi_simulator.skills.furina.mechanics:c6_after_hit',
    },
    {
        'id': 'character:furina.fanfare',
        # gcsim 在伤害时结算（攻击修正），锁面板不冻结。
        'snapshot': 'live',
        'name': '普世欢腾增益',
        'phase': 'buffs',
        'condition': '元素爆发生效期间',
        'effect': '气氛值分别提供伤害与受治疗加成',
        'implementation': 'gi_simulator.skills.furina.buffs:fanfare_bonus',
    },
    {
        'id': 'character:furina.c2_overflow',
        'name': '二命溢出生命加成',
        'phase': 'buffs',
        'condition': '二命气氛值超过上限且本次读取芙宁娜属性',
        'effect': '按溢出点数提供生命上限百分比加成',
        'implementation': 'gi_simulator.skills.furina.buffs:overflow_hp_bonus',
    },
    {
        'id': 'character:furina.a4_salon',
        'name': '无人听的自白',
        'phase': 'buffs',
        'condition': '突破四沙龙成员攻击',
        'effect': '根据施放者生命上限提供战技伤害加成',
        'implementation': 'gi_simulator.skills.furina.buffs:salon_hp_bonus',
    },
    {
        'id': 'character:furina.salon_summon',
        'name': '孤心沙龙召唤',
        'phase': 'action',
        'condition': '施放孤心沙龙',
        'effect': '按当前芒荒始基力建立沙龙攻击或歌者治疗周期',
        'implementation': 'gi_simulator.skills.furina.mechanics:summon_salon',
    },
    {
        'id': 'character:furina.singer_interval',
        'name': '无人听的自白治疗间隔',
        'phase': 'action',
        'condition': '突破四且芒性施放战技',
        'effect': '按生命上限缩短歌者治疗间隔',
        'implementation': 'gi_simulator.skills.furina.mechanics:summon_salon',
    },
    {
        'id': 'character:furina.c6_window',
        'name': '万众瞩目次数',
        'phase': 'action',
        'condition': '六命施放战技',
        'effect': '刷新六次强化攻击与十秒窗口',
        'implementation': 'gi_simulator.skills.furina.mechanics:c6_on_skill',
    },
    {
        'id': 'character:furina.fanfare_window',
        'name': '普世欢腾开启与一命',
        'phase': 'prepare_action',
        'condition': '施放元素爆发（按帧战斗在第 95 帧，早于初始伤害，gcsim 实测）',
        'effect': '刷新爆发窗口与等级，清空溢出；一命初始一百五十气氛值并提高上限',
        'implementation': 'gi_simulator.skills.furina.mechanics:start_fanfare_window',
    },
    {
        'id': 'character:furina.arkhe_alignment',
        'name': '始基力切换',
        'phase': 'after_action',
        'condition': '重击动作完成',
        'effect': '切换芒性与荒性',
        'implementation': 'gi_simulator.skills.furina.mechanics:toggle_arkhe_alignment',
    },
    {
        'id': 'character:furina.overflow_healing',
        'name': '停不了的圆舞',
        'phase': 'on_health_events',
        'condition': '突破一，其他角色为前台治疗且存在溢出',
        'effect': '开启四秒全队持续治疗，每两秒按目标生命上限治疗',
        'implementation': 'gi_simulator.skills.furina.mechanics:start_overflow_healing',
    },
    {
        'id': 'character:furina.salon_health',
        'name': '沙龙与万众瞩目生命消耗',
        'phase': 'after_hit',
        'condition': '沙龙成员攻击命中',
        'effect': '消耗半血以上队友的生命上限百分比，随后统一结算生命变化',
        'implementation': 'gi_simulator.skills.furina.mechanics:salon_health_cost',
    },
    {
        'id': 'character:furina.window_expire',
        'name': '芙宁娜效果到期',
        'phase': 'expiry',
        'condition': '调用方确认对应效果持续时间结束',
        'effect': '清除指定窗口与其相关状态',
        'implementation': 'gi_simulator.skills.furina.mechanics:expire_furina',
    },
    {
        'id': 'character:furina.c6_health',
        'name': '万众瞩目扣血与治疗',
        'phase': 'after_hit',
        'condition': '万众瞩目适用命中已经消耗一次次数',
        'effect': '芒性消耗全队当前生命的百分之一；荒性安排持续全队治疗',
        'implementation': 'gi_simulator.skills.furina.mechanics:c6_health_effects',
    },
    {
        'id': 'character:furina.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.furina.definition:talent_level',
    },
)
