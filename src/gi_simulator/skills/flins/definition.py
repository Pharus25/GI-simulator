"""菲林斯：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import FLINS

CHARACTER_ID = FLINS.character_id
ENERGY_MAX = 80

# 幽焰显迹模式的普攻与重击按元素战技等级计算（上游 combat2 param1~6），伤害类型仍为普攻 / 重击。
# 直接月感电伤害（爆发中间段与最终段、雷霆交响、二命）在 mechanics 中标记 reaction_damage，damage_type 为 None。
DEFINITION = CharacterDefinition.for_character(FLINS, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'flame_normal_attack_1': DamageComponent('combat2', 'param1', 'electro', 'attack', 'normal'),
    'flame_normal_attack_2': DamageComponent('combat2', 'param2', 'electro', 'attack', 'normal'),
    'flame_normal_attack_3': DamageComponent('combat2', 'param3', 'electro', 'attack', 'normal'),
    'flame_normal_attack_4': DamageComponent('combat2', 'param4', 'electro', 'attack', 'normal'),
    'flame_normal_attack_5': DamageComponent('combat2', 'param5', 'electro', 'attack', 'normal'),
    'flame_charged_attack': DamageComponent('combat2', 'param6', 'electro', 'attack', 'charged'),
    'spearstorm': DamageComponent('combat2', 'param7', 'electro', 'attack', 'skill'),
    'burst_initial': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'burst_middle': DamageComponent('combat3', 'param2', 'electro', 'attack', None),
    'burst_final': DamageComponent('combat3', 'param3', 'electro', 'attack', None),
    'symphony': DamageComponent('combat3', 'param6', 'electro', 'attack', None),
    'symphony_extra': DamageComponent('combat3', 'param7', 'electro', 'attack', None),
    'c2_strike': DamageComponent(None, None, 'electro', 'attack', None, fixed_multiplier=50, name='渡越魍魉之墙'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'spearstorm_cooldown': ('combat2', 'param8'),
    'flame_duration': ('combat2', 'param9'),
    'skill_cooldown': ('combat2', 'param10'),
    'burst_energy': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'symphony_energy': ('combat3', 'param8'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '古律·孤灯遗秘'
BURST_NAME = '旧仪·夜客致访'
A1_NAME = '寒冬的交响'
A4_NAME = '幽焰的呢喃'
LUNAR_PASSIVE_NAME = '月兆祝赐·旧世潜藏'
TALENT_NAMES = {'combat1': '扈圣魔枪', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': LUNAR_PASSIVE_NAME}
C1_NAME = '拨开雪翳之幕'
C2_NAME = '渡越魍魉之墙'
C4_NAME = '荒山嘶啭之夜'
C6_NAME = '歌与亡者之舞'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
FLAME_NAME = '幽焰显迹'
SPEARSTORM_NAME = '北国枪阵'
SYMPHONY_NAME = '雷霆交响'
TERMS = {FLAME_NAME: ('talents', 'combat2'), SPEARSTORM_NAME: ('talents', 'combat2'),
         SYMPHONY_NAME: ('talents', 'combat3')}

# 天赋与命座描述中的数值（百分点、点数或秒）；validation.py 核对描述。
SYMPHONY_WINDOW = 6
A1_BONUS = 20
A4_RATIO = 8
A4_CAP = 160
C4_A4_RATIO = 10
C4_A4_CAP = 220
C4_ATTACK = 20
LUNAR_BASE_PER_100 = .7
LUNAR_BASE_MAX = 14
C1_SPEARSTORM_COOLDOWN = 4
C1_ENERGY = 8
C1_INTERVAL = 5.5
C2_WINDOW = 6
C2_SHRED = 25
C2_SHRED_DURATION = 7
C6_ELEVATION = 35
C6_PARTY_ELEVATION = 10

# 按帧战斗（gcsim）：施放战技即进入幽焰显迹；北国枪阵第 23 帧命中；爆发第 93 帧初始伤害，
# 之后 17/26（满辉另加 35/44）帧中间段、71 帧最终段；雷霆交响第 44 帧命中，额外伤害第 62 帧。
# 幽焰显迹的普攻命中产球：2 秒内一次，1 个雷元素微粒。二命月感电在普攻命中后 20 帧（gcsim 也标为未确认）。
# 模式在施放时即开始，持续 10 秒 + 19 帧（gcsim）。
FLAME_START_FRAME = 19
PARTICLE_GATE_FRAMES = 120
C2_DELAY_FRAMES = 20

LUNAR_CHARGED = 'lunar_charged'


MECHANISMS = (
    {'id': 'character:flins.lunar_enable', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '菲林斯在队伍中', 'effect': '队伍的感电转为月感电；菲林斯计为月兆角色，队伍月兆提升一级',
     'implementation': 'gi_simulator.skills.flins.mechanics:reaction_capabilities'},
    {'id': 'character:flins.lunar_base', 'name': '月感电基础伤害提升', 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成月感电伤害（含直接月感电）',
     'effect': '基于菲林斯攻击力，每 100 点提升 0.7% 基础伤害，至多 14%',
     'implementation': 'gi_simulator.skills.flins.mechanics:prepare_reaction_damage'},
    {'id': 'character:flins.flame', 'name': FLAME_NAME, 'phase': 'action / resolve_action',
     'condition': '施放元素战技', 'effect': '十秒内普攻与重击转为按战技等级计算的雷元素伤害，战技替换为北国枪阵；离场时结束',
     'implementation': 'gi_simulator.skills.flins.mechanics:enter_flame'},
    {'id': 'character:flins.spearstorm', 'name': SPEARSTORM_NAME, 'phase': 'action',
     'condition': '幽焰显迹期间施放元素战技（独立冷却六秒，一命四秒，不受其他效果影响）',
     'effect': '造成雷元素战技伤害，六秒内元素爆发替换为雷霆交响',
     'implementation': 'gi_simulator.skills.flins.mechanics:build_effects'},
    {'id': 'character:flins.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发',
     'effect': '一次雷元素爆发伤害，随后两次中间段与一次最终段直接月感电伤害；满辉且存在雷暴云时再加两次中间段',
     'implementation': 'gi_simulator.skills.flins.mechanics:build_effects'},
    {'id': 'character:flins.symphony', 'name': SYMPHONY_NAME, 'phase': 'action',
     'condition': '北国枪阵后六秒内施放元素爆发（消耗 30 点能量，不受元素爆发冷却限制）',
     'effect': '一次直接月感电伤害；满辉且存在雷暴云时再加一次',
     'implementation': 'gi_simulator.skills.flins.mechanics:build_effects'},
    {'id': 'character:flins.a1', 'name': A1_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '突破一，队伍月兆为满辉', 'effect': '菲林斯参与的月感电伤害提升 20%',
     'implementation': 'gi_simulator.skills.flins.mechanics:prepare_reaction_damage'},
    {'id': 'character:flins.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四', 'effect': '元素精通提升攻击力的 8%，至多 160 点（四命 10%、220 点）',
     'implementation': 'gi_simulator.skills.flins.mechanics:collect_buffs'},
    {'id': 'character:flins.c1', 'name': C1_NAME, 'phase': 'on_event',
     'condition': '一命，队伍触发月感电反应，5.5 秒一次', 'effect': '菲林斯恢复 8 点元素能量；北国枪阵冷却缩短为四秒',
     'implementation': 'gi_simulator.skills.flins.mechanics:on_event'},
    {'id': 'character:flins.c2', 'name': C2_NAME, 'phase': 'after_hit',
     'condition': '二命，北国枪阵后六秒内下一次普攻命中', 'effect': '额外造成攻击力 50% 的直接月感电伤害',
     'implementation': 'gi_simulator.skills.flins.mechanics:after_own_hit'},
    {'id': 'character:flins.c2_shred', 'name': '渡越魍魉之墙·满辉', 'phase': 'after_hit',
     'condition': '二命，满辉，菲林斯在场时其雷元素攻击命中', 'effect': '敌人雷元素抗性降低 25%，持续七秒',
     'implementation': 'gi_simulator.skills.flins.mechanics:after_own_hit'},
    {'id': 'character:flins.c4', 'name': C4_NAME, 'phase': 'buffs',
     'condition': '四命', 'effect': '菲林斯攻击力提升 20%，并强化幽焰的呢喃',
     'implementation': 'gi_simulator.skills.flins.mechanics:collect_buffs'},
    {'id': 'character:flins.c6', 'name': C6_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '六命', 'effect': '菲林斯的月感电伤害擢升 35%；满辉时全队月感电伤害再擢升 10%',
     'implementation': 'gi_simulator.skills.flins.mechanics:prepare_reaction_damage'},
    {'id': 'character:flins.expire', 'name': '菲林斯状态到期', 'phase': 'expiry',
     'condition': '幽焰显迹、雷霆交响窗口、二命窗口或一命限频结束；或菲林斯离场', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.flins.mechanics:expire_flins'},
    {'id': 'character:flins.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.flins.definition:talent_level'},
)
