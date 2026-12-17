"""菲谢尔：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import FISCHL

CHARACTER_ID = FISCHL.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(FISCHL, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param7', 'electro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'oz_tick': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'skill': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    # 突破四圣裁之雷：80% 攻击力；一命鸦眼协同：22% 攻击力物理普攻；四命：222% 攻击力爆发伤害；
    # 六命协同攻击：30% 攻击力，视为元素战技伤害（gcsim）。
    'a4': DamageComponent(None, None, 'electro', 'attack', 'skill', fixed_multiplier=80, name='断罪雷影·圣裁之雷'),
    'c1': DamageComponent(None, None, 'none', 'attack', 'normal', fixed_multiplier=22, name='幽邃鸦眼·协同攻击'),
    'c4': DamageComponent(None, None, 'electro', 'attack', 'burst', fixed_multiplier=222, name='皇女幻绮谭'),
    'c6': DamageComponent(None, None, 'electro', 'attack', 'skill', fixed_multiplier=30, name='永夜之禽·协同攻击'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'oz_duration': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '夜巡影翼'
BURST_NAME = '至夜幻现'
A1_NAME = '噬星魔鸦'
A4_NAME = '断罪雷影'
TALENT_NAMES = {'combat1': '罪灭之矢', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '幽邃鸦眼'
C2_NAME = '圣裁影羽'
C4_NAME = '皇女幻绮谭'
C6_NAME = '永夜之禽'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
OZ_NAME = '奥兹'
TERMS = {OZ_NAME: ('talents', 'combat2'), '圣裁之雷': ('talents', 'passive2')}

A4_RATIO = 80
C1_RATIO = 22
C2_BONUS = 200
C4_RATIO = 222
C4_HEAL = 20
C6_RATIO = 30
C6_EXTRA_DURATION = 2

# 按帧战斗（gcsim）：战技第 18 帧召唤奥兹（同时锁定面板），召唤伤害在第 38 帧；奥兹召唤后 64 帧首次攻击，之后每
# 59 帧一次，弹道飞行 10 帧；存在 600 帧（六命 720 帧）。爆发若在第 113 帧前切人，奥兹在切人完成后一帧出现、
# 75 帧后首次攻击；否则第 113 帧出现、69 帧后首次攻击。再次召唤（skill_recast）2 帧后重新锁面板并重置攻击计时
# （60 帧后攻击），召唤 / 再次召唤后 92 帧内不能再次召唤。奥兹命中时 67% 几率产 1 个雷元素微粒（0.1 秒一次）。
# 突破四圣裁之雷在反应后 4 帧（同一前台角色 0.5 秒一次），四命治疗在奥兹出现后一帧。
SKILL_SPAWN = 18
SKILL_FIRST_TICK = 64
BURST_FULL_SPAWN = 113
BURST_FULL_FIRST_TICK = 69
BURST_SHORT_FIRST_TICK = 75
OZ_INTERVAL = 59
OZ_TRAVEL = 10
OZ_FRAMES = 600
RECAST_DELAY = 2
RECAST_FIRST_TICK = 60
RECAST_GATE = 92
PARTICLE_CHANCE = .67
PARTICLE_GATE_FRAMES = 6
A4_DELAY = 4
C4_HIT = 8
# 突破四：每名场上角色 0.5 秒一次（gcsim AddStatus 0.5 秒，StatusIsActive 判断）。
A4_GATE_FRAMES = 30
# 六命协同攻击没有冷却：当前场上角色每次开始普攻都触发，持续普攻时每 60 帧再触发（gcsim）；1 帧门控只用于
# 吸收同一帧的重复判定。
C6_GATE_FRAMES = 1
# 触发突破四的雷元素相关反应（gcsim）：超载、感电、月感电、超导、星超导、雷扩散、雷结晶、超绽放、原激化、超激化。
A4_REACTIONS = frozenset(('overloaded', 'electro_charged', 'lunar_charged', 'superconduct', 'stellar_conduct',
                          'hyperbloom', 'quicken', 'aggravate'))
A4_ELEMENT_REACTIONS = frozenset(('swirl', 'crystallize'))


MECHANISMS = (
    {'id': 'character:fischl.oz', 'name': OZ_NAME, 'phase': 'action / periodic',
     'condition': '施放夜巡影翼或至夜幻现', 'effect': '召唤奥兹，存在期间每 59 帧发射雷之魔弹（召唤时锁定面板）；再次召唤奥兹则替换',
     'implementation': 'gi_simulator.skills.fischl.mechanics:build_effects'},
    {'id': 'character:fischl.recast', 'name': f'{OZ_NAME}·再次召唤', 'phase': 'battle',
     'condition': '奥兹存在期间再次点按（skill_recast）', 'effect': '重新锁定奥兹面板并重置攻击计时',
     'implementation': 'gi_simulator.skills.fischl.mechanics:build_effects'},
    {'id': 'character:fischl.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '雷元素伤害；结束时召唤奥兹（已在场则重置存在时间）',
     'implementation': 'gi_simulator.skills.fischl.mechanics:build_effects'},
    {'id': 'character:fischl.a4', 'name': A4_NAME, 'phase': 'on_event',
     'condition': '突破四，奥兹在场时当前场上角色触发雷元素相关反应（每名角色 0.5 秒一次）',
     'effect': '降下圣裁之雷，造成菲谢尔 80% 攻击力的雷元素伤害（使用奥兹的面板）',
     'implementation': 'gi_simulator.skills.fischl.mechanics:a4_triggered'},
    {'id': 'character:fischl.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命，奥兹不在场时菲谢尔普通攻击', 'effect': '追加 22% 攻击力的物理伤害',
     'implementation': 'gi_simulator.skills.fischl.mechanics:build_effects'},
    {'id': 'character:fischl.c2', 'name': C2_NAME, 'phase': 'before_hit',
     'condition': '二命，施放夜巡影翼', 'effect': '召唤伤害额外提高 200% 攻击力',
     'implementation': 'gi_simulator.skills.fischl.mechanics:apply_hit_modifiers'},
    {'id': 'character:fischl.c4', 'name': C4_NAME, 'phase': 'action',
     'condition': '四命，施放至夜幻现', 'effect': '额外造成 222% 攻击力的雷元素伤害；效果结束时恢复 20% 生命值',
     'implementation': 'gi_simulator.skills.fischl.mechanics:build_effects'},
    {'id': 'character:fischl.c6', 'name': C6_NAME, 'phase': 'battle',
     'condition': '六命，奥兹在场时当前场上角色开始普通攻击（持续普攻时每 60 帧一次）', 'effect': '奥兹存在时间延长 2 秒；协同攻击造成 30% 攻击力的雷元素伤害',
     'implementation': 'gi_simulator.skills.fischl.mechanics:oz_frames'},
    {'id': 'character:fischl.expire', 'name': '奥兹离场', 'phase': 'expiry',
     'condition': '奥兹存在时间结束', 'effect': '奥兹不在场',
     'implementation': 'gi_simulator.skills.fischl.mechanics:expire_fischl'},
    {'id': 'character:fischl.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.fischl.definition:talent_level'},
)
