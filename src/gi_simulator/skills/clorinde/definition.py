"""克洛琳德：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import CLORINDE

CHARACTER_ID = CLORINDE.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(CLORINDE, {
    # 逐影之誓：普攻、重击与下落为物理伤害。
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_3': DamageComponent('combat1', 'param7', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param10', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param11', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param13', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param14', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param15', 'none', 'attack', 'plunge'),
    # 夜巡状态：驰猎与贯夜的倍率来自战技，视为普通攻击伤害（无法被附魔覆盖的雷元素）。
    'swift_hunt_shot': DamageComponent('combat2', 'param1', 'electro', 'attack', 'normal',
                                  name='狩夜之巡 · 驰猎伤害（普通射击）'),
    'swift_hunt_pierce': DamageComponent('combat2', 'param2', 'electro', 'attack', 'normal',
                                  name='狩夜之巡 · 驰猎伤害（穿透射击）'),
    'impale': DamageComponent('combat2', 'param4', 'electro', 'attack', 'normal',
                                  name='狩夜之巡 · 贯夜伤害（无生命之契）'),
    'impale_bond': DamageComponent('combat2', 'param5', 'electro', 'attack', 'normal',
                                  name='狩夜之巡 · 贯夜伤害（有生命之契）'),
    'impale_full': DamageComponent('combat2', 'param7', 'electro', 'attack', 'normal',
                                  name='狩夜之巡 · 贯夜伤害（贯夜·契令）'),
    'surging_blade': DamageComponent('combat2', 'param10', 'electro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'c1_shade': DamageComponent(None, None, 'electro', 'attack', 'normal', fixed_multiplier=30, name='夜巡之影'),
    'c6_glimbright': DamageComponent(None, None, 'electro', 'attack', 'normal', fixed_multiplier=200, name='明烛之影'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param12'),
    'swift_hunt_bond': ('combat2', 'param3'),
    'impale_bond_heal': ('combat2', 'param6'),
    'impale_full_heal': ('combat2', 'param8'),
    'healing_bond': ('combat2', 'param9'),
    'surging_blade_interval': ('combat2', 'param11'),
    'vigil_duration': ('combat2', 'param12'),
    'skill_cooldown': ('combat2', 'param13'),
    'burst_bond': ('combat3', 'param2'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '狩夜之巡'
BURST_NAME = '残光将终'
A1_NAME = '破夜的明焰'
A4_NAME = '契令的酬偿'
TALENT_NAMES = {'combat1': '逐影之誓', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '「自此，行过烛影之帷」'
C2_NAME = '「自此，直面长夜之危」'
C4_NAME = '「铭记泪，生命与仁爱」'
C6_NAME = '「为此，勿将希望弃扬」'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
VIGIL_NAME = '夜巡'
SWIFT_HUNT_NAME = '驰猎'
IMPALE_NAME = '贯夜'
IMPALE_FULL_NAME = '贯夜·契令'
SURGING_NAME = '流涌之刃'
TERMS = {VIGIL_NAME: ('talents', 'combat2'), SWIFT_HUNT_NAME: ('talents', 'combat2'),
         IMPALE_NAME: ('talents', 'combat2'), IMPALE_FULL_NAME: ('talents', 'combat2'),
         SURGING_NAME: ('talents', 'combat2'), '夜巡之影': ('constellations', 'c1'), '明烛之影': ('constellations', 'c6')}

A1_RATIO = 20
A1_CAP = 1800
A1_STACKS = 3
A1_DURATION = 15
A4_CRIT_RATE = 10
A4_STACKS = 2
A4_DURATION = 15
C1_INTERVAL = 1.2
C1_HITS = 2
C2_RATIO = 30
C2_CAP = 2700
C4_PER_PERCENT = 2
C4_CAP = 200
C6_CRIT_RATE = 10
C6_CRIT_DAMAGE = 70
C6_DURATION = 12
C6_SHADES = 6
C6_SHADE_INTERVAL = 1

# 按帧战斗（gcsim）：夜巡在战技第 6 帧开始，持续 7.5 秒（共 456 帧，退场解除）；战技冷却第 6 帧开始。驰猎命中时
# 生命之契低于 100% 则赋予 35% 生命值上限的生命之契，并在流涌之刃间隔外于 42 帧后降下流涌之刃；驰猎与贯夜每次命中
# 产 1 个雷元素微粒（2 秒一次）。爆发第 13 帧赋予生命之契。一命夜巡之影在触发后 1 帧命中，六命明烛之影在贯夜·契令
# 施放后 37 帧命中。
VIGIL_FRAMES = 456
SURGING_DELAY = 42
PARTICLE_GATE_FRAMES = 120
C1_DELAY = 1
C6_DELAY = 37
# 「雷元素相关反应」（gcsim 同）：感电、月感电、超载、超导、星超导、原激化、超激化、超绽放，以及雷元素的扩散与结晶。
ELECTRO_REACTIONS = ('electro_charged', 'lunar_charged', 'overloaded', 'superconduct', 'stellar_conduct', 'quicken',
                     'aggravate', 'hyperbloom')


MECHANISMS = (
    {'id': 'character:clorinde.vigil', 'name': VIGIL_NAME, 'phase': 'action / battle',
     'condition': '施放狩夜之巡', 'effect': '进入夜巡 7.5 秒（退场解除）：普攻转为驰猎，战技转为贯夜（不受战技冷却限制），无法重击；'
     '贯夜以外的治疗转为 80%（突破四 100%）治疗量的生命之契',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:build_effects'},
    {'id': 'character:clorinde.swift_hunt', 'name': SWIFT_HUNT_NAME, 'phase': 'action / after_hit',
     'condition': '夜巡中普通攻击', 'effect': '生命之契不低于 100% 时为普通射击，否则为穿透射击并赋予 35% 生命值上限的生命之契；'
     '命中时降下流涌之刃（10 秒一次）',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:after_hit'},
    {'id': 'character:clorinde.impale', 'name': IMPALE_NAME, 'phase': 'action',
     'condition': '夜巡中施放元素战技', 'effect': '按施放时的生命之契：0% 普通突进；低于 100% 按生命之契的一定比例治疗并提高伤害；'
     '不低于 100% 为贯夜·契令（三段，按更高比例治疗）',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:impale'},
    {'id': 'character:clorinde.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '按生命值上限赋予生命之契（第 13 帧），造成五段雷元素伤害',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:build_effects'},
    {'id': 'character:clorinde.a1', 'name': A1_NAME, 'phase': 'on_event / before_hit',
     'condition': '突破一，队伍触发雷元素相关反应（每层独立 15 秒，至多 3 层）',
     'effect': '克洛琳德的雷元素普攻与残光将终的伤害提高攻击力的 20%×层数，至多 1800',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:apply_hit_modifiers'},
    {'id': 'character:clorinde.a4', 'name': A4_NAME, 'phase': 'health / buffs',
     'condition': '突破四，生命之契不低于 100% 时数值变化（每层独立 15 秒，至多 2 层）',
     'effect': '暴击率 +10%/层；夜巡中治疗转化比例提升至 100%',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:on_health_events'},
    {'id': 'character:clorinde.c1', 'name': C1_NAME, 'phase': 'after_hit',
     'condition': '一命，夜巡中雷元素普攻命中（1.2 秒一次）', 'effect': '夜巡之影两次协同攻击，各造成 30% 攻击力的雷元素普攻伤害',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:after_hit'},
    {'id': 'character:clorinde.c2', 'name': C2_NAME, 'phase': 'before_hit',
     'condition': '二命', 'effect': '破夜的明焰改为攻击力的 30%×层数，至多 2700',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:apply_hit_modifiers'},
    {'id': 'character:clorinde.c4', 'name': C4_NAME, 'phase': 'before_hit',
     'condition': '四命，残光将终命中', 'effect': '每 1% 生命之契提高 2% 伤害，至多 200%（命中时读取）',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:apply_hit_modifiers'},
    {'id': 'character:clorinde.c6', 'name': C6_NAME, 'phase': 'action / buffs',
     'condition': '六命', 'effect': '施放狩夜之巡后 12 秒暴击率 +10%、暴击伤害 +70%；贯夜·契令时唤出明烛之影（200% 攻击力，'
     '1 秒一次，每次夜巡至多 6 次）；受击时的明烛之影与减伤不模拟',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:collect_buffs'},
    {'id': 'character:clorinde.expire', 'name': '克洛琳德状态到期', 'phase': 'expiry',
     'condition': '夜巡、破夜的明焰 / 契令的酬偿各层、流涌之刃 / 一命 / 六命间隔结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.clorinde.mechanics:expire_clorinde'},
    {'id': 'character:clorinde.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.clorinde.definition:talent_level'},
)
