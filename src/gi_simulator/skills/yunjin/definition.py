"""云堇：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import YUNJIN
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = YUNJIN.character_id
CONSTELLATION_RECORD_ID = 6401
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(
    YUNJIN,
    {
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'normal_attack_4_hit_1': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
        'normal_attack_4_hit_2': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
        'normal_attack_5': DamageComponent('combat1', 'param7', 'none', 'attack', 'normal'),
        'charged_attack': DamageComponent('combat1', 'param8', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
        'skill_press': DamageComponent('combat2', 'param3', 'geo', 'defense', 'skill'),
        'skill_charge_1': DamageComponent('combat2', 'param4', 'geo', 'defense', 'skill'),
        'skill_charge_2': DamageComponent('combat2', 'param5', 'geo', 'defense', 'skill'),
        'burst': DamageComponent('combat3', 'param1', 'geo', 'attack', 'burst'),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'shield_hp_ratio': ('combat2', 'param1'),
        'shield_flat': ('combat2', 'param2'),
        'skill_cooldown': ('combat2', 'param6'),
        'burst_def_ratio': ('combat3', 'param2'),
        'burst_duration': ('combat3', 'param3'),
        'burst_cooldown': ('combat3', 'param4'),
        'burst_energy': ('combat3', 'param5'),
        'burst_stacks': ('combat3', 'param6'),
    },
)

talent_level = DEFINITION.talent_level

SKILL_NAME = '旋云开相'
BURST_NAME = '破嶂见旌仪'
A1_NAME = '务守本真'
A4_NAME = '莫从恒蹊'
C1_NAME = '飞身趟马'
C2_NAME = '诸般切末'
C4_NAME = '昇堂吊云'
C6_NAME = '庄谐并举'
FLAG_NAME = '飞云旗阵'

TALENT_NAMES = {
    'combat1': '拂云出手',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
CONSTELLATION_NAMES = {
    'c1': C1_NAME,
    'c2': C2_NAME,
    'c4': C4_NAME,
    'c6': C6_NAME,
}
TERMS = {
    FLAG_NAME: ('talents', 'combat3'),
}

SKILL_PARAMS = frozenset(('hold', 'perfect'))
SKILL_MAX_HOLD = 2
# gcsim skill.go：点按/一段/二段蓄力命中帧与冷却起算帧；护盾在施放第 0 帧生成并持续至对应命中帧。
SKILL_HIT_FRAMES = (13, 50, 93)
SKILL_CD_START_FRAMES = (11, 48, 90)
SKILL_PARTICLE_ICD_FRAMES = 18  # 0.3 秒
SKILL_PARTICLES_BY_HOLD = (2, None, 3)  # 一段蓄力 50% 概率 2 或 3 颗
SKILL_SHIELD_KEY = 'yunjin.skill'

# 突破四：队伍 1/2/3/4 种元素类型时，额外追加云堇防御力的 2.5%/5%/7.5%/11.5%。
A4_ELEMENT_RATIOS = {1: 0.025, 2: 0.05, 3: 0.075, 4: 0.115}

C1_CD_REDUCTION = 0.18
C2_NORMAL_DMG_BONUS = 15.0
C2_DURATION = 12.0
C4_DEF_BONUS = 20.0
C4_DURATION = 12.0
C6_ATTACK_SPEED = 0.12

BURST_FLAG_MAX_STACKS = 30
BURST_FLAG_DURATION = 12.0

MECHANISMS = (
    {
        'id': 'character:yunjin.skill_shield',
        'name': '旋云开相护盾',
        'phase': 'action',
        'condition': '施放旋云开相（点按或蓄力）',
        'effect': '按云堇生命值上限生成岩元素护盾，持续至本次战技命中释放完毕（gcsim 点按亦生成持续至命中帧的护盾）',
        'implementation': 'gi_simulator.skills.yunjin.mechanics:cast_skill',
    },
    {
        'id': 'character:yunjin.a1',
        'name': '务守本真',
        'phase': 'action',
        'condition': '被攻击瞬间施放旋云开相（受击判定不模拟，可通过动作参数 perfect=1 显式触发）',
        'effect': '以点按动作帧施放长按二段蓄力伤害与产球',
        'implementation': 'gi_simulator.skills.yunjin.mechanics:parse_skill_params',
    },
    {
        'id': 'character:yunjin.flag_grant',
        'name': '飞云旗阵施加',
        'phase': 'action',
        'condition': '施放元素爆发破嶂见旌仪（第 35 帧生效）',
        'effect': '为全队各自赋予 30 次飞云旗阵，持续 12 秒，并记录本次爆发等级',
        'implementation': 'gi_simulator.skills.yunjin.mechanics:cast_burst',
    },
    {
        'id': 'character:yunjin.flag_bonus',
        'name': '飞云旗阵增伤',
        'phase': 'before_hit',
        'condition': '持有飞云旗阵次数的角色以普通攻击命中敌人',
        'effect': '按云堇当前防御力乘以飞云旗阵倍率（含突破四加成）追加基础伤害，并消耗该角色 1 次生效次数',
        'implementation': 'gi_simulator.skills.yunjin.mechanics:apply_flag',
    },
    {
        'id': 'character:yunjin.flag_expire',
        'name': '飞云旗阵到期',
        'phase': 'expiry',
        'condition': '飞云旗阵持续时间结束',
        'effect': '清除全队剩余的飞云旗阵次数',
        'implementation': 'gi_simulator.skills.yunjin.mechanics:expire_yunjin',
    },
    {
        'id': 'character:yunjin.a4',
        'name': '莫从恒蹊',
        'phase': 'before_hit',
        'condition': '突破四，队伍中存在 1/2/3/4 种元素类型',
        'effect': '飞云旗阵追加伤害额外提高云堇当前防御力的 2.5%/5%/7.5%/11.5%',
        'implementation': 'gi_simulator.skills.yunjin.mechanics:a4_bonus_ratio',
    },
    {
        'id': 'character:yunjin.c1',
        'name': '飞身趟马',
        'phase': 'battle',
        'condition': '一命，按帧战斗中计算旋云开相冷却',
        'effect': '旋云开相冷却时间减少 18%（540 帧缩短为 443 帧）',
        'implementation': 'gi_simulator.skills.yunjin.battle:party_cooldown_reduction',
    },
    {
        'id': 'character:yunjin.c2',
        'snapshot': 'live',  # gcsim AttackMod 在伤害结算时实时读取
        'name': '诸般切末',
        'phase': 'action',
        'condition': '二命，施放破嶂见旌仪（第 35 帧生效）',
        'effect': '全队普通攻击伤害提高 15%，持续 12 秒（不随飞云旗阵次数耗尽而提前消失）',
        'implementation': 'gi_simulator.skills.yunjin.mechanics:cast_burst',
    },
    {
        'id': 'character:yunjin.c4',
        'name': '昇堂吊云',
        'phase': 'on_event',
        'condition': '四命，云堇触发结晶或月结晶反应',
        'effect': '云堇自身防御力提高 20%，持续 12 秒，重复触发刷新',
        'implementation': 'gi_simulator.skills.yunjin.mechanics:on_event',
    },
    {
        'id': 'character:yunjin.c6',
        'name': '庄谐并举',
        'phase': 'battle',
        'condition': '六命，角色处于飞云旗阵状态且仍有剩余次数',
        'effect': '普通攻击攻击速度提高 12%',
        'implementation': 'gi_simulator.skills.yunjin.battle:party_attack_speed',
    },
    {
        'id': 'character:yunjin.talent_levels',
        'name': '命座天赋加级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到三命或五命',
        'effect': '元素爆发在 3 命提高 3 级，元素战技在 5 命提高 3 级；至多 15 级',
        'implementation': 'gi_simulator.skills.yunjin.definition:talent_level',
    },
)
