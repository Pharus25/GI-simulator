"""角色身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import SKIRK

CHARACTER_ID = SKIRK.character_id

# 上游描述给出的机制数值；业务代码只引用这些名称。
SKILL_SUBTLETY = 45  # 战技获得的蛇之狡谋
SUBTLETY_CAP = 100  # 与 combat2 param14 一致，validation 核对
RUIN_MIN_SUBTLETY = 50
RUIN_EXTRA_CAP = 12  # 灭至多计入的额外蛇之狡谋
RIFT_SUBTLETY = 8  # 每汲取一枚虚境裂隙获得的蛇之狡谋
RIFT_LIMIT = 3
RIFT_INTERVAL = 2.5  # 虚境裂隙生成间隔（秒）
WITHER_CHARGES = 10
WITHER_INTERVAL = 0.1
CROSSING_DURATION = 20
CROSSING_NORMAL_MULTIPLIERS = (1, 1.1, 1.2, 1.7)  # 按死河渡断层数：七相一闪普攻
CROSSING_BURST_MULTIPLIERS = (1, 1.05, 1.15, 1.6)  # 按死河渡断层数：灭
C2_SKILL_SUBTLETY = 10
C2_RUIN_EXTRA_CAP = 10
C2_ATTACK_PERCENT = 70
C2_DURATION = 12.5
C4_ATTACK_PERCENT = (0, 10, 20, 40)  # 按死河渡断层数
C6_STACK_LIMIT = 3
C6_DURATION = 15
C6_DAMAGE_REDUCTION = 80

# 按帧战斗使用的时间参数（帧，60 FPS）。
FLASH_DRAIN_PER_TICK = 1.4  # 七相一闪期间每 12 帧消耗的蛇之狡谋
FLASH_DRAIN_TICK_FRAMES = 12
RIFT_ABSORB_DRAIN_PAUSE_FRAMES = 18  # 每汲取一枚裂隙暂停消耗的帧数
RIFT_LIFETIME_FRAMES = 1054
C6_TRIGGER_GATE_FRAMES = 14
PARTICLE_GATE_FRAMES = 900  # 丝柯克任意冰元素伤害命中产球，15 秒一次
PARTICLE_COUNT = 4
FLASH_DURATION_FRAMES = 754  # 七相一闪模式持续帧数；上游 param13 为 12.5 秒
FLASH_DURATION_SECONDS = 12.5  # validation 核对 param13 未变化
N1_WINDUP_FRAMES = 2  # 普攻或爆发后接第一段普攻省去的前摇
# 未查到 C1/C6 追击的出手延迟，使用默认值。
C1_BLADE_DELAY_FRAMES = 3
C6_BURST_DELAY_FRAMES = 12
C6_HIT_SPACING_FRAMES = 3

# 日志、Buff 与追击使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '极恶技·闪'  # combat2
RUIN_NAME = '极恶技·灭'  # combat3：消耗蛇之狡谋的元素爆发（burst_ruin）
EXTINCTION_NAME = '极恶技·尽'  # 七相一闪模式下替换的特殊元素爆发（burst_extinction）
RIFT_PASSIVE_NAME = '理外之理'  # passive1
CROSSING_PASSIVE_NAME = '万流归寂'  # passive2
TEAM_PASSIVE_NAME = '诸武相授'  # passive3
C1_NAME = '湮远'
C2_NAME = '坠渊'
C4_NAME = '流断'
C6_NAME = '至源'
FLASH_STANCE_NAME = '七相一闪'
SUBTLETY_NAME = '蛇之狡谋'
VOID_RIFT_NAME = '虚境裂隙'
WITHER_NAME = '凋尽'
DEATH_CROSSING_NAME = '死河渡断'
C6_STACK_NAME = '极恶技·斩'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': RUIN_NAME, 'passive1': RIFT_PASSIVE_NAME,
                'passive2': CROSSING_PASSIVE_NAME, 'passive3': TEAM_PASSIVE_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TERMS = {
    EXTINCTION_NAME: ('talents', 'combat3'), FLASH_STANCE_NAME: ('talents', 'combat2'),
    SUBTLETY_NAME: ('talents', 'combat2'), VOID_RIFT_NAME: ('talents', 'passive1'),
    WITHER_NAME: ('talents', 'combat3'), DEATH_CROSSING_NAME: ('talents', 'passive2'),
    C6_STACK_NAME: ('constellations', 'c6'),
}

DEFINITION = CharacterDefinition.for_character(SKIRK, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack_hit': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'flash_normal_attack_1': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_2': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_3_hit_1': DamageComponent('combat2', 'param3', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_3_hit_2': DamageComponent('combat2', 'param4', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_4_hit_1': DamageComponent('combat2', 'param5', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_4_hit_2': DamageComponent('combat2', 'param6', 'cryo', 'attack', 'normal'),
    'flash_normal_attack_5': DamageComponent('combat2', 'param7', 'cryo', 'attack', 'normal'),
    'flash_charged_attack_hit': DamageComponent('combat2', 'param8', 'cryo', 'attack', 'charged'),
    'flash_plunge_collision': DamageComponent('combat2', 'param10', 'cryo', 'attack', 'plunge'),
    'flash_low_plunge': DamageComponent('combat2', 'param11', 'cryo', 'attack', 'plunge'),
    'flash_high_plunge': DamageComponent('combat2', 'param12', 'cryo', 'attack', 'plunge'),
    'burst_slash': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'burst_final': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
    'c1_blade': DamageComponent(
        None,
        None,
        'cryo',
        damage_type='charged',
        fixed_multiplier=500,
        name=C1_NAME + '·晶刃'
    ),
    'c6_normal': DamageComponent(
        None,
        None,
        'cryo',
        damage_type='normal',
        fixed_multiplier=180,
        name=C6_STACK_NAME + '·普攻'
    ),
    'c6_burst': DamageComponent(
        None,
        None,
        'cryo',
        damage_type='burst',
        fixed_multiplier=750,
        name=C6_STACK_NAME + '·爆发'
    ),
    'c6_counter': DamageComponent(
        None,
        None,
        'cryo',
        damage_type='charged',
        fixed_multiplier=180,
        name=C6_STACK_NAME + '·反击'
    ),
}, talent_upgrades={'combat2': 5, 'combat3': 3}, extra_parameters={
    f'burst_param{i}': ('combat3', f'param{i}') for i in range(3, 8)
})

talent_level = DEFINITION.talent_level

# 业务代码只引用语义名，上游 param 位置集中维护。
PARAMETERS = {
    'flash_duration': ('combat2', 'param13'),
    'subtlety_cap': ('combat2', 'param14'),
    'skill_cooldown': ('combat2', 'param15'),
    'ruin_resource_multiplier': ('combat3', 'param3'),
    'wither_zero_rifts': ('combat3', 'param4'),
    'wither_one_rift': ('combat3', 'param5'),
    'wither_two_rifts': ('combat3', 'param6'),
    'wither_three_rifts': ('combat3', 'param7')
}

def parameter(name: str, level: int) -> float:
    combat, upstream_name = PARAMETERS[name]
    return DEFINITION.parameter(combat, upstream_name, level)


# 角色机制目录：条件、效果与对应业务实现。


MECHANISMS = (
    {
        'id': 'character:skirk.death_crossing',
        'name': '死河渡断',
        'phase': 'before_hit',
        'condition': '突破四，水冰队友命中记录生效且攻击属于指定普攻或爆发',
        'effect': '按来源人数提升攻击天赋倍率',
        'implementation': 'gi_simulator.skills.skirk.mechanics:apply_death_crossing_bonus',
    },
    {
        'id': 'character:skirk.wither_consume',
        'name': '凋尽强化普攻',
        'phase': 'before_hit',
        'condition': '七相一闪普通攻击，有凋尽次数并通过零点一秒间隔确认',
        'effect': '消耗凋尽次数并按吸收裂隙数增伤',
        'implementation': 'gi_simulator.skills.skirk.mechanics:consume_wither_charge',
    },
    {
        'id': 'character:skirk.rift_create',
        'name': '虚境裂隙生成',
        'phase': 'action',
        'condition': '突破一，冻结、超导/星超导或含冰扩散/星扩散/结晶通知；战斗模式有150帧门控',
        'effect': '生成一个虚境裂隙，上限三个',
        'implementation': 'gi_simulator.skills.skirk.mechanics:create_rift',
    },
    {
        'id': 'character:skirk.rift_absorb',
        'name': '虚境裂隙吸收',
        'phase': 'action',
        'condition': '突破一且存在可吸收裂隙',
        'effect': '吸收全部裂隙，每个恢复八点蛇之狡谋',
        'implementation': 'gi_simulator.skills.skirk.mechanics:absorb',
    },
    {
        'id': 'character:skirk.c1_blades',
        'name': '一命晶刃',
        'phase': 'action',
        'condition': '一命且吸收虚境裂隙',
        'effect': '按吸收数生成晶刃追击',
        'implementation': 'gi_simulator.skills.skirk.mechanics:c1_on_absorb',
    },
    {
        'id': 'character:skirk.c2_extinction',
        'name': '二命尽的强化',
        'phase': 'action',
        'condition': '二命施放极恶技·尽',
        'effect': '刷新十二点五秒攻击力加成窗口',
        'implementation': 'gi_simulator.skills.skirk.mechanics:c2_on_extinction',
    },
    {
        'id': 'character:skirk.c6_grant',
        'name': '六命极恶技层数',
        'phase': 'action',
        'condition': '六命吸收裂隙',
        'effect': '获得极恶技·斩层数，上限三层',
        'implementation': 'gi_simulator.skills.skirk.mechanics:c6_on_absorb',
    },
    {
        'id': 'character:skirk.c6_normal',
        'name': '六命普攻追击',
        'phase': 'after_hit',
        'condition': '指定七相一闪普攻命中，有层数并确认触发间隔',
        'effect': '消耗一层并生成三段追击',
        'implementation': 'gi_simulator.skills.skirk.mechanics:c6_after_normal_hit',
    },
    {
        'id': 'character:skirk.c6_burst',
        'name': '六命爆发追击',
        'phase': 'action',
        'condition': '六命施放灭，有极恶技·斩层数',
        'effect': '消耗全部层数并按层数生成追击',
        'implementation': 'gi_simulator.skills.skirk.mechanics:c6_on_burst',
    },
    {
        'id': 'character:skirk.c6_counter',
        'name': '六命受击反击',
        'phase': 'action',
        'condition': '六命有层数且收到正伤害',
        'effect': '消耗一层，本次受伤降至两成并生成三段反击',
        'implementation': 'gi_simulator.skills.skirk.mechanics:c6_on_incoming_hit',
    },
    {
        'id': 'character:skirk.c2_attack',
        'name': '尽的攻击力加成',
        'phase': 'buffs',
        'condition': '二命强化窗口生效或追击使用有效快照',
        'effect': '攻击力提高百分之七十',
        'implementation': 'gi_simulator.skills.skirk.buffs:extinction_attack_bonus',
    },
    {
        'id': 'character:skirk.c4_attack',
        'name': '四命死河渡断攻击加成',
        'phase': 'buffs',
        'condition': '突破四，四命且有死河渡断来源',
        'effect': '按来源人数提供攻击力百分比加成',
        'implementation': 'gi_simulator.skills.skirk.buffs:crossing_attack_bonus',
    },
    {
        'id': 'character:skirk.wither',
        'name': '凋尽伤害加成',
        'phase': 'buffs',
        'condition': '凋尽普通攻击已确认消耗次数',
        'effect': '按吸收裂隙数提供普通攻击伤害加成',
        'implementation': 'gi_simulator.skills.skirk.buffs:wither_normal_bonus',
    },
    {
        'id': 'character:skirk.stance_enter',
        'name': '七相一闪与蛇之狡谋',
        'phase': 'action',
        'condition': '正常姿态施放点按或长按战技',
        'effect': '获得四十五点资源，二命额外十点，进入对应姿态',
        'implementation': 'gi_simulator.skills.skirk.mechanics:enter_seven_phase_stance',
    },
    {
        'id': 'character:skirk.wither_window',
        'name': '极恶技·尽与凋尽',
        'phase': 'action',
        'condition': '七相一闪姿态有蛇之狡谋，施放尽',
        'effect': '吸收裂隙并开启十次凋尽强化普攻',
        'implementation': 'gi_simulator.skills.skirk.mechanics:activate_wither_window',
    },
    {
        'id': 'character:skirk.ruin_resource',
        'name': '极恶技·灭资源强化',
        'phase': 'action',
        'condition': '非七相一闪姿态且蛇之狡谋不少于五十',
        'effect': '消耗资源，超出五十的部分提高爆发伤害，二命提高上限',
        'implementation': 'gi_simulator.skills.skirk.mechanics:release_havoc_ruin',
    },
    {
        'id': 'character:skirk.crossing_source',
        'name': '死河渡断来源刷新',
        'phase': 'after_hit',
        'condition': '突破四，其他水冰队友造成对应元素命中',
        'effect': '记录不同角色来源并刷新二十秒持续时间',
        'implementation': 'gi_simulator.skills.skirk.mechanics:resolve_hit_triggers',
    },
    {
        'id': 'character:skirk.team_talent',
        'name': '诸武相授',
        'phase': 'skill_level_bonuses',
        'condition': '全队均为水冰角色且包括至少一位水与一位冰角色',
        'effect': '全队元素战技等级提高一级',
        'implementation': 'gi_simulator.skills.skirk.mechanics:skill_level_bonuses',
    },
    {
        'id': 'character:skirk.stance_exit',
        'name': '七相一闪结束',
        'phase': 'action',
        'condition': '调用方显式结束当前姿态',
        'effect': '恢复正常姿态，清除七相一闪对应资源和强化',
        'implementation': 'gi_simulator.skills.skirk.mechanics:build_effects',
    },
    {
        'id': 'character:skirk.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在5命提升三级；爆发在3命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.skirk.definition:talent_level',
    },
)


def action_combat(key):
    if key.startswith('flash_') or key in ('skill', 'skill_hold'):
        return 'combat2'
    if key.startswith('burst'):
        return 'combat3'
    return 'combat1'
