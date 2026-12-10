"""恰斯卡：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import CHASCA

CHARACTER_ID = CHASCA.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(CHASCA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),  # ×2
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),  # ×3
    'aimed_shot': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param6', 'anemo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'resonance': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill', nightsoul=True),
    # 多重瞄准点按：倍率来自战技，伤害视为普通攻击伤害。
    'multitarget_tap': DamageComponent('combat2', 'param2', 'anemo', 'attack', 'normal', nightsoul=True),
    # 追影弹 / 焕光追影弹：倍率来自战技，伤害视为重击伤害；焕光追影弹的元素按装填结果改写。
    'shadowhunt_shell': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'charged', nightsoul=True),
    'shining_shell': DamageComponent('combat2', 'param4', 'anemo', 'attack', 'charged', nightsoul=True),
    # 突破四流焰追影弹：相当于追影弹 / 焕光追影弹的 150%，视为重击伤害。
    'burning_shell': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'charged', ratio=1.5, nightsoul=True),
    'burning_shining_shell': DamageComponent('combat2', 'param4', 'anemo', 'attack', 'charged', ratio=1.5, nightsoul=True),
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst', nightsoul=True),
    'soulseeker_shell': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst', nightsoul=True),
    'radiant_shell': DamageComponent('combat3', 'param3', 'anemo', 'attack', 'burst', nightsoul=True),
    # 二命 / 四命：攻击力 400% 的对应元素范围伤害，视为重击伤害（元素按触发的子弹改写）。
    'c2_blast': DamageComponent(None, None, 'anemo', 'attack', 'charged', fixed_multiplier=400,
                                name='枪口，灼烧的轻烟', nightsoul=True),
    'c4_blast': DamageComponent(None, None, 'anemo', 'attack', 'charged', fixed_multiplier=400,
                                name='星火，瞬息的击发', nightsoul=True),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'nightsoul_max': ('combat2', 'param5'),
    'skill_cooldown': ('combat2', 'param6'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '灵缰追影'
BURST_NAME = '索魂命袭'
A1_NAME = '子弹的戏法'
A4_NAME = '掩护的心意'
TALENT_NAMES = {'combat1': '迷羽流击', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '弹匣，躁动的轮盘'
C2_NAME = '枪口，灼烧的轻烟'
C4_NAME = '星火，瞬息的击发'
C6_NAME = '相决，斗争的荣光'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
BLESSING_NAME = '夜魂加持·恰斯卡'
TAP_NAME = '多重瞄准点按'
SHELL_NAME = '追影弹'
SHINING_NAME = '焕光追影弹'
BURNING_NAME = '流焰追影弹'
GALE_NAME = '裂风索魂弹'
SOULSEEKER_NAME = '索魂弹'
RADIANT_NAME = '溢光索魂弹'
CONVERSION_NAME = '附灵转化'
SPIRIT_NAME = '焕影之灵'
C6_STATUS_NAME = '命袭'
TERMS = {BLESSING_NAME: ('talents', 'combat2'), SHELL_NAME: ('talents', 'combat2'), SHINING_NAME: ('talents', 'combat2'),
         BURNING_NAME: ('talents', 'passive2'), GALE_NAME: ('talents', 'combat3'), SOULSEEKER_NAME: ('talents', 'combat3'),
         RADIANT_NAME: ('talents', 'combat3'), CONVERSION_NAME: ('talents', 'passive1'), SPIRIT_NAME: ('talents', 'passive1'),
         C6_STATUS_NAME: ('constellations', 'c6')}

CONVERTIBLE = ('pyro', 'hydro', 'cryo', 'electro')  # 火、水、冰、雷元素角色可使子弹发生元素转化
MAGAZINE = 6
SKILL_NIGHTSOUL = 80
# 突破一：按符合条件的不同元素数量（1/2/3 种）的附灵转化几率与焕影之灵增伤（gcsim 几率取 0.333 / 0.667 / 1）。
A1_CHANCE = (0, .333, .667, 1)
A1_BONUS = (0, 15, 35, 65)
A1_MAX_STACKS = 3
A4_RATIO = 150
C1_CHANCE = .333
C2_MULTIPLIER = 400
C4_MULTIPLIER = 400
C4_ENERGY = 1.5
C6_DURATION = 3
C6_CRIT_DAMAGE = 120

# 按帧战斗（gcsim）：施放灵缰追影时进入夜魂加持（80 点），此后每 6 帧消耗 0.8 点；加持中冲刺额外消耗 13.3 点；
# 夜魂值不足 0.001 点时加持结束，战技在结束时进入 6.5 秒冷却，26 帧内可以下落攻击。
DRAIN_INTERVAL = 6
DRAIN_PER_TICK = .8
DASH_NIGHTSOUL = 13.3
EXIT_EPSILON = .001
PLUNGE_WINDOW = 26
# 多重瞄准长按：前摇 11 帧（上一动作为普攻、重击、战技或爆发时没有），按装填数量的累计蓄力帧；装填完成时发射，
# 各弹在其后 4/7/10/… 帧命中。六命改为 C6_LOAD，「命袭」状态下立即完成蓄力（C6_INSTANT_LOAD）。
AIM_WINDUP = 11
LOAD_FRAMES = (21, 38, 56, 70, 91, 108)
C6_LOAD_FRAMES = (14, 28, 42, 55, 69, 83)
C6_INSTANT_LOAD_FRAMES = (1, 2, 2, 3, 3, 4)
FIRE_OFFSETS = (4, 7, 10, 13, 16, 19)
AIM_RECOVERY = {'charged': 18, 'burst': 14, 'dash': 0}  # 发射后到下一动作；其余 19 帧
AIM_RECOVERY_DEFAULT = 19
AIM_CHARGE_GRACE = 10   # 夜魂加持在蓄力中结束时，再蓄力 10 帧后发射已装填的子弹
AIM_FALL_DELAY = 29     # 蓄力中结束加持：下坠前另需 29 帧
# 加持结束后下坠落地到各动作的帧数（gcsim skillCancelFrames，以加持结束为起点）。
FALL_FRAMES = {'normal': 38, 'charged': 38, 'low_plunge': 2, 'burst': 39, 'walk': 38, 'swap': 37}
FALL_FRAMES_DEFAULT = 40
TAP_WINDUP = 7           # 多重瞄准点按：上一动作不是普攻时命中延后 7 帧（不影响后续动作帧）
NORMAL_WINDUP = 5        # 普通形态普攻：上一动作不是普攻 / 重击时前摇 5 帧
PARTICLE_COUNT = 5       # 每次夜魂加持首个命中的追影弹产 5 个风元素微粒
A4_DELAY = 60
C2_DELAY = 1


MECHANISMS = (
    {'id': 'character:chasca.blessing', 'name': BLESSING_NAME, 'phase': 'action / battle',
     'condition': '施放灵缰追影', 'effect': '造成共鸣伤害，获得 80 点夜魂值进入夜魂加持（持续消耗；冲刺额外消耗）；普通攻击转为'
     '多重瞄准点按，重击转为多重瞄准长按；夜魂值耗尽或再次施放时结束，战技进入冷却；加持期间不能切换角色',
     'implementation': 'gi_simulator.skills.chasca.mechanics:enter_blessing'},
    {'id': 'character:chasca.tap', 'name': TAP_NAME, 'phase': 'action',
     'condition': '夜魂加持期间普通攻击', 'effect': '风元素伤害，视为普通攻击伤害（倍率来自战技）',
     'implementation': 'gi_simulator.skills.chasca.mechanics:build_effects'},
    {'id': 'character:chasca.magazine', 'name': '追影弹装填', 'phase': 'action / battle',
     'condition': '夜魂加持期间重击（装填 1～6 枚）', 'effect': '第四、五、六枚按队伍中火、水、冰、雷元素角色转化为焕光追影弹'
     '（每名角色一枚，随机分配）；后装填的先发射；追影弹与焕光追影弹视为重击伤害',
     'implementation': 'gi_simulator.skills.chasca.mechanics:load_magazine'},
    {'id': 'character:chasca.particles', 'name': '灵缰追影产球', 'phase': 'battle',
     'condition': '每次夜魂加持中首个命中的追影弹 / 焕光追影弹', 'effect': '产生 5 个风元素微粒',
     'implementation': 'gi_simulator.skills.chasca.battle:battle_adapter'},
    {'id': 'character:chasca.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '裂风索魂弹的风元素范围伤害，随后六枚索魂弹；队伍中每名火、水、冰、雷元素角色'
     '使两枚转化为对应元素的溢光索魂弹（顺序随机）',
     'implementation': 'gi_simulator.skills.chasca.mechanics:burst_elements'},
    {'id': 'character:chasca.a1', 'name': A1_NAME, 'phase': 'action / before_hit',
     'condition': '突破一，队伍中有 1/2/3 种可转化元素',
     'effect': '33.3%/66.7%/100% 几率使第三枚追影弹转化（附灵转化）；焕光追影弹伤害提升 15%/35%/65%',
     'implementation': 'gi_simulator.skills.chasca.mechanics:spirit_bonus'},
    {'id': 'character:chasca.a4', 'name': A4_NAME, 'phase': 'on_event / battle',
     'condition': '突破四，队伍触发夜魂迸发', 'effect': '60 帧后发射流焰追影弹：追影弹 150% 的风元素伤害；队伍有可转化元素时'
     '随机转化为其中一种，改为焕光追影弹 150% 的对应元素伤害；视为重击伤害',
     'implementation': 'gi_simulator.skills.chasca.mechanics:burning_shell'},
    {'id': 'character:chasca.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命，突破一', 'effect': '附灵转化几率提高 33.3%（至多 100%）；触发时第二枚追影弹也会转化',
     'implementation': 'gi_simulator.skills.chasca.mechanics:load_magazine'},
    {'id': 'character:chasca.c2', 'name': C2_NAME, 'phase': 'before_hit / after_hit',
     'condition': '二命（焕影之灵一层需要突破一）', 'effect': '额外获得一层焕影之灵（至多 3 层）；每次多重瞄准首个命中的焕光追影弹追加攻击力 400% '
     '的对应元素范围伤害（重击伤害）',
     'implementation': 'gi_simulator.skills.chasca.mechanics:after_hit'},
    {'id': 'character:chasca.c4', 'name': C4_NAME, 'phase': 'after_hit',
     'condition': '四命，溢光索魂弹命中', 'effect': '每次命中恢复 1.5 点元素能量；每次施放首个命中追加攻击力 400% 的对应元素'
     '范围伤害（重击伤害）',
     'implementation': 'gi_simulator.skills.chasca.mechanics:after_hit'},
    {'id': 'character:chasca.c6', 'name': C6_NAME, 'phase': 'battle / before_hit',
     'condition': '六命，突破一', 'effect': '多重瞄准蓄力时间缩短；装填转化后的子弹时获得 3 秒「命袭」（3 秒一次），下一次'
     '多重瞄准立即完成蓄力（须装填 6 枚），本次追影弹与焕光追影弹的暴击伤害提升 120%',
     'implementation': 'gi_simulator.skills.chasca.mechanics:c6_buff'},
    {'id': 'character:chasca.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.chasca.definition:talent_level'},
)
