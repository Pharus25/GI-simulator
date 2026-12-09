"""米提亚：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import MITYA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = MITYA.character_id
ENERGY_MAX = 60

# 直接星超导伤害（递变聚爆星超导伤害、稳态炉心消耗递变信标伤害、稳态炉心引爆伤害、四命星超导）
# 在 mechanics 中标记 reaction_damage=Reaction.STELLAR_CONDUCT，damage_type 为 None。
# 探索天赋「能源活性催化」（稳态炉心快速清理岩块、创造臻冰造物·简易暖源无需消耗克什尼克能量）只服务探索，不实现。
DEFINITION = CharacterDefinition.for_character(MITYA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'electro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'electro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'electro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'electro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'electro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'electro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'electro', 'attack', 'plunge'),
    'implosion': DamageComponent('combat1', 'param9', 'electro', 'attack', 'charged'),
    'implosion_conduct': DamageComponent('combat1', 'param10', 'electro', 'elemental_mastery', None),
    'skill_tap': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
    'core_steady': DamageComponent('combat2', 'param3', 'electro', 'attack', 'skill'),
    'core_consume': DamageComponent('combat2', 'param4', 'electro', 'elemental_mastery', None),
    'core_detonate': DamageComponent('combat2', 'param5', 'electro', 'elemental_mastery', None),
    'burst': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'c4_conduct': DamageComponent(
        None, None, 'electro', 'elemental_mastery', None,
        fixed_multiplier=300, name='衰变相生的同位素·星超导',
    ),
}, talent_upgrades={'combat2': 3, 'combat1': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param5'),
    'core_duration': ('combat2', 'param6'),
    'skill_cooldown': ('combat2', 'param7'),
    'burst_em_ratio': ('combat3', 'param2'),
    'burst_beacons': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '律定·变量侦测'
BURST_NAME = '解析·递变之理'
A1_NAME = '基准承压测验'
A4_NAME = '超限易爆试剂'
STELLAR_PASSIVE_NAME = '星耀祝礼·极密协议'
TALENT_NAMES = {
    'combat1': '链式反应',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
    'passive3': STELLAR_PASSIVE_NAME,
}

C1_NAME = '缺位寻踪的观察者'
C2_NAME = '惰性之外的沉寂物'
C4_NAME = '衰变相生的同位素'
C6_NAME = '元素阶跃的理之门'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}

BEACON_NAME = '递变信标'
CORE_NAME = '侦测炉心'
IMPLOSION_NAME = '递变聚爆'
TERMS = {
    BEACON_NAME: ('talents', 'combat3'),
    CORE_NAME: ('talents', 'combat2'),
    IMPLOSION_NAME: ('talents', 'combat1'),
    '极星辉域': ('talents', 'passive3'),
}

# 上游描述与游戏内术语说明（递变信标词条：初始上限 4 枚、基础持续 6 秒）中的数值（百分点、点数、枚数或秒）；validation.py 核对描述。
BEACON_MAX = 4
C1_BEACON_MAX = 5
BEACON_DURATION = 6
A4_BEACON_DURATION = 10
CORE_DURATION = 25
RECAST_WINDOW = 6
RECAST_INTERVAL = 1.5
STELLAR_BEACON_WINDOW = 3
A1_OVERLOAD_BEACON_WINDOW = 6
STELLAR_BEACON_INTERVAL = 1.5
STELLAR_BASE_PER_EM = 0.028
STELLAR_BASE_MAX = 14
A1_STEADY_EM_PER_BEACON = 30
A4_CRIT_RATE = 5
A4_CRIT_MAX_STACKS = 4
A4_CRIT_DURATION = 15
C1_CRIT_DAMAGE = 40
C1_ENERGY_RESTORE = 10
C1_ENERGY_ICD = 8
C2_SHRED = 20
C2_STEADY_EM = 123
C2_OVERLOAD_EM = 234
C4_CONSUMED_THRESHOLD = 5
C6_STEADY_MULTIPLIER = 1.15
C6_OVERLOAD_REFUND_PROB = 0.34
C6_ELEVATION = 20

# 按帧战斗时序常量：gcsim 未实现米提亚；普攻借用桑多涅（三段法器），重击/战技/爆发借用纳西妲（provisional=true）；
# 稳态炉心间隔、递变聚爆多段间隔、产球冷却、四命延迟未查到，使用默认值。
CORE_FIRST_TICK_FRAMES = 60  # 未查到，使用默认值
CORE_INTERVAL_FRAMES = 120  # 未查到，使用默认值
IMPLOSION_FIRST_CONDUCT_DELAY = 18  # 未查到，使用默认值
IMPLOSION_CONDUCT_INTERVAL = 18  # 未查到，使用默认值
PARTICLE_COUNT = 5
PARTICLE_GATE_FRAMES = 1080  # 18 秒，与战技冷却一致，保证 e 与 E 共用产球 CD
C4_DELAY_FRAMES = 5  # 未查到，使用默认值
STELLAR_BEACON_INTERVAL_FRAMES = 90  # 1.5 秒

MECHANISMS = (
    {'id': 'character:mitya.stellar_enable', 'name': STELLAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '米提亚在队伍中', 'effect': '队伍的超导反应转为星超导；触发后在 3 秒内（突破一过载炉心时 6 秒内）每 1.5 秒创造 1 枚递变信标并变换极星辉域，刷新持续时间',
     'implementation': 'gi_simulator.skills.mitya.mechanics:reaction_capabilities'},
    {'id': 'character:mitya.stellar_base', 'name': '星超导基础伤害提升', 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成星超导伤害（含直接星超导）',
     'effect': '基于米提亚元素精通，每点提升 0.028% 基础伤害，至多 14%',
     'implementation': 'gi_simulator.skills.mitya.mechanics:prepare_reaction_damage'},
    {'id': 'character:mitya.core', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
     'condition': '点按创造稳态炉心，长按创造过载炉心；施放后 6 秒内再点按可切换状态（1.5 秒一次）',
     'effect': '稳态炉心周期造成雷伤并在信标溢出或炉心结束时消耗信标造成直接星超导伤害；过载炉心允许不耗体力的递变聚爆',
     'implementation': 'gi_simulator.skills.mitya.mechanics:build_effects'},
    {'id': 'character:mitya.implosion', 'name': IMPLOSION_NAME, 'phase': 'action',
     'condition': '存在过载炉心且至少拥有 1 枚递变信标时施放重击',
     'effect': '不消耗体力，造成雷元素范围伤害并持续消耗递变信标，每枚造成一次直接星超导伤害',
     'implementation': 'gi_simulator.skills.mitya.mechanics:build_effects'},
    {'id': 'character:mitya.burst', 'name': BURST_NAME, 'phase': 'action / before_hit',
     'condition': '施放元素爆发',
     'effect': '造成攻击力与元素精通混合倍率雷伤，并创造 3 枚递变信标',
     'implementation': 'gi_simulator.skills.mitya.mechanics:build_effects'},
    {'id': 'character:mitya.a1', 'name': A1_NAME, 'phase': 'buffs / on_event',
     'condition': '突破一，存在侦测炉心',
     'effect': '稳态时每枚信标使全队元素精通 +30；过载时星超导后改为 6 秒内每 1.5 秒获得 1 枚信标',
     'implementation': 'gi_simulator.skills.mitya.mechanics:collect_buffs'},
    {'id': 'character:mitya.a4', 'name': A4_NAME, 'phase': 'action / buffs',
     'condition': '突破二，创造递变信标',
     'effect': '递变信标持续时间提升至 10 秒；创造后 15 秒内米提亚暴击率 +5%，至多 4 层',
     'implementation': 'gi_simulator.skills.mitya.mechanics:grant_beacons'},
    {'id': 'character:mitya.c1', 'name': C1_NAME, 'phase': 'action / buffs',
     'condition': '一命',
     'effect': '信标上限提升至 5 枚；施放战技额外创造 1 枚；炉心期间场上角色暴伤 +40%；创造信标回 10 能量（8 秒一次）',
     'implementation': 'gi_simulator.skills.mitya.mechanics:grant_beacons'},
    {'id': 'character:mitya.c2', 'name': C2_NAME, 'phase': 'buffs',
     'condition': '二命，侦测炉心存在期间',
     'effect': '极星辉域内敌人冰雷抗性 -20%；稳态全队精通 +123；过载场上角色精通 +234',
     'implementation': 'gi_simulator.skills.mitya.mechanics:collect_buffs'},
    {'id': 'character:mitya.c4', 'name': C4_NAME, 'phase': 'action / on_event',
     'condition': '四命，场上存在侦测炉心且累计消耗 5 枚递变信标',
     'effect': '炉心造成米提亚元素精通 300% 的直接星超导伤害',
     'implementation': 'gi_simulator.skills.mitya.mechanics:consume_beacons'},
    {'id': 'character:mitya.c6', 'name': C6_NAME, 'phase': 'before_hit / action / prepare_reaction_damage',
     'condition': '六命',
     'effect': '稳态炉心造成原本 115% 伤害；过载消耗信标时 34% 概率新建 1 枚；全队星超导伤害擢升 20%',
     'implementation': 'gi_simulator.skills.mitya.mechanics:prepare_reaction_damage'},
    {'id': 'character:mitya.expire', 'name': '米提亚状态到期', 'phase': 'expiry',
     'condition': '信标、炉心、切换窗口、切换冷却、突破二暴击率或一命回能冷却结束',
     'effect': '清除或重置对应状态，稳态炉心结束时引爆剩余信标',
     'implementation': 'gi_simulator.skills.mitya.mechanics:expire_mitya'},
    {'id': 'character:mitya.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成',
     'effect': '战技在 3 命提升三级；普攻在 5 命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.mitya.definition:talent_level'},
)
