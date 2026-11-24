"""达达利亚：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import TARTAGLIA

CHARACTER_ID = TARTAGLIA.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(TARTAGLIA, {
    # 远程状态（断雨）：普攻与非满蓄力瞄准射击为物理伤害。
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_6': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param8', 'hydro', 'attack', 'charged'),
    # 断流·闪：倍率来自普攻天赋，视为普通攻击伤害（三段）。
    'riptide_flash': DamageComponent('combat1', 'param9', 'hydro', 'attack', 'normal'),
    'plunge_collision': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param13', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'hydro', 'attack', 'skill'),
    # 近战状态（魔王武装·狂澜）：普攻与重击倍率来自战技，仍为普通攻击 / 重击伤害。
    'melee_normal_attack_1': DamageComponent('combat2', 'param2', 'hydro', 'attack', 'normal'),
    'melee_normal_attack_2': DamageComponent('combat2', 'param3', 'hydro', 'attack', 'normal'),
    'melee_normal_attack_3': DamageComponent('combat2', 'param4', 'hydro', 'attack', 'normal'),
    'melee_normal_attack_4': DamageComponent('combat2', 'param5', 'hydro', 'attack', 'normal'),
    'melee_normal_attack_5': DamageComponent('combat2', 'param6', 'hydro', 'attack', 'normal'),
    'melee_normal_attack_6_hit_1': DamageComponent('combat2', 'param7', 'hydro', 'attack', 'normal'),
    'melee_normal_attack_6_hit_2': DamageComponent('combat2', 'param8', 'hydro', 'attack', 'normal'),
    'melee_charged_attack_hit_1': DamageComponent('combat2', 'param9', 'hydro', 'attack', 'charged'),
    'melee_charged_attack_hit_2': DamageComponent('combat2', 'param10', 'hydro', 'attack', 'charged'),
    'riptide_slash': DamageComponent('combat2', 'param11', 'hydro', 'attack', 'skill'),
    'burst_melee': DamageComponent('combat3', 'param1', 'hydro', 'attack', 'burst'),
    'riptide_blast': DamageComponent('combat3', 'param2', 'hydro', 'attack', 'burst'),
    'burst': DamageComponent('combat3', 'param3', 'hydro', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'riptide_burst': ('combat1', 'param10'),
    'riptide_duration': ('combat1', 'param14'),
    'melee_charged_stamina': ('combat2', 'param12'),
    'melee_duration': ('combat2', 'param13'),
    'skill_cooldown_min': ('combat2', 'param14'),
    'skill_cooldown_max': ('combat2', 'param15'),
    'skill_cooldown_timeout': ('combat2', 'param16'),
    'burst_refund': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '魔王武装·狂澜'
BURST_NAME = '极恶技·尽灭闪'
A1_NAME = '永无谢幕'
A4_NAME = '水形剑'
PASSIVE_NAME = '诸武精通'
TALENT_NAMES = {'combat1': '断雨', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': PASSIVE_NAME}
C1_NAME = '魔王武装·遏浪'
C2_NAME = '魔王武装·暗流'
C4_NAME = '深渊之灾·凝水盛放'
C6_NAME = '极恶技·天使灭尽'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
RIPTIDE_NAME = '断流'
FLASH_NAME = '断流·闪'
SLASH_NAME = '断流·斩'
BLAST_NAME = '断流·爆'
RANGED_BURST_NAME = '魔弹一闪'
MELEE_BURST_NAME = '尽灭水光'
TERMS = {RIPTIDE_NAME: ('talents', 'combat1'), FLASH_NAME: ('talents', 'combat1'), SLASH_NAME: ('talents', 'combat2'),
         BLAST_NAME: ('talents', 'combat3'), RANGED_BURST_NAME: ('talents', 'combat3'),
         MELEE_BURST_NAME: ('talents', 'combat3')}

FLASH_HITS = 3
FLASH_ICD = .7
SLASH_ICD = 1.5
A1_EXTENSION = 8
PASSIVE_NORMAL_LEVEL = 1
C1_COOLDOWN_REDUCTION = 20
C4_INTERVAL = 4

# 按帧战斗（gcsim）：断流·闪 / 斩 / 爆在触发命中后 1 帧命中；断流·闪 / 斩每次命中产 1 个水元素微粒（3 秒一次）。
# 四命按 gcsim 每 3.9 秒（234 帧）一次，从敌人新获得断流时开始计时。近战状态的冷却按 gcsim 的分段表：
# 持续 <2 秒 7 秒，<4 秒 8 秒，<5 秒 9 秒，<8 秒 5 秒 + 持续时间，<30 秒 6 秒 + 持续时间，持续满 30 秒 45 秒。
RIPTIDE_HIT_DELAY = 1
PARTICLE_GATE_FRAMES = 180
C4_FRAMES = 234
# 远程状态的魔弹一闪在施放后第 4 帧返还元素能量（第 3 帧扣除），见 battle_timings 的 effect_frame。
COOLDOWN_TABLE = ((120, 420, 0), (240, 480, 0), (300, 540, 0), (480, 300, 1), (1800, 360, 1))
TIMEOUT_COOLDOWN_FRAMES = 2700


MECHANISMS = (
    {'id': 'character:tartaglia.melee', 'name': SKILL_NAME, 'phase': 'action / battle',
     'condition': '远程状态施放元素战技', 'effect': '造成水元素伤害并进入近战状态 30 秒：普攻与重击转为水元素斩击（倍率来自战技）；'
     '再次施放、30 秒到期或退场时回到远程状态，战技按近战持续时间进入冷却',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:enter_melee'},
    {'id': 'character:tartaglia.riptide', 'name': RIPTIDE_NAME, 'phase': 'after_hit',
     'condition': '满蓄力瞄准射击（或近战状态下的瞄准射击）、魔弹一闪命中；突破四：近战普攻 / 重击暴击',
     'effect': '对敌人施加断流 10 秒（突破一 18 秒），重复施加刷新持续时间',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:apply_riptide'},
    {'id': 'character:tartaglia.flash', 'name': FLASH_NAME, 'phase': 'after_hit',
     'condition': '满蓄力瞄准射击命中处于断流的敌人（0.7 秒一次）', 'effect': '造成三段水元素普通攻击伤害',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:after_hit'},
    {'id': 'character:tartaglia.slash', 'name': SLASH_NAME, 'phase': 'after_hit',
     'condition': '近战状态的攻击命中处于断流的敌人（1.5 秒一次）', 'effect': '造成一次水元素战技伤害',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:after_hit'},
    {'id': 'character:tartaglia.blast', 'name': BLAST_NAME, 'phase': 'after_hit',
     'condition': '尽灭水光命中处于断流的敌人（断流·斩的间隔中不触发，gcsim 同）',
     'effect': '清除断流，造成一次水元素爆发伤害',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:after_hit'},
    {'id': 'character:tartaglia.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '远程状态为魔弹一闪（施加断流，返还 20 点元素能量）；近战状态为尽灭水光（可引发断流·爆）',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:build_effects'},
    {'id': 'character:tartaglia.a1', 'name': A1_NAME, 'phase': 'after_hit',
     'condition': '突破一', 'effect': '断流持续时间延长 8 秒',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:riptide_duration'},
    {'id': 'character:tartaglia.a4', 'name': A4_NAME, 'phase': 'after_hit',
     'condition': '突破四，近战状态的普攻与重击暴击', 'effect': '为命中的敌人施加断流（同一次命中即可引发断流·斩，gcsim 同）',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:after_hit'},
    {'id': 'character:tartaglia.passive', 'name': PASSIVE_NAME, 'phase': 'talent_bonus',
     'condition': '达达利亚在队伍中', 'effect': '队伍中所有角色（含达达利亚）的普通攻击天赋等级 +1',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:normal_level_bonuses'},
    {'id': 'character:tartaglia.c1', 'name': C1_NAME, 'phase': 'battle',
     'condition': '一命', 'effect': '魔王武装·狂澜的冷却时间降低 20%',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:skill_cooldown_frames'},
    {'id': 'character:tartaglia.c4', 'name': C4_NAME, 'phase': 'battle',
     'condition': '四命，敌人处于断流', 'effect': '每 4 秒（gcsim 3.9 秒）近战状态触发断流·斩，否则触发断流·闪；'
     '不受也不影响两者的触发间隔',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:build_effects'},
    {'id': 'character:tartaglia.c6', 'name': C6_NAME, 'phase': 'battle',
     'condition': '六命，近战状态下施放尽灭水光', 'effect': '回到远程状态时清除魔王武装·狂澜的冷却时间',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:exit_melee'},
    {'id': 'character:tartaglia.expire', 'name': '达达利亚状态到期', 'phase': 'expiry',
     'condition': '断流、断流·闪 / 斩间隔或近战状态到期', 'effect': '清除对应状态；近战状态到期时回到远程状态',
     'implementation': 'gi_simulator.skills.tartaglia.mechanics:expire_tartaglia'},
    {'id': 'character:tartaglia.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；普攻受诸武精通提升一级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.tartaglia.definition:talent_level'},
)
