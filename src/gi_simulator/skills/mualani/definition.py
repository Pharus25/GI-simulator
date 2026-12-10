"""玛拉妮：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import MUALANI

CHARACTER_ID = MUALANI.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(MUALANI, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'hydro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'hydro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'hydro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'hydro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'hydro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'hydro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'hydro', 'attack', 'plunge'),
    # 鲨鲨撕咬：倍率来自战技，伤害视为普通攻击伤害。
    'shark_bite': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'normal', nightsoul=True),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst', nightsoul=True),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'momentum_bonus': ('combat2', 'param2'),
    'surging_bonus': ('combat2', 'param3'),
    'bite_cooldown': ('combat2', 'param4'),
    'nightsoul_max': ('combat2', 'param5'),
    'skill_cooldown': ('combat2', 'param6'),
    'burst_cooldown': ('combat3', 'param2'),
    'burst_energy': ('combat3', 'param3'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '踏鲨破浪'
BURST_NAME = '爆瀑飞弹'
A1_NAME = '耐热型淡水豚豚'
A4_NAME = '纳塔最好的向导'
TALENT_NAMES = {'combat1': '降温处理', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '悠闲的「梅兹特利」…'
C2_NAME = '全力以赴玛拉妮！'
C4_NAME = '鲨鲨主食是豚豚。'
C6_NAME = '「流泉之众」的精神'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
BITE_NAME = '鲨鲨撕咬'
SURGING_NAME = '巨浪鲨鲨撕咬'
MOMENTUM_NAME = '浪势充能'
PUFFER_NAME = '豚豚球'
A4_STACK_NAME = '逐浪心得'
TERMS = {BITE_NAME: ('talents', 'combat2'), SURGING_NAME: ('talents', 'combat2'), MOMENTUM_NAME: ('talents', 'combat2'),
         PUFFER_NAME: ('talents', 'passive1'), A4_STACK_NAME: ('talents', 'passive2')}

SKILL_NIGHTSOUL = 60
MOMENTUM_MAX = 3
MOMENTUM_ICD = .7        # 同一敌人每 0.7 秒至多提供 1 层浪势充能
A1_NIGHTSOUL = 20
A1_LIMIT = 2             # 一次夜魂加持至多产生 2 个豚豚球
A4_MAX = 3
A4_DURATION = 20
A4_BONUS = 15            # 每层：生命值上限的 15%
C1_BONUS = 66            # 生命值上限的 66%
C2_MOMENTUM = 2
C2_NIGHTSOUL = 12
C2_WINDOW = 2
C4_ENERGY = 8
C4_BONUS = 75

# 按帧战斗（gcsim）：战技施放后第 2 帧进入夜魂加持，第 8 帧起每 6 帧消耗 1 点夜魂值；加持期间冲刺消耗 10 点，
# 跳跃消耗 2 点（冲刺后跳跃改为 14 点）。冲刺 / 跳跃状态中接触敌人获得浪势充能（动作开始后下一帧起判定，
# 动画结束或下一动作开始后停止）。拾取豚豚球在命中后第 20 帧；二命额外的 12 点夜魂值在其后 2 秒内每 10 帧 1 点。
# 夜魂加持结束时战技进入 6 秒冷却，鲨鲨撕咬冷却重置。首次鲨鲨撕咬命中产 4 或 5 个（各 50%）水元素微粒。
ENTER_DELAY = 2
DRAIN_START = 6
DRAIN_INTERVAL = 6
DRAIN_PER_TICK = 1
DASH_NIGHTSOUL = 10
JUMP_NIGHTSOUL = 2
DASH_JUMP_NIGHTSOUL = 14
PUFFER_DELAY = 20
# 爆瀑飞弹：第 108 帧生成导弹并锁定面板（timings.json 的 periodic_snapshot_frame），飞行 70 帧后命中（gcsim 默认 travel）。
MISSILE_FRAME = 178
C2_TICK = 10
PARTICLE_COUNTS = (4, 5)


MECHANISMS = (
    {'id': 'character:mualani.blessing', 'name': '夜魂加持·玛拉妮', 'phase': 'action / battle',
     'condition': '施放踏鲨破浪', 'effect': '获得 60 点夜魂值进入夜魂加持；普通攻击转为鲨鲨撕咬，冲刺与跳跃转为冲浪动作；'
     '夜魂值耗尽、再次施放或退场时结束，战技进入冷却',
     'implementation': 'gi_simulator.skills.mualani.mechanics:enter_blessing'},
    {'id': 'character:mualani.momentum', 'name': MOMENTUM_NAME, 'phase': 'battle',
     'condition': '夜魂加持期间处于冲浪冲刺 / 跳跃状态并接触敌人（同一敌人 0.7 秒一次）',
     'effect': '获得 1 层浪势充能，至多 3 层',
     'implementation': 'gi_simulator.skills.mualani.mechanics:gain_momentum'},
    {'id': 'character:mualani.bite', 'name': BITE_NAME, 'phase': 'action',
     'condition': '夜魂加持期间普通攻击（1.8 秒冷却）',
     'effect': '基于生命值上限的水元素普通攻击伤害，按浪势充能层数提高；3 层时为巨浪鲨鲨撕咬并清除充能',
     'implementation': 'gi_simulator.skills.mualani.mechanics:bite_multiplier'},
    {'id': 'character:mualani.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '基于生命值上限的水元素爆发伤害',
     'implementation': 'gi_simulator.skills.mualani.mechanics:burst_multiplier'},
    {'id': 'character:mualani.a1', 'name': A1_NAME, 'phase': 'after_hit / expiry',
     'condition': '突破一，巨浪鲨鲨撕咬命中（一次夜魂加持至多 2 次）', 'effect': '产生豚豚球，拾取时恢复 20 点夜魂值',
     'implementation': 'gi_simulator.skills.mualani.mechanics:pick_puffer'},
    {'id': 'character:mualani.a4', 'name': A4_NAME, 'phase': 'on_event / action',
     'condition': '突破四，队伍触发夜魂迸发', 'effect': '获得 1 层逐浪心得（20 秒，至多 3 层）；施放爆瀑飞弹时清除，'
     '每层提高生命值上限 15% 的伤害',
     'implementation': 'gi_simulator.skills.mualani.mechanics:on_event'},
    {'id': 'character:mualani.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命，进入夜魂加持后的第一次巨浪鲨鲨撕咬（六命：每次）', 'effect': '伤害提高生命值上限的 66%',
     'implementation': 'gi_simulator.skills.mualani.mechanics:bite_multiplier'},
    {'id': 'character:mualani.c2', 'name': C2_NAME, 'phase': 'action / expiry',
     'condition': '二命', 'effect': '进入夜魂加持时获得 2 层浪势充能；拾取豚豚球获得 1 层；第二个豚豚球后 2 秒内额外恢复 12 点夜魂值',
     'implementation': 'gi_simulator.skills.mualani.mechanics:pick_puffer'},
    {'id': 'character:mualani.c4', 'name': C4_NAME, 'phase': 'expiry / buffs',
     'condition': '四命', 'effect': '拾取豚豚球恢复 8 点元素能量；爆瀑飞弹伤害提升 75%',
     'implementation': 'gi_simulator.skills.mualani.mechanics:collect_buffs'},
    {'id': 'character:mualani.expire', 'name': '玛拉妮状态到期', 'phase': 'expiry',
     'condition': '豚豚球拾取延迟或逐浪心得结束', 'effect': '拾取豚豚球 / 清除逐浪心得',
     'implementation': 'gi_simulator.skills.mualani.mechanics:expire_mualani'},
    {'id': 'character:mualani.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.mualani.definition:talent_level'},
)
