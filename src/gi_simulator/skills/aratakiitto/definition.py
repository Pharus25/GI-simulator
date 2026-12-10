"""荒泷一斗：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import ARATAKIITTO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = ARATAKIITTO.character_id
ENERGY_MAX = 70

DEFINITION = CharacterDefinition.for_character(ARATAKIITTO, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'saichimonji_slash': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'kesagiri_combo_slash': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'kesagiri_final_slash': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'geo', 'attack', 'skill'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'stacks_duration': ('combat1', 'param12'),
    'skill_hp_ratio': ('combat2', 'param2'),
    'skill_duration': ('combat2', 'param3'),
    'skill_hit_stack_icd': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_attack_speed': ('combat3', 'param1'),
    'burst_def_to_atk': ('combat3', 'param2'),
    'burst_res_reduction': ('combat3', 'param3'),
    'burst_duration': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

NORMAL_NAME = '喧哗屋传说'
SKILL_NAME = '魔杀绝技·赤牛发破！'
BURST_NAME = '最恶鬼王·一斗轰临！！'
A1_NAME = '荒泷第一'
A4_NAME = '赤鬼之血'
TALENT_NAMES = {
    'combat1': NORMAL_NAME,
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}

C1_NAME = '倘若不知，我讲你听'
C2_NAME = '纠集众人，斗倒御岳'
C4_NAME = '奉行牢狱，茶饭之所'
C6_NAME = '在下荒泷一斗是也'
CONSTELLATION_NAMES = {
    'c1': C1_NAME,
    'c2': C2_NAME,
    'c4': C4_NAME,
    'c6': C6_NAME,
}

STACK_TERM = '乱神之怪力'
KESAGIRI_TERM = '荒泷逆袈裟'
SAICHI_TERM = '左一文字斩'
USHI_TERM = '阿丑'
ONI_KING_TERM = '怒目鬼王'
TERMS = {
    STACK_TERM: ('talents', 'combat1'),
    KESAGIRI_TERM: ('talents', 'combat1'),
    SAICHI_TERM: ('talents', 'combat1'),
    USHI_TERM: ('talents', 'combat2'),
    ONI_KING_TERM: ('talents', 'combat3'),
}

# 描述与上游常量；validation.py 核对。
MAX_STACKS = 5
STACKS_DURATION = 60.0
USHI_DURATION = 6.0
USHI_HIT_ICD = 2.0
SKILL_COOLDOWN = 10.0
BURST_ATTACK_SPEED = 0.10
BURST_RES_REDUCTION = 20.0
BURST_DURATION = 11.0
BURST_COOLDOWN = 18.0
A1_STEP_SPEED = 0.10
A1_MAX_STACKS = 3
A4_DEF_RATIO = 0.35
C1_INITIAL_STACKS = 2
C1_DELAY = 1.0
C1_INTERVAL = 0.5
C1_TICK_COUNT = 3
C2_CD_PER_GEO = 1.5
C2_ENERGY_PER_GEO = 6.0
C2_MAX_GEO = 3
C4_ATK_BONUS = 20.0
C4_DEF_BONUS = 20.0
C4_DURATION = 10.0
C6_CRIT_DAMAGE = 70.0
C6_PRESERVE_CHANCE = 0.5

# 按帧战斗（gcsim）：
# - 战技第 14 帧出手并锁定面板与进入 10 秒（600 帧）冷却，默认飞行 4 帧后于第 18 帧命中（可通过 skill[travel=N] 调整），
#   命中时提供 1 层乱神之怪力、50% 几率产 3 / 4 个岩元素微粒（0.2 秒产球冷却），并召唤持续 6 秒（360 帧）的阿丑；
#   阿丑离开（持续时间结束或被新阿丑顶替）时提供 1 层乱神之怪力；可通过 skill[ushihit=0..3] 模拟阿丑受击每 2 秒产层。
# - 爆发第 1 帧消耗 70 能量，第 0 帧进入 18 秒（1080 帧）冷却并按当前防御力锁定攻击力加成，持续 795 帧（660 + 90 + 45），
#   退场时提前解除；支持 burst[prestack=1] 模拟 N1 接爆发的预叠 1 层技巧。
# - 一命：爆发施放后第 75 帧获得 2 层，随后于 +60/+90/+120 帧（第 135/165/195 帧）各获得 1 层。
# - 二命：爆发施放后第 9 帧恢复 6 × 岩角色数（上限 3）点能量并减少 90 × 岩角色数 帧爆发冷却。
# - 重击：第 0 帧锁定面板（含突破四防御转附加基础伤害），按当前层数与六命 50% 不消耗结果在左一文字斩、荒泷逆袈裟连斩（左/右）与
#   终结一击之间切换；根据上一动作的动画状态减去前摇（windup），并按突破一连续斩击攻速缩短衔接帧。
# - 下落攻击：碰撞伤害固定在低空下落命中前 6 帧（第 31 帧），支持 low_plunge[collision=1] / high_plunge[collision=1]。
SKILL_RELEASE_FRAME = 14
DEFAULT_SKILL_TRAVEL = 4
SKILL_PARTICLE_MIN = 3
SKILL_PARTICLE_MAX = 4
SKILL_PARTICLE_BONUS_CHANCE = 0.5
SKILL_PARTICLE_ICD_FRAMES = 12
USHI_DURATION_FRAMES = int(USHI_DURATION * 60)
USHI_HIT_ICD_FRAMES = int(USHI_HIT_ICD * 60)
MAX_USHI_HITS = 3
BURST_DURATION_FRAMES = int(BURST_DURATION * 60) + 90 + 45
C1_INITIAL_DELAY_FRAMES = 75
C1_TICK_OFFSETS = (60, 90, 120)
C2_DELAY_FRAMES = 9
C2_CD_FRAMES_PER_GEO = int(C2_CD_PER_GEO * 60)

NORMAL_0_STACK_DURATIONS = {1: 41.0, 2: 51.0, 3: 57.0, 4: 83.0}
NORMAL_0_STACK_CHARGED = {1: 41.0, 2: 51.0, 3: 57.0, 4: 83.0}

CHARGE_HITMARKS = {'saichi': 89, 'left': 51, 'right': 24, 'final': 71}
CHARGE_DURATIONS = {'saichi': 131, 'left': 104, 'right': 77, 'final': 109}
CHARGE_TRANSITIONS = {
    'saichi': {'normal': 131, 'charged': 131, 'skill': 131, 'burst': 131, 'dash': 89, 'jump': 89, 'swap': 130, 'walk': 131},
    'left': {'normal': 104, 'charged': 57, 'skill': 51, 'burst': 51, 'dash': 51, 'jump': 51, 'swap': 51, 'walk': 104},
    'right': {'normal': 77, 'charged': 29, 'skill': 24, 'burst': 24, 'dash': 24, 'jump': 24, 'swap': 24, 'walk': 77},
    'final': {'normal': 109, 'charged': 109, 'skill': 76, 'burst': 76, 'dash': 71, 'jump': 71, 'swap': 76, 'walk': 109},
}
CHARGE_TO_FINAL_FRAMES = {'left': 60, 'right': 32}

SKILL_PARAMS = frozenset(('travel', 'ushihit'))
BURST_PARAMS = frozenset(('prestack',))

MECHANISMS = (
    {'id': 'character:aratakiitto.normal_stacks', 'name': f'{NORMAL_NAME} · {STACK_TERM}', 'phase': 'after_hit / battle adapter',
     'condition': '普通攻击第二段、第四段命中敌人，或怒目鬼王期间第一段、第三段命中敌人；施放战技或冲刺后不重置普攻连击段数',
     'effect': '第二段提供 1 层、第四段提供 2 层，怒目鬼王期间第一段与第三段各提供 1 层乱神之怪力（至多 5 层，持续 60 秒并刷新）',
     'implementation': 'gi_simulator.skills.aratakiitto.mechanics:after_hit'},
    {'id': 'character:aratakiitto.charged_attack', 'name': f'{NORMAL_NAME} · {KESAGIRI_TERM} / {SAICHI_TERM}', 'phase': 'action / battle adapter',
     'condition': '施放重击；拥有乱神之怪力时施展荒泷逆袈裟，否则施展左一文字斩',
     'effect': '每次荒泷逆袈裟消耗 1 层乱神之怪力（消耗最后一层时打出荒泷逆袈裟终结伤害，其余打出连斩伤害）；按帧战斗在第 0 帧锁面板并按上一动作减去前摇',
     'implementation': 'gi_simulator.skills.aratakiitto.mechanics:build_effects'},
    {'id': 'character:aratakiitto.skill', 'name': SKILL_NAME, 'phase': 'action / after_hit / battle adapter',
     'condition': '施放元素战技（点按或长按；支持 skill[travel,ushihit] 参数）',
     'effect': '第 14 帧锁定面板并进入 10 秒冷却，默认第 18 帧造成 1U 岩元素战技伤害（钝击），命中时提供 1 层乱神之怪力并产 3～4 个岩元素微粒；'
               '召唤持续 6 秒的阿丑，离开时（到期或被新阿丑顶替）再提供 1 层乱神之怪力；嘲讽与受击耐久度不模拟（ushihit 参数可按 2 秒间隔模拟受击产层）',
     'implementation': 'gi_simulator.skills.aratakiitto.mechanics:build_effects'},
    {'id': 'character:aratakiitto.burst', 'name': BURST_NAME, 'phase': 'action / buffs / battle adapter',
     'condition': '施放元素爆发（70 能量、18 秒冷却；支持 burst[prestack=1] 模拟 N1 接爆发预叠层）',
     'effect': '进入怒目鬼王状态（上游 11 秒，按帧战斗 795 帧，退场解除）：普攻、重击、下落攻击转为无法被附魔覆盖的岩元素伤害，'
               '普通攻击攻速提高 10%（gcsim 只在普通攻击状态中生效：爆发、战技后的首段普攻不加速，接在普攻之后的第一刀逆袈裟加速），按施放瞬间防御力锁定攻击力加成（10 级 103.68% / 13 级 122.4%），普攻第一、三段命中各提供 1 层乱神之怪力；自身全抗性降低 20% 不模拟',
     'implementation': 'gi_simulator.skills.aratakiitto.mechanics:build_effects'},
    {'id': 'character:aratakiitto.a1', 'name': A1_NAME, 'phase': 'action / battle adapter',
     'condition': '突破一，连续施展荒泷逆袈裟',
     'effect': '每次逆袈裟连斩使接下来的斩击攻速提高 10%，至多 30%，连续施展结束时清除（gcsim 只在重击状态中生效，'
               '逆袈裟之后的第一段普攻也加速）；抗打断提升不模拟',
     'implementation': 'gi_simulator.skills.aratakiitto.battle:battle_adapter'},
    {'id': 'character:aratakiitto.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '突破四，荒泷逆袈裟（连斩与终结一击，不含左一文字斩）命中时',
     'effect': '伤害提高等同于荒泷一斗防御力 35% 的附加基础伤害（按帧战斗读取重击第 0 帧锁定的防御力）',
     'implementation': 'gi_simulator.skills.aratakiitto.mechanics:before_hit'},
    {'id': 'character:aratakiitto.c1', 'name': C1_NAME, 'phase': 'action / battle adapter',
     'condition': '一命，施放最恶鬼王·一斗轰临！！后',
     'effect': '获得 2 层乱神之怪力，1 秒后每 0.5 秒再获得 1 层，共 3 次（按帧战斗于爆发后第 75、135、165、195 帧结算）',
     'implementation': 'gi_simulator.skills.aratakiitto.battle:battle_adapter'},
    {'id': 'character:aratakiitto.c2', 'name': C2_NAME, 'phase': 'action / battle adapter',
     'condition': '二命，施放最恶鬼王·一斗轰临！！后按队伍中岩元素角色数（含自身，至多 3 名）',
     'effect': '每名岩角色使元素爆发冷却减少 1.5 秒、为荒泷一斗恢复 6 点元素能量（至多减 4.5 秒、回 18 能量；按帧战斗于第 9 帧结算）',
     'implementation': 'gi_simulator.skills.aratakiitto.battle:battle_adapter'},
    {'id': 'character:aratakiitto.c4', 'name': C4_NAME, 'phase': 'state / battle adapter',
     'condition': '四命，怒目鬼王状态结束时（自然到期或退场，每次爆发至多触发一次）',
     'effect': '队伍中所有角色防御力提升 20%、攻击力提升 20%，持续 10 秒',
     'implementation': 'gi_simulator.skills.aratakiitto.mechanics:c4_effects'},
    {'id': 'character:aratakiitto.c6', 'name': C6_NAME, 'phase': 'buffs / action / battle adapter',
     'condition': '六命，重击常驻暴击伤害提高；施展荒泷逆袈裟时 50% 几率触发不消耗层数',
     'effect': '重击暴击伤害提高 70%；施展荒泷逆袈裟时有 50% 几率不消耗乱神之怪力（仅剩 1 层且触发时仍打出连斩而非终结一击；显式接口通过 AratakiittoInputs.c6_preserve_stack 控制）',
     'implementation': 'gi_simulator.skills.aratakiitto.mechanics:collect_buffs'},
)
