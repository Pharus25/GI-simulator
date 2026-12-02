"""优菈：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import EULA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = EULA.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(EULA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5_hit_1': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5_hit_2': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    # 重击：charged_attack 只结算终结挥砍，旋转循环 charged_spin 只提供单段计算（不模拟体力与旋转次数）。
    # gcsim 未实现优菈重击，按帧战斗使用暂定默认值（第 40 帧命中、60 帧，同迪卢克）。
    'charged_spin': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
    'icewhirl_brand': DamageComponent('combat2', 'param3', 'cryo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'lightfall_sword': DamageComponent('combat3', 'param2', 'none', 'attack', 'burst'),
    'shattered_lightfall_sword': DamageComponent(
        'combat3', 'param2', 'none', 'attack', 'burst', name='残缺光降之剑', ratio=0.5,
    ),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param8'),
    'charged_max_duration': ('combat1', 'param9'),
    'physical_res_shred': ('combat2', 'param4'),
    'cryo_res_shred': ('combat2', 'param5'),
    'res_shred_duration': ('combat2', 'param6'),
    'skill_press_cooldown': ('combat2', 'param7'),
    'skill_hold_cooldown': ('combat2', 'param8'),
    'grimheart_def_bonus': ('combat2', 'param9'),
    'grimheart_duration': ('combat2', 'param13'),
    'lightfall_stack_multiplier': ('combat3', 'param3'),
    'lightfall_max_stacks': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '冰潮的涡旋'
BURST_NAME = '凝浪之光剑'
A1_NAME = '潮卷冰削'
A4_NAME = '战欲涌现'
TALENT_NAMES = {
    'combat1': '西风剑术·宗室',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
C1_NAME = '光潮的幻象'
C2_NAME = '海沫的少女'
C4_NAME = '自卑者的逞强'
C6_NAME = '高贵者的义务'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
GRIMHEART_TERM = '冷酷之心'
ICEWHIRL_TERM = '冰涡之剑'
LIGHTFALL_TERM = '光降之剑'
SHATTERED_TERM = '残缺光降之剑'
TERMS = {
    GRIMHEART_TERM: ('talents', 'combat2'),
    ICEWHIRL_TERM: ('talents', 'combat2'),
    LIGHTFALL_TERM: ('talents', 'combat3'),
    SHATTERED_TERM: ('talents', 'passive1'),
}

# 描述与上游常量；validation.py 核对。
GRIMHEART_MAX_STACKS = 2
GRIMHEART_DURATION = 18.0
GRIMHEART_DEF_PER_STACK = 30.0
GRIMHEART_ICD = 0.3
RES_SHRED_DURATION = 7.0
SKILL_PRESS_COOLDOWN = 4.0
SKILL_HOLD_COOLDOWN = 10.0
LIGHTFALL_DURATION = 7.0
LIGHTFALL_STACK_ICD = 0.1
LIGHTFALL_MAX_STACKS = 30
BURST_COOLDOWN = 20.0
A1_BASE_RATIO = 0.5
C1_PHYSICAL_BONUS = 30.0
C1_BASE_DURATION = 6.0
C1_PER_STACK_DURATION = 6.0
C1_MAX_DURATION = 18.0
C4_HP_THRESHOLD = 50
C4_DAMAGE_BONUS = 25.0
C6_INITIAL_STACKS = 5
C6_EXTRA_STACK_CHANCE = 0.5

# 按帧战斗（gcsim）：
# - 点按战技：第 16 帧进 4 秒（240 帧）冷却，第 20 帧命中（1U 冰、钝击、无附着冷却），命中获得 1 层冷酷之心
#   （18 秒，0.3 秒 / 18 帧间隔）并产 1 个冰元素微粒、50% 几率 2 个（0.3 秒 / 18 帧门控）。
# - 长按战技：第 0 帧消耗全部冷酷之心并结算一命物伤加成（6 + 6 * 消耗层数，至多 18 秒），第 46 帧进 10 秒冷却
#   （二命缩短为 4 秒 / 240 帧），第 49 帧挥砍命中（1U 冰、钝击、无附着冷却；产 2 个冰元素微粒、50% 几率 3 个，
#   0.5 秒 / 30 帧门控）；消耗每层冷酷之心在第 79 / 92 帧各生成 1 柄冰涡之剑（1U 冰、标准附着冷却，命中降低物理与冰抗
#   7 秒——上游 param6 为 7 秒，gcsim 为 7*层数 秒）；一次性消耗 2 层且达突破一时在第 108 帧引爆残缺光降之剑（物理爆发伤害、钝击）。
# - 元素爆发：第 0 帧触发突破四（重置战技冷却并获得 1 层冷酷之心），第 97 帧进 20 秒冷却，第 100 帧初段命中（2U 冰、钝击、
#   无附着冷却），第 107 帧扣 80 能量，第 117 帧开启光降之剑充能（六命初始 5 层），第 565 帧（或退场时）立即结束充能并在
#   35 帧后（正常第 600 帧）以爆炸时刻的实时面板结算光降之剑物理爆发伤害（钝击）。
# - 下落攻击：gcsim 中碰撞伤害固定在低空下落命中前 6 帧（第 31 帧）。
SKILL_PRESS_COOLDOWN_FRAMES = int(SKILL_PRESS_COOLDOWN * 60)
SKILL_PRESS_PARTICLE_GATE_FRAMES = 18
SKILL_PRESS_EXTRA_PARTICLE_CHANCE = 0.5
SKILL_HOLD_PARTICLE_GATE_FRAMES = 30
SKILL_HOLD_EXTRA_PARTICLE_CHANCE = 0.5
ICEWHIRL_HITMARKS = (79, 92)
A1_HITMARK = 108
BURST_WALK_CANCEL_FRAME = 117
LIGHTFALL_TRIGGER_FRAME = 565
LIGHTFALL_HITMARK = 35
PLUNGE_COLLISION_FRAME = 31
PLUNGE_PARAMS = frozenset(('collision',))
LIGHTFALL_PARAMS = frozenset(('stacks',))

MECHANISMS = (
    {'id': 'character:eula.skill', 'name': f'{SKILL_NAME}（点按）', 'phase': 'action / after_hit / battle adapter',
     'condition': '点按施放元素战技',
     'effect': '第 16 帧进 4 秒冷却，第 20 帧造成 1U 冰元素战技伤害（钝击、无附着冷却）；命中获得 1 层冷酷之心'
               '（每层提高 30% 防御力，至多 2 层，持续 18 秒，0.3 秒内至多触发 1 次；抗打断不模拟）并产 1～2 个冰元素微粒（50% 几率 2 个）',
     'implementation': 'gi_simulator.skills.eula.mechanics:build_effects'},
    {'id': 'character:eula.skill_hold', 'name': f'{SKILL_NAME}（长按）', 'phase': 'action / after_hit / battle adapter',
     'condition': '长按施放元素战技',
     'effect': '消耗所有冷酷之心；第 46 帧进 10 秒冷却（二命 4 秒），第 49 帧造成 1U 冰元素战技伤害（钝击、无附着冷却）'
               '并产 2～3 个冰元素微粒（50% 几率 3 个）；每消耗 1 层转化为 1 柄冰涡之剑（第 79 / 92 帧命中，1U 冰、标准附着冷却），'
               '冰涡之剑命中使敌人物理抗性与冰元素抗性降低（按战技等级 16%～25%，持续 7 秒）',
     'implementation': 'gi_simulator.skills.eula.mechanics:build_effects'},
    {'id': 'character:eula.grimheart', 'name': GRIMHEART_TERM, 'phase': 'buffs',
     'condition': '优菈持有冷酷之心层数（1～2 层）',
     'effect': '每层使优菈的防御力提高 30%（至多 60%），持续 18 秒，重新获取时刷新持续时间；抗打断不模拟',
     'implementation': 'gi_simulator.skills.eula.mechanics:collect_buffs'},
    {'id': 'character:eula.burst', 'name': BURST_NAME, 'phase': 'action / after_hit / before_hit / battle adapter',
     'condition': '施放元素爆发',
     'effect': '第 97 帧进 20 秒冷却、第 100 帧造成 2U 冰元素爆发伤害（钝击、无附着冷却）、第 107 帧扣 80 能量；'
               '第 117 帧开启光降之剑充能（显式接口施放时立即开启），优菈在场上以普通攻击、元素战技或元素爆发造成伤害时'
               '每 0.1 秒积蓄 1 层能量（至多 30 层）；第 565 帧或优菈退场时触发并于 35 帧后（正常第 600 帧）以实时面板引爆光降之剑，'
               '造成基础倍率与层数倍率之和的物理爆发伤害（钝击）',
     'implementation': 'gi_simulator.skills.eula.mechanics:build_effects'},
    {'id': 'character:eula.a1', 'name': A1_NAME, 'phase': 'action / battle adapter',
     'condition': '突破一，长按冰潮的涡旋一次性消耗 2 层冷酷之心',
     'effect': '第 108 帧引爆残缺光降之剑，造成等同于凝浪之光剑的光降之剑基础伤害 50% 的物理爆发伤害（钝击、计入爆发等级）',
     'implementation': 'gi_simulator.skills.eula.mechanics:build_effects'},
    {'id': 'character:eula.a4', 'name': A4_NAME, 'phase': 'action / battle adapter',
     'condition': '突破四，施放凝浪之光剑时',
     'effect': '重置冰潮的涡旋冷却时间，并为优菈赋予 1 层冷酷之心（刷新 18 秒持续时间）',
     'implementation': 'gi_simulator.skills.eula.mechanics:build_effects'},
    {'id': 'character:eula.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命，长按冰潮的涡旋消耗至少 1 层冷酷之心',
     'effect': '优菈的物理伤害加成提高 30%，持续 6 秒，每消耗 1 层延长 6 秒（消耗 1 / 2 层持续 12 / 18 秒，至多 18 秒）',
     'implementation': 'gi_simulator.skills.eula.mechanics:build_effects'},
    {'id': 'character:eula.c2', 'name': C2_NAME, 'phase': 'battle adapter',
     'condition': '二命，长按施放冰潮的涡旋',
     'effect': '长按冷却时间缩短至与点按相同（10 秒 → 4 秒）',
     'implementation': 'gi_simulator.skills.eula.battle:battle_adapter'},
    {'id': 'character:eula.c4', 'name': C4_NAME, 'phase': 'before_hit', 'snapshot': 'live',
     'condition': '四命，光降之剑（含突破一残缺光降之剑）命中生命值低于 50% 的敌人（由 EulaState.c4_enemy_below_half 显式声明，默认关闭）',
     'effect': '造成的伤害提高 25%',
     'implementation': 'gi_simulator.skills.eula.mechanics:before_hit'},
    {'id': 'character:eula.c6', 'name': C6_NAME, 'phase': 'action / after_hit / battle adapter',
     'condition': '六命，创造光降之剑及为其积蓄能量时',
     'effect': '光降之剑立即获得 5 层能量；积蓄能量层数时有 50% 概率额外获得 1 层（按帧战斗按战斗随机数判定，显式接口由 EulaHitInputs.c6_extra_stack 确认）',
     'implementation': 'gi_simulator.skills.eula.mechanics:after_hit'},
    {'id': 'character:eula.expire', 'name': '优菈状态到期', 'phase': 'expiry',
     'condition': '冷酷之心、冷酷之心获取间隔、光降之剑充能窗口或光降之剑叠层间隔到期',
     'effect': '清除或复位对应状态',
     'implementation': 'gi_simulator.skills.eula.mechanics:expire'},
    {'id': 'character:eula.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成',
     'effect': '爆发在 3 命提升三级；战技在 5 命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.eula.definition:talent_level'},
)
