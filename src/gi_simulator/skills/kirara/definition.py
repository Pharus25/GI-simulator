"""绮良良：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import KIRARA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = KIRARA.character_id
SOURCE = f'character:{KIRARA.key}'

DEFINITION = CharacterDefinition.for_character(KIRARA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'charged_attack_3': DamageComponent('combat1', 'param8', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'skill_kick': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
    'skill_parcel_hit': DamageComponent('combat2', 'param7', 'dendro', 'attack', 'skill'),
    'skill_flipclaw': DamageComponent('combat2', 'param9', 'dendro', 'attack', 'skill'),
    'burst_hit': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst'),
    # 豆蔻爆炸与 C4 协同不使用 burst_ 前缀，避免被 cast_kind 误判为施放元素爆发
    'cardamom': DamageComponent('combat3', 'param2', 'dendro', 'attack', 'burst'),
    'c4_cardamom': DamageComponent(
        None, None, 'dendro', 'attack', 'burst',
        fixed_multiplier=200.0, name='猫草小豆蔻',
    ),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param9'),
    'shield_hp_percent': ('combat2', 'param2'),
    'shield_flat': ('combat2', 'param3'),
    'shield_max_hp_percent': ('combat2', 'param4'),
    'shield_max_flat': ('combat2', 'param5'),
    'shield_duration': ('combat2', 'param6'),
    'parcel_max_duration': ('combat2', 'param8'),
    'skill_min_cooldown': ('combat2', 'param10'),
    'skill_max_cooldown': ('combat2', 'param11'),
    'cardamom_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

TALENT_NAMES = {'combat1': '箱纸切削术', 'combat2': '呜喵町飞足', 'combat3': '秘法·惊喜特派'}
CONSTELLATION_NAMES = {
    'c1': '物器流转',
    'c2': '八尖裹术',
    'c3': '万户门牌通识',
    'c4': '韦驮骏足',
    'c5': '千里一日',
    'c6': '沿途百景会心',
}

SHIELD_NAME = '安全运输护盾'
PARCEL_NAME = '猫箱急件'
A1_NAME = '加固包装'
A4_NAME = '应时惑目之灵'
CARDAMOM_NAME = '猫草豆蔻'
C2_SHIELD_NAME = '安全运输护盾·要件'
C4_NAME = '猫草小豆蔻'
C6_NAME = '沿途百景会心'

TERMS = {
    SHIELD_NAME: ('talents', 'combat2'),
    PARCEL_NAME: ('talents', 'combat2'),
    A1_NAME: ('talents', 'passive1'),
    CARDAMOM_NAME: ('talents', 'combat3'),
    C2_SHIELD_NAME: ('constellations', 'c2'),
    C4_NAME: ('constellations', 'c4'),
}

# 机制常量
SHIELD_KEY = 'kirara.skill'
C2_SHIELD_KEY = 'kirara.c2'
C6_EFFECT_ID = 'kirara.c6'
SKILL_PARAMS = frozenset({'hold', 'short_hold'})
BURST_PARAMS = frozenset({'hits', 'mine_delay'})

SKILL_MAX_HOLD_FRAMES = 600          # 10 秒最大持续时间
SKILL_PRESS_HITMARK = 14             # 点按命中与护盾生成帧
SKILL_SHIELD_FRAME = 14              # 长按护盾生成帧（gcsim 在第 14 帧排入 +1 帧任务）
SKILL_SHIELD_DELAY_FRAMES = 1        # gcsim Tasks.Add(..., 1)
SKILL_SELF_AURA_UNITS = 25           # 0.1 秒短暂自身草附着（25 耐久 / 6 帧）
SKILL_SELF_AURA_FRAMES = 6
SKILL_PRESS_PARTICLES = 3            # 甩尾飞踢 / 翻正爪击产球 3 颗
SKILL_ROLL_PARTICLES = 1             # 猫箱急件冲撞产球 1 颗
SKILL_KICK_PARTICLE_ICD = 18         # 0.3 秒产球冷却
SKILL_ROLL_PARTICLE_ICD = 240        # 4 秒产球冷却

SKILL_SHORT_HOLD_PARCEL_FRAME = 17
SKILL_SHORT_HOLD_KICK_FRAME = 48
SKILL_SHORT_HOLD_CD_START = 27
SKILL_SHORT_HOLD_CD_FRAMES = 492     # 8.2 秒

SKILL_HOLD_FIRST_PARCEL = 16
SKILL_HOLD_PARCEL_INTERVAL = 30      # 0.5 秒
SKILL_HOLD_PARCEL_END_OFFSET = 12
SKILL_HOLD_CD_OFFSET = 14            # skillHoldCDStart - 600 = 14
SKILL_HOLD_KICK_OFFSET = 36          # skillHoldKickHitmark - 600 = 36
SKILL_HOLD_BASE_CD = 480             # 8.0 秒

A1_STACK_RATIO = 0.2                 # 每层提供 20% 护盾吸收量
A1_MAX_STACKS = 3
A1_STACK_ICD_FRAMES = 31             # 0.5 秒（gcsim StatusIsActive 到期当帧仍有效，实际间隔 31 帧）

A4_HP_STEP = 1000.0
A4_SKILL_BONUS = 0.4                 # 每 1000 生命值提升战技 0.4%
A4_BURST_BONUS = 0.3                 # 每 1000 生命值提升爆发 0.3%

BURST_BASE_CARDAMOMS = 6             # 基础生成 6 枚猫草豆蔻
BURST_BOX_HITMARK = 38
BURST_MINE_SNAPSHOT = 34
BURST_DEFAULT_HITS = 2
BURST_DEFAULT_MINE_DELAY = 180
BURST_MINE_EXPIRE_FRAME = 80 + 12 * 60  # 第 80 帧分裂起算 + 12 秒 = 800 帧
BURST_MINE_EXPIRE_INTERVAL = 18         # 过期逐枚间隔 18 帧

C1_HP_STEP = 8000.0
C1_MAX_EXTRA = 4

C2_ABSORPTION_RATIO = 0.4            # 护盾吸收量上限的 40%
C2_DURATION = 12.0                   # 持续 12 秒
C2_ICD_FRAMES = 600                  # 每 10 秒对每位角色至多触发一次

C4_MULTIPLIER = 200.0                # 200% 攻击力
C4_ICD_FRAMES = 228                  # 3.8 秒共享冷却

C6_ELEMENTAL_BONUS = 12.0            # 12% 全元素伤害加成
C6_DURATION = 15.0                   # 持续 15 秒

_IMPL_MECH = 'gi_simulator.skills.kirara.mechanics'
_IMPL_BTL = 'gi_simulator.skills.kirara.battle'

MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_shield',
        'name': SHIELD_NAME,
        'phase': 'action / battle',
        'condition': '施放呜喵町飞足（点按或长按）',
        'effect': '展开吸收量为生命值上限百分比+固定值的草元素护盾，持续 12 秒；已存在同来源护盾时剩余吸收量叠加（不超过吸收量上限）并刷新持续时间',
        'implementation': f'{_IMPL_MECH}:skill_shield_event',
    },
    {
        'id': f'{SOURCE}.parcel',
        'name': PARCEL_NAME,
        'phase': 'action / battle',
        'condition': '长按呜喵町飞足（hold / short_hold）',
        'effect': '进入猫箱急件状态，每 0.5 秒造成一次冲撞伤害，结束时施放翻正爪击并按持续时间计算 8～12 秒冷却',
        'implementation': f'{_IMPL_BTL}:battle_adapter',
    },
    {
        'id': f'{SOURCE}.a1',
        'name': A1_NAME,
        'phase': 'battle',
        'condition': '突破一以上，猫箱急件期间冲撞触及敌人（每 0.5 秒至多 1 层，上限 3 层）',
        'effect': '猫箱急件结束时每层生成 20% 安全运输护盾吸收量的护盾，并与现有护盾叠加、刷新 12 秒',
        'implementation': f'{_IMPL_MECH}:a1_shield_event',
    },
    {
        'id': f'{SOURCE}.a4',
        'name': A4_NAME,
        'phase': 'before_hit',
        'condition': '突破四以上，造成元素战技或元素爆发伤害',
        'effect': '按命中时生命值上限，每 1000 点提升 0.4% 战技伤害、0.3% 爆发伤害',
        'snapshot': 'live',
        'implementation': f'{_IMPL_MECH}:apply_a4_bonus',
    },
    {
        'id': f'{SOURCE}.cardamom',
        'name': CARDAMOM_NAME,
        'phase': 'action / battle',
        'condition': '施放秘法·惊喜特派，一命每 8000 点生命值上限额外生成 1 枚（至多 4 枚）',
        'effect': '分裂 6～10 枚猫草豆蔻（第 34 帧锁面板），hits 枚在 mine_delay 帧爆炸，其余在 12 秒存在时间结束后逐枚爆炸',
        'implementation': f'{_IMPL_BTL}:battle_adapter',
    },
    {
        'id': f'{SOURCE}.c2',
        'name': C2_SHIELD_NAME,
        'phase': 'action',
        'condition': '二命以上，猫箱急件冲撞触及队伍中其他角色（单人按帧模式无联机队友，仅通过显式输入触发）',
        'effect': '为目标队友施加安全运输护盾·要件，吸收量为护盾上限的 40%，持续 12 秒（每 10 秒对每位角色至多 1 次）',
        'implementation': f'{_IMPL_MECH}:c2_shield_events',
    },
    {
        'id': f'{SOURCE}.c4',
        'name': C4_NAME,
        'phase': 'battle',
        'condition': '四命以上，受安全运输护盾或要件保护的当前场上角色普攻/重击/下落命中敌人（每 3.8 秒至多 1 次）',
        'effect': '协同施放猫草小豆蔻造成 200% 攻击力草元素爆发伤害',
        'implementation': f'{_IMPL_BTL}:battle_adapter',
    },
    {
        'id': f'{SOURCE}.c6',
        'name': C6_NAME,
        'phase': 'action / battle',
        'condition': '六命以上，施放元素战技或元素爆发',
        'effect': '15 秒内队伍中所有角色获得 12% 全元素伤害加成',
        'implementation': f'{_IMPL_MECH}:c6_effects',
    },
)
