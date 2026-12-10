"""阿蕾奇诺：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ARLECCHINO

CHARACTER_ID = ARLECCHINO.character_id
CONSTELLATION_RECORD_ID = 9601
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(ARLECCHINO, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal', name='斩首之邀 · 四段伤害 · 1'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal', name='斩首之邀 · 四段伤害 · 2'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_6': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge', name='斩首之邀 · 低空坠地冲击伤害'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge', name='斩首之邀 · 高空坠地冲击伤害'),
    'skill_spike': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
    'skill_cleave': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill'),
    'directive_tick': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    # 二命厄月血火：攻击力 900% 的火元素伤害（gcsim 不计为任何攻击类型）。
    'c2_bloodfire': DamageComponent(None, None, 'pyro', 'attack', None, fixed_multiplier=900, name='厄月血火'),
}, talent_upgrades={'combat1': 3, 'combat3': 5}, extra_parameters={
    'masque_bonus': ('combat1', 'param12'),
    'masque_consume': ('combat1', 'param13'),
    'masque_threshold': ('combat1', 'param14'),
    'directive_ticks': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'directive_interval': ('combat2', 'param6'),
    'directive_bond': ('combat2', 'param7'),
    'burst_heal_bond': ('combat3', 'param3'),
    'burst_heal_attack': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

NORMAL_NAME = '斩首之邀'
SKILL_NAME = '万相化灰'
BURST_NAME = '厄月将升'
A1_NAME = '唯苦痛可偿还'
A4_NAME = '唯力量可守护'
PASSIVE_NAME = '唯厄月可知晓'
TALENT_NAMES = {'combat1': NORMAL_NAME, 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': PASSIVE_NAME}
C1_NAME = '「所有的仇与债皆由我偿…」'
C2_NAME = '「所有的赏与罚皆自我出…」'
C4_NAME = '「此后，你们须相爱相护…」'
C6_NAME = '「自此以后，我们将共飨新生。」'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
MASQUE_NAME = '红死之宴'
DIRECTIVE_NAME = '血偿勒令'
DUE_NAME = '血偿勒令·结'
BLOODFIRE_NAME = '厄月血火'
BURST_HEAL_NAME = f'{BURST_NAME}·治疗'
TERMS = {MASQUE_NAME: ('talents', 'combat1'), DIRECTIVE_NAME: ('talents', 'combat2'), DUE_NAME: ('talents', 'passive1'),
         BLOODFIRE_NAME: ('constellations', 'c2')}

# 天赋与命座描述中的数值（百分点、秒）。
PASSIVE_PYRO_BONUS = 40
SKILL_BOND_LIMIT = 145  # 施放战技后 35 秒内经由血偿勒令至多赋予的生命之契（生命值上限的百分比）
SKILL_LIMIT_DURATION = 35
DIRECTIVE_DURATION = 30
DIRECTIVE_TICKS = 2
DUE_BOND = 130  # 血偿勒令·结回收时赋予的生命之契
A1_UPGRADE = 5
MASQUE_CD_REDUCTION = 0.8
MASQUE_CONSUME_INTERVAL = .03
C1_BONUS = 100
C2_INTERVAL = 10
C4_CD_REDUCTION = 2
C4_ENERGY = 15
C4_INTERVAL = 10
C6_BURST_RATIO = 700
C6_CRIT_RATE = 10
C6_CRIT_DAMAGE = 70
C6_DURATION = 20
C6_INTERVAL = 15

# 按帧战斗（gcsim）：战技尖刺第 17 帧、切斩第 38 帧命中（切斩施加血偿勒令，命中产 5 个火元素微粒，0.3 秒一次），
# 第 39 帧开始 35 秒的生命之契上限，第 16 帧开始冷却；勒令每 5 秒造成一次伤害（共 2 次），5 秒后升级为结。
# 重击在第 12 帧回收勒令（紧接普攻时提前 12 帧，并在第 25 帧命中）；爆发在第 22 帧回收、第 107 帧清除战技冷却、
# 第 110 帧命中、第 123 帧治疗。二命厄月血火在回收后 50 帧命中。普攻消耗生命之契 2 帧一次。
CHARGED_WINDUP = 12
# gcsim ``charge[early_cancel=1]``：重击只回收血偿勒令（不出手攻击），第 13 帧（紧接普攻为第 1 帧）起必须接冲刺或跳跃。
CHARGED_PARAMS = frozenset({'early_cancel'})
EARLY_CANCEL_FRAMES = 13
BURST_SKILL_RESET = 107
SKILL_LIMIT_FRAME = 39
C2_DELAY = 50
PARTICLE_COUNT = 5
PARTICLE_GATE_FRAMES = 18
MASQUE_GATE_FRAMES = 2

MECHANISMS = (
    {'id': 'character:arlecchino.masque', 'name': MASQUE_NAME, 'phase': 'before_hit / after_hit',
     'condition': '生命之契 ≥ 生命值上限的 30%',
     'effect': '普攻、重击与下落攻击转为无法被附魔覆盖的火元素伤害；普攻命中时追加攻击力 × 生命之契百分比 × 红死之宴提升的伤害，'
               '并消耗当前 7.5% 的生命之契（按帧战斗中每 0.03 秒至多一次，显式接口用 HitContext 确认）',
     'implementation': 'gi_simulator.skills.arlecchino.mechanics:apply_hit_modifiers'},
    {'id': 'character:arlecchino.masque_cooldown', 'name': f'{MASQUE_NAME}·冷却缩短', 'phase': 'battle',
     'condition': '按帧战斗中红死之宴普攻命中消耗生命之契（0.03 秒一次）', 'effect': '万相化灰冷却缩短 0.8 秒',
     'implementation': 'gi_simulator.skills.arlecchino.battle:battle_adapter'},
    {'id': 'character:arlecchino.directive', 'name': DIRECTIVE_NAME, 'phase': 'after_hit / periodic',
     'condition': '万相化灰的切斩命中敌人', 'effect': '施加血偿勒令 30 秒，每 5 秒造成一次火元素战技伤害（至多 2 次）；'
                                                 '开始 35 秒内经由勒令至多赋予 145% 生命值上限的生命之契',
     'implementation': 'gi_simulator.skills.arlecchino.mechanics:apply_directive'},
    {'id': 'character:arlecchino.absorb', 'name': f'{DIRECTIVE_NAME}·回收', 'phase': 'action',
     'condition': '重击或施放厄月将升时，敌人带有血偿勒令', 'effect': '清除勒令并赋予 65%（结：130%）生命值上限的生命之契（受上限限制）',
     'implementation': 'gi_simulator.skills.arlecchino.mechanics:absorb_directive'},
    {'id': 'character:arlecchino.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '回收勒令后造成火元素伤害，清除万相化灰冷却，并恢复 150% 生命之契 + 150% 攻击力的生命值',
     'implementation': 'gi_simulator.skills.arlecchino.mechanics:build_effects'},
    {'id': 'character:arlecchino.a1', 'name': A1_NAME, 'phase': 'expiry',
     'condition': '突破一，血偿勒令施加 5 秒后', 'effect': '升级为血偿勒令·结（回收时赋予 130% 生命之契）；击败敌人的效果不模拟',
     'implementation': 'gi_simulator.skills.arlecchino.mechanics:expire_in_place'},
    {'id': 'character:arlecchino.passive', 'name': PASSIVE_NAME, 'phase': 'buffs / healing',
     'condition': '战斗状态', 'effect': '获得 40% 火元素伤害加成；只能通过厄月将升恢复生命值（其他治疗无效，也不抵消生命之契）',
     'implementation': 'gi_simulator.skills.arlecchino.mechanics:collect_buffs'},
    {'id': 'character:arlecchino.c1', 'name': C1_NAME, 'phase': 'before_hit',
     'condition': '一命', 'effect': '红死之宴提升提高 100%（抗打断不模拟）',
     'implementation': 'gi_simulator.skills.arlecchino.mechanics:apply_hit_modifiers'},
    {'id': 'character:arlecchino.c2', 'name': C2_NAME, 'phase': 'battle',
     'condition': '二命（需突破一）：勒令施加即为结；回收结时（10 秒一次）',
     'effect': '唤出厄月血火，造成攻击力 900% 的火元素伤害（抗性提升不模拟）',
     'implementation': 'gi_simulator.skills.arlecchino.battle:battle_adapter'},
    {'id': 'character:arlecchino.c4', 'name': C4_NAME, 'phase': 'battle',
     'condition': '四命，成功回收血偿勒令（10 秒一次）', 'effect': '厄月将升冷却缩短 2 秒，恢复 15 点元素能量',
     'implementation': 'gi_simulator.skills.arlecchino.battle:battle_adapter'},
    {'id': 'character:arlecchino.c6', 'name': C6_NAME, 'phase': 'before_hit / buffs',
     'condition': '六命：厄月将升伤害；施放万相化灰后 20 秒（15 秒一次）',
     'effect': '爆发追加攻击力 × 生命之契百分比 × 700% 的伤害；普攻与爆发暴击率提升 10%、暴击伤害提升 70%',
     'implementation': 'gi_simulator.skills.arlecchino.mechanics:apply_hit_modifiers'},
    {'id': 'character:arlecchino.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '普攻在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.arlecchino.definition:talent_level'},
)
