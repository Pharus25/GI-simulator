"""雷泽：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import RAZOR
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = RAZOR.character_id
ENERGY_MAX = 80

TALENT_NAMES = {
    'combat1': '钢脊',
    'combat2': '利爪与苍雷',
    'combat3': '雷牙',
    'passive1': '觉醒',
    'passive2': '饥饿',
}
CONSTELLATION_NAMES = {
    'c1': '狼性',
    'c2': '压制',
    'c3': '兽魂',
    'c4': '撕咬',
    'c5': '利爪',
    'c6': '天狼',
}
TERMS = {
    '雷之印': ('talents', 'combat2'),
    '雷狼': ('talents', 'combat3'),
}

SKILL_NAME = TALENT_NAMES['combat2']
BURST_NAME = TALENT_NAMES['combat3']
A1_NAME = TALENT_NAMES['passive1']
A4_NAME = TALENT_NAMES['passive2']
C1_NAME = CONSTELLATION_NAMES['c1']
C2_NAME = CONSTELLATION_NAMES['c2']
C4_NAME = CONSTELLATION_NAMES['c4']
C6_NAME = CONSTELLATION_NAMES['c6']

# 机制数值常量（本地天赋/命座描述及 gcsim）
MAX_SIGILS = 3
SIGIL_ER_PERCENT = 20.0
SIGIL_ENERGY = 5.0
SIGIL_DURATION = 18.0
SIGIL_DURATION_FRAMES = 1080

A1_SKILL_CD_REDUCTION = 18
A4_ENERGY_THRESHOLD = 0.5
A4_ER_PERCENT = 30.0
# 固有天赋「奔狼」：队伍冲刺体力消耗降低 20%（引擎不模拟体力消耗，仅注释说明）。
A0_SPRINT_STAMINA_REDUCTION = 20

C1_DMG_BONUS = 10.0
C1_DURATION = 8.0
C1_DURATION_FRAMES = 480

C2_CRIT_RATE = 10.0

C4_DEF_REDUCTION = 15.0
C4_DURATION = 7.0
C4_DURATION_FRAMES = 420

C6_MULTIPLIER = 100.0
C6_ICD_SECONDS = 10.0
C6_ICD_FRAMES = 600

# 帧数据、附着与动作参数（gcsim）
# 本地描述「退场时，会依据剩余的持续时间，返还至多10点元素能量」：gcsim onSwapClearBurst() 未实现返还，按本地描述实现；
# 描述未给出换算方式，默认按剩余持续时间占 15 秒的比例线性返还（不受充能效率影响）。
BURST_SWAP_REFUND_MAX = 10.0
BURST_ENERGY_FRAME = 6
BURST_CLEAR_SIGIL_FRAME = 7
BURST_HITMARK = 32
BURST_DURATION_FRAMES = 900
BURST_COOLDOWN_FRAMES = 1200

SKILL_PRESS_CD_FRAMES = 360
SKILL_HOLD_CD_FRAMES = 600
PRESS_PARTICLES = 3
HOLD_PARTICLES = 4
PARTICLE_ICD_FRAMES = 60

WOLF_DELAY_FRAMES = 1
C6_DELAY_FRAMES = 1
PLUNGE_COLLISION_HITMARK = 38  # gcsim: lowPlungeHitmark (44) - 6

NORMAL_ICD_GROUP = 'razor.normal'
BURST_ICD_GROUP = 'razor.burst'
RAZOR_ICD_FRAMES = 150.0
RAZOR_ICD_HITS = 3

SKILL_PARAMS = frozenset(('hold',))

DEFINITION = CharacterDefinition.for_character(
    RAZOR,
    components={
        'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
        'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
        'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
        'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
        'charged_attack_spin': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
        'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
        'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
        'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
        'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
        'skill_press': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
        'skill_hold': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
        'burst_initial': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
        'wolf_companion': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst'),
        'c6_lightning': DamageComponent(
            None,
            None,
            'electro',
            'attack',
            None,
            fixed_multiplier=C6_MULTIPLIER,
            name=f'{C6_NAME}·落雷',
        ),
    },
    talent_upgrades={'combat3': 3, 'combat2': 5},
    extra_parameters={
        'sigil_er_percent': ('combat2', 'param3'),
        'sigil_energy': ('combat2', 'param4'),
        'sigil_duration': ('combat2', 'param5'),
        'skill_press_cooldown': ('combat2', 'param6'),
        'skill_hold_cooldown': ('combat2', 'param7'),
        'burst_atk_speed': ('combat3', 'param3'),
        'burst_electro_res': ('combat3', 'param4'),
        'burst_duration': ('combat3', 'param5'),
        'burst_cooldown': ('combat3', 'param6'),
        'burst_energy': ('combat3', 'param7'),
    },
)

MECHANISMS = (
    {
        'id': 'character:razor.skill_press',
        'name': '利爪与苍雷·点按与雷之印',
        'phase': 'action / battle_adapter',
        'condition': '点按施放元素战技并命中敌人',
        'effect': '造成 1U 雷元素战技伤害并积攒 1 个雷之印（至多 3 个，持续 18 秒并刷新），每个提高 20% 元素充能效率；非雷牙期间产 3 个雷元素微粒',
        'implementation': 'gi_simulator.skills.razor.mechanics:build_effects',
    },
    {
        'id': 'character:razor.skill_hold',
        'name': '利爪与苍雷·长按清除雷之印',
        'phase': 'action / battle_adapter',
        'condition': '长按施放元素战技',
        'effect': '造成 1U 雷元素钝击战技伤害，清除所有雷之印并每个恢复 5 点元素能量；非雷牙期间命中产 4 个雷元素微粒',
        'implementation': 'gi_simulator.skills.razor.mechanics:build_effects',
    },
    {
        'id': 'character:razor.burst',
        'name': '雷牙与雷狼协同攻击',
        'phase': 'action / after_hit / battle_adapter',
        'condition': '施放元素爆发「雷牙」，持续 15 秒（退场立即解除，并按剩余持续时间比例返还至多 10 点能量；换算方式为默认值，gcsim 未实现返还）',
        'effect': '消耗全部雷之印每个恢复 5 点能量，第 32 帧造成 2U 雷元素钝击爆发伤害并唤出雷狼：提高普攻攻速（至多 40%）与 80% 雷抗、禁止重击，普攻命中后 1 帧雷狼协同造成普攻倍率 × 狼魂比例的 1U 雷元素爆发伤害（标准爆发 ICD）',
        'implementation': 'gi_simulator.skills.razor.mechanics:on_hit_effects',
    },
    {
        'id': 'character:razor.a1',
        'name': '觉醒（突破一）',
        'phase': 'battle_adapter / resolved',
        'condition': '突破等级 ≥ 1',
        'effect': '「利爪与苍雷」冷却时间缩短 18%（点按 295 帧、长按 492 帧）；「雷牙」在第 32 帧重置「利爪与苍雷」冷却时间',
        'implementation': 'gi_simulator.skills.razor.battle:adjust_timing',
    },
    {
        'id': 'character:razor.a4',
        'name': '饥饿（突破四）',
        'phase': 'buffs',
        'condition': '突破等级 ≥ 4 且当前元素能量低于 50%（40 点）',
        'effect': '元素充能效率提高 30%',
        'implementation': 'gi_simulator.skills.razor.mechanics:collect_buffs',
    },
    {
        'id': 'character:razor.a0',
        'name': '奔狼（固有天赋）',
        'phase': 'unsimulated',
        'condition': '雷泽在队伍中',
        'effect': '队伍中自己角色的冲刺体力消耗降低 20%（引擎不模拟体力消耗，不参与战斗计算）',
        'implementation': 'gi_simulator.skills.razor.mechanics:build_effects',
    },
    {
        'id': 'character:razor.c1',
        'name': '狼性（一命）',
        'phase': 'on_particles',
        'condition': '解锁一命且雷泽在场上获得元素晶球或元素微粒',
        'effect': '造成的伤害提高 10%，持续 8 秒（480 帧）',
        'implementation': 'gi_simulator.skills.razor.battle:on_particles',
    },
    {
        'id': 'character:razor.c2',
        'name': '压制（二命）',
        'phase': 'before_hit',
        'condition': '解锁二命且目标生命值低于 30%（由 RazorState.c2_enemy_below_30 显式声明）',
        'effect': '对目标的暴击率提高 10%',
        'snapshot': 'live',
        'implementation': 'gi_simulator.skills.razor.mechanics:before_hit_effects',
    },
    {
        'id': 'character:razor.c4',
        'name': '撕咬（四命）',
        'phase': 'after_hit',
        'condition': '解锁四命且点按「利爪与苍雷」命中敌人',
        'effect': '敌人防御力降低 15%，持续 7 秒（420 帧）',
        'implementation': 'gi_simulator.skills.razor.mechanics:on_hit_effects',
    },
    {
        'id': 'character:razor.c6',
        'name': '天狼（六命）',
        'phase': 'after_hit / battle_adapter',
        'condition': '解锁六命且普通攻击命中敌人（每 10 秒 / 600 帧至多一次）',
        'effect': '1 帧后引发落雷造成 100% 攻击力的 1U 雷元素伤害（无附着冷却、无攻击类型）；不处于雷牙状态下命中敌人时积攒 1 个雷之印',
        'implementation': 'gi_simulator.skills.razor.mechanics:on_hit_effects',
    },
)
