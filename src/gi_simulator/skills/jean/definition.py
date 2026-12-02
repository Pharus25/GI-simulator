"""琴：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import JEAN

CHARACTER_ID = JEAN.character_id
ENERGY_MAX = 80
CONSTELLATION_ID = 301

DEFINITION = CharacterDefinition.for_character(JEAN, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    # 敌人出入蒲公英领域时的风元素伤害（施放时视为进入一次，领域消失时视为离开一次，gcsim 同）。
    'field_enter_exit': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_stamina': ('combat2', 'param2'),
    'skill_max_hold': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'burst_heal_percent': ('combat3', 'param3'),
    'burst_heal_flat': ('combat3', 'param4'),
    'field_heal_percent': ('combat3', 'param5'),
    'field_heal_flat': ('combat3', 'param6'),
    'burst_cooldown': ('combat3', 'param7'),
    'burst_energy': ('combat3', 'param8'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '风压剑'
BURST_NAME = '蒲公英之风'
A1_NAME = '顺风而行'
A4_NAME = '听凭风引'
C1_NAME = '流转剑脊的暴风'
C2_NAME = '守护众人的坚盾'
C4_NAME = '蒲公英的国土'
C6_NAME = '恩眷万民的狮牙'
FIELD_NAME = '蒲公英领域'
TALENT_NAMES = {'combat1': '西风剑术', 'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TERMS = {FIELD_NAME: ('talents', 'combat3')}

# 描述中的数值；业务代码只引用这些名称。
SKILL_COOLDOWN = 6
SKILL_MAX_HOLD = 5
BURST_COOLDOWN = 20
A1_CHANCE = .5
A1_HEAL_RATIO = 15            # 攻击力的 15%（百分点）
A4_ENERGY_RATIO = .2          # 恢复 20% 元素能量：80 × 20% = 16 点（不受元素充能效率影响，gcsim 同）
C1_HOLD_SECONDS = 1
C1_DAMAGE_BONUS = 40
C2_ATTACK_SPEED = 15
C2_DURATION = 15
C4_SHRED = 40
C6_REDUCTION = 35
C6_HITS = 3
C6_DURATION = 10

# 按帧战斗（gcsim）：长按参数 ``skill[hold=N]``（帧，至多 300 即 5 秒），命中帧与衔接帧整体推迟 N 帧；
# 长按至少 60 帧时一命生效。产球：命中产 2 个风元素微粒（0.3 秒一次），另有 67% 概率追加 1 个（1 秒一次）。
SKILL_MAX_HOLD_FRAMES = SKILL_MAX_HOLD * 60
C1_HOLD_FRAMES = C1_HOLD_SECONDS * 60
SKILL_PARTICLES = 2
SKILL_PARTICLE_GATE_FRAMES = 18
SKILL_EXTRA_PARTICLE_CHANCE = .67
SKILL_EXTRA_PARTICLE_GATE_FRAMES = 60
# 爆发（gcsim）：第 40 帧领域展开，敌人进入领域（出入领域伤害）并为全队恢复生命值，第 55 帧爆发伤害；
# 领域持续 600 帧，第 100 帧起每 60 帧为当前场上角色持续治疗（共 10 次），第 640 帧领域消失时敌人离开领域
# （出入领域伤害）。``burst[enter=N]`` 指定敌人进入领域的次数（默认 1），``enter_delay`` 为相邻两次进入的间隔
# （默认 600 / N 帧）。四命的抗性降低每次判定持续 1.2 秒，到领域消失后 1.2 秒为止。
FIELD_START = 40
FIELD_FRAMES = 600
FIELD_TICK_FIRST = 100
FIELD_TICK_INTERVAL = 60
FIELD_TICKS = (FIELD_FRAMES + FIELD_START - FIELD_TICK_FIRST) // FIELD_TICK_INTERVAL + 1   # 10 次持续治疗
C4_LINGER_FRAMES = 72
SELF_SWIRL_UNITS = 1           # 持续治疗判定时对当前场上角色的风元素影响（gcsim 自身扩散，25 点耐久）
BURST_PARAMS = frozenset({'enter', 'enter_delay'})
SKILL_PARAMS = frozenset({'hold'})


MECHANISMS = (
    {'id': 'character:jean.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技（按帧战斗用 skill[hold=N] 指定长按帧数）',
     'effect': '一次风元素伤害；一命长按至少 1 秒时伤害 +40%', 'implementation': 'gi_simulator.skills.jean.mechanics:build_effects'},
    {'id': 'character:jean.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '风元素爆发伤害与敌人进入领域的出入领域伤害；展开蒲公英领域',
     'implementation': 'gi_simulator.skills.jean.mechanics:build_effects'},
    {'id': 'character:jean.field', 'name': FIELD_NAME, 'phase': 'periodic',
     'condition': '蒲公英领域存在（施放后第 40 帧起 600 帧）',
     'effect': '展开时为全队恢复生命值；之后每秒为当前场上角色持续治疗；消失时敌人离开领域受到出入领域伤害（锁定施放时面板）',
     'implementation': 'gi_simulator.skills.jean.mechanics:field_tick'},
    {'id': 'character:jean.a1', 'name': A1_NAME, 'phase': 'after_hit',
     'condition': '突破一，琴的普通攻击命中（50% 几率；按帧战斗抽样，显式接口由调用方确认）',
     'effect': '为全队恢复琴攻击力 15% 的生命值', 'implementation': 'gi_simulator.skills.jean.mechanics:after_own_hit'},
    {'id': 'character:jean.a4', 'name': A4_NAME, 'phase': 'action',
     'condition': '突破四，施放元素爆发', 'effect': '恢复 16 点元素能量（元素能量上限的 20%）',
     'implementation': 'gi_simulator.skills.jean.mechanics:build_effects'},
    {'id': 'character:jean.c1', 'name': C1_NAME, 'phase': 'before_hit',
     'condition': '一命，风压剑长按至少 1 秒', 'effect': '本次风压剑伤害 +40%',
     'implementation': 'gi_simulator.skills.jean.mechanics:before_own_hit'},
    {'id': 'character:jean.c2', 'name': C2_NAME, 'phase': 'battle',
     'condition': '二命，琴在场上时获得元素微粒或元素晶球', 'effect': '全队普通攻击攻击速度 +15%，15 秒（按帧战斗）',
     'implementation': 'gi_simulator.skills.jean.battle:battle_adapter'},
    {'id': 'character:jean.c4', 'name': C4_NAME, 'phase': 'action',
     'condition': '四命，蒲公英领域存在', 'effect': '敌人风元素抗性 -40%（领域展开起，至领域消失后 1.2 秒）',
     'implementation': 'gi_simulator.skills.jean.mechanics:build_effects'},
    {'id': 'character:jean.c6', 'name': C6_NAME, 'phase': 'finalize_action',
     'condition': '六命，蒲公英领域存在，或领域消失后 10 秒内的前 3 次受击',
     'effect': '当前场上角色受到的伤害 -35%', 'implementation': 'gi_simulator.skills.jean.mechanics:reduce_incoming'},
    {'id': 'character:jean.expire', 'name': '琴状态到期', 'phase': 'expiry',
     'condition': '蒲公英领域消失；六命减伤到期', 'effect': '清除领域；六命领域外的减伤次数清零',
     'implementation': 'gi_simulator.skills.jean.mechanics:expire_jean'},
    {'id': 'character:jean.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.jean.definition:talent_level'},
)
