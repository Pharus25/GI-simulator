"""魈：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import XIAO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = XIAO.character_id
ENERGY_MAX = 70

DEFINITION = CharacterDefinition.for_character(XIAO, {
    'normal_attack_1_hit_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_1_hit_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param7', 'none', 'attack', 'normal'),
    'normal_attack_6': DamageComponent('combat1', 'param8', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param9', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param13', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param2'),
    'burst_damage_bonus': ('combat3', 'param1'),
    'burst_hp_drain': ('combat3', 'param2'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '风轮两立'
BURST_NAME = '靖妖傩舞'
A1_NAME = '降魔·平妖大圣'
A4_NAME = '坏劫·国土碾尘'
TALENT_NAMES = {
    'combat1': '卷积微尘',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
C1_NAME = '坏劫·毁坏三界'
C2_NAME = '空劫·虚空华开敷变'
C4_NAME = '神通·诸苦灭尽'
C6_NAME = '降魔·护法夜叉'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
MASK_TERM = '夜叉傩面'
TERMS = {
    MASK_TERM: ('talents', 'combat3'),
}

# 描述与上游常量；validation.py 核对。
SKILL_CHARGES = 2
C1_SKILL_CHARGES = 3
SKILL_COOLDOWN = 10
BURST_DURATION = 15
BURST_COOLDOWN = 18
A1_STEP_BONUS = 5
A1_MAX_STACKS = 5
A1_INTERVAL = 3
A4_STACK_BONUS = 15
A4_MAX_STACKS = 3
A4_DURATION = 7
C2_OFF_FIELD_ER = 25
C4_HP_THRESHOLD = 50
C4_DEF_BONUS = 100
C6_MIN_TARGETS = 2
C6_DURATION = 1.0

# 按帧战斗（gcsim）：
# - 战技第 0 帧锁定面板并进 10 秒（600 帧）冷却，第 4 帧造成 1U 风伤（0.1 秒 / 6 帧内仅首击附着）；
#   非靖妖傩舞状态下施放的战技命中时产 3 个风元素微粒（默认延迟 100 帧）；施放后第 15 帧（0.25 秒）叠加突破四（7 秒 = 420 帧）。
# - 爆发第 0 帧进入靖妖傩舞（持续 900 + 57 = 957 帧，退场立刻解除），第 29 帧进 18 秒（1080 帧）冷却，第 36 帧扣 70 能量；
#   突破一于第 0/180/360/540/720 帧依次提供 1～5 层（5%～25%）全伤害加成；
#   生命流失自第 117 帧（57 + 60）起每 60 帧扣除当前生命值的对应比例，共 14 次（至第 897 帧，< 957）。
# - 靖妖傩舞期间：跳跃帧数为 58 帧（低空下落 5 帧、高空下落 6 帧）；重击与普攻共用附着冷却；
#   下落碰撞伤害固定在第 38 帧（lowPlungeHitmarkX - 6 = 44 - 6），高/低空坠地命中均在第 46 帧（gcsim 低空默认分支亦用 highPlungeHitmarkX）。
# - 六命：单目标战斗不会自动触发；若通过显式输入确认命中至少 2 名敌人，按 gcsim 立刻恢复 1 次战技充能并开启 72 帧（1.2 秒）无冷却窗口。
SKILL_COOLDOWN_FRAMES = SKILL_COOLDOWN * 60
SKILL_PARTICLES = 3
A4_DELAY_FRAMES = 15
A4_DURATION_FRAMES = A4_DURATION * 60
BURST_START_FRAMES = 57
BURST_DURATION_FRAMES = BURST_DURATION * 60 + BURST_START_FRAMES
BURST_DRAIN_FIRST_FRAME = BURST_START_FRAMES + 60
BURST_DRAIN_INTERVAL_FRAMES = 60
BURST_DRAIN_TICKS = 14
A1_INTERVAL_FRAMES = A1_INTERVAL * 60
BURST_JUMP_DURATION = 58
BURST_JUMP_TRANSITIONS = {'low_plunge': 5.0, 'high_plunge': 6.0}
PLUNGE_COLLISION_FRAME = 38
# 闲云仙力助推期间的下落攻击（gcsim xiao/plunge.go）：XY 为只有仙力助推，XYX 为同时处于靖妖傩舞。
# (动作时长, 衔接帧, 命中帧)；坠地冲击伤害碰撞段在命中前 6 帧（低空命中帧 − 6）。
XIANYUN_PLUNGE_TIMINGS = {
    ('low_plunge', False): (73, {'normal': 59, 'skill': 58, 'burst': 58, 'dash': 58, 'jump': 58, 'swap': 62}, 45),
    ('high_plunge', False): (75, {'normal': 60, 'skill': 60, 'burst': 61, 'dash': 62, 'jump': 60, 'swap': 63}, 46),
    ('low_plunge', True): (73, {'normal': 59, 'skill': 58, 'burst': 58, 'dash': 59, 'jump': 60, 'swap': 62}, 46),
    ('high_plunge', True): (75, {'normal': 61, 'skill': 62, 'burst': 62, 'dash': 62, 'jump': 62, 'swap': 64}, 47),
}
XIANYUN_COLLISION_FRAMES = {False: 39, True: 40}
PLUNGE_PARAMS = frozenset(('collision', 'targets'))
C6_DURATION_FRAMES = 72

MECHANISMS = (
    {'id': 'character:xiao.skill', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
     'condition': '施放元素战技（初始 2 次充能，冷却 10 秒）',
     'effect': '第 0 帧锁定面板并进入 10 秒冷却，第 4 帧造成 1U 风元素战技伤害（6 帧内至多附着 1 次）；'
               '非靖妖傩舞状态下施放的战技命中时产生 3 个风元素微粒；空中施放位移不模拟',
     'implementation': 'gi_simulator.skills.xiao.mechanics:build_effects'},
    {'id': 'character:xiao.burst', 'name': BURST_NAME, 'phase': 'action / buffs / battle adapter',
     'condition': '施放元素爆发进入夜叉傩面（持续 15 秒，按帧战斗为 957 帧；退场立即解除）',
     'effect': '普通攻击、重击与下落攻击转为无法被附魔覆盖的风元素伤害并提高伤害（按爆发等级）；'
               '按帧战斗中重击与普攻共用附着冷却、跳跃可衔接低/高空下落；'
               '自第 117 帧起每 60 帧消耗当前生命值的对应比例（共 14 次）',
     'implementation': 'gi_simulator.skills.xiao.mechanics:collect_buffs'},
    {'id': 'character:xiao.a1', 'name': A1_NAME, 'phase': 'buffs / battle adapter',
     'condition': '突破一，处于靖妖傩舞状态',
     'effect': '获得 5% 全伤害加成，之后每经过 3 秒（180 帧）额外提高 5%，至多 25%（5 层）；退场或爆发结束时清除',
     'implementation': 'gi_simulator.skills.xiao.mechanics:collect_buffs'},
    {'id': 'character:xiao.a4', 'name': A4_NAME, 'phase': 'after_action / buffs / battle adapter', 'snapshot': 'live',
     'condition': '突破四，施放风轮两立后（按帧战斗于第 15 帧叠加）',
     'effect': '之后 7 秒内风轮两立造成的伤害提高 15%，至多叠加 3 层（45%），叠加时刷新持续时间；不影响触发该层的本次战技',
     'implementation': 'gi_simulator.skills.xiao.mechanics:collect_buffs'},
    {'id': 'character:xiao.c1', 'name': C1_NAME, 'phase': 'battle adapter',
     'condition': '一命，常驻',
     'effect': '风轮两立的可使用次数增加 1 次（2 次 → 3 次）',
     'implementation': 'gi_simulator.skills.xiao.battle:battle_adapter'},
    {'id': 'character:xiao.c2', 'name': C2_NAME, 'phase': 'buffs',
     'condition': '二命，魈处于队伍后台时',
     'effect': '魈自身的元素充能效率提高 25%',
     'implementation': 'gi_simulator.skills.xiao.mechanics:collect_buffs'},
    {'id': 'character:xiao.c4', 'name': C4_NAME, 'phase': 'buffs',
     'condition': '四命，魈的生命值低于 50% 时',
     'effect': '魈自身的防御力提高 100%',
     'implementation': 'gi_simulator.skills.xiao.mechanics:collect_buffs'},
    {'id': 'character:xiao.c6', 'name': C6_NAME, 'phase': 'after_hit / battle adapter',
     'condition': '六命，靖妖傩舞状态下低/高空下落攻击命中至少 2 个敌人（由 XiaoInputs.plunge_targets 显式声明，单目标战斗默认 1）',
     'effect': '风轮两立立刻获得 1 次可使用次数，并在接下来 1 秒（按帧战斗 72 帧）内施放风轮两立无视冷却与充能消耗',
     'implementation': 'gi_simulator.skills.xiao.mechanics:after_hit'},
)
