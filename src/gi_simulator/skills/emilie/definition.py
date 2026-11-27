"""艾梅莉埃：身份、语义参数与机制索引；导入时不读取资源。"""
import math
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import EMILIE

CHARACTER_ID = EMILIE.character_id
ENERGY_MAX = 50

A1_MULTIPLIER = 600  # 清露香氛：攻击力的 600%，不视为元素战技伤害

DEFINITION = CharacterDefinition.for_character(EMILIE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
    'case_level1': DamageComponent('combat2', 'param2', 'dendro', 'attack', 'skill'),
    'case_level2': DamageComponent('combat2', 'param3', 'dendro', 'attack', 'skill'),  # ×2
    'spiritbreath': DamageComponent('combat2', 'param5', 'dendro', 'attack', 'skill'),
    'case_level3': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst'),
    'cleardew': DamageComponent(None, None, 'dendro', 'attack', None, fixed_multiplier=A1_MULTIPLIER,
                                name='清露香氛'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'case_duration': ('combat2', 'param4'),
    'spiritbreath_interval': ('combat2', 'param6'),
    'skill_cooldown': ('combat2', 'param7'),
    'burst_case_duration': ('combat3', 'param2'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

SKILL_NAME = '撷萃调香'
BURST_NAME = '香氛演绎'
A1_NAME = '余薰'
A4_NAME = '精馏'
A3_NAME = '顶空集香'
TALENT_NAMES = {'combat1': '逐影枪术·改', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': A3_NAME}
C1_NAME = '淡香浸析'
C2_NAME = '湖光顶调'
C4_NAME = '柔灯心韵'
C6_NAME = '茉洁香迹'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
CASE_NAME = '柔灯之匣'
SCENT_NAME = '香韵'
CLEARDEW_NAME = '清露香氛'
SPIRITBREATH_NAME = '灵息之刺'
TRACE_NAME = '香迹留驻'
TERMS = {CASE_NAME: ('talents', 'combat2'), SCENT_NAME: ('talents', 'combat2'),
         SPIRITBREATH_NAME: ('talents', 'combat2'), CLEARDEW_NAME: ('talents', 'passive1'),
         TRACE_NAME: ('constellations', 'c6')}

# 柔灯之匣（描述）：燃烧时每 2 秒至多产生一枚香韵，萃集两枚提升一阶，至多二阶；8 秒未萃集则回到一阶。
SCENT_INTERVAL = 2
UPGRADE_SCENTS = 2
CASE_MAX_LEVEL = 2
RESET_SECONDS = 8
BURST_LEVEL = 3
BURST_TICK_SECONDS = 0.3
BURST_MARK_SECONDS = 0.7
A4_PER_1000_ATTACK = 15  # 每 1000 点攻击力提升 15% 伤害
A4_CAP = 36
C1_BONUS = 20
C1_INTERVAL = 2.9
C2_SHRED = 30
C2_DURATION = 10
C4_EXTENSION = 2
C4_MARK_REDUCTION = 0.3
C6_DURATION = 5
C6_SCENTS = 4
C6_INTERVAL = 12
C6_RATIO = 300  # 普攻 / 重击提升值：攻击力的 300%

# ---- 按帧战斗（gcsim internal/characters/emilie）----
CASE_SPAWN_FRAMES = 16            # 战技第 16 帧创造柔灯之匣（battle_timings 的 effect_frame）
CASE_ATTACK_INTERVAL = 90         # 一阶 / 二阶每 1.5 秒攻击一次
CASE_CHECK_INTERVAL = 30          # 每 0.5 秒检查燃烧产生香韵、萃集香韵
SPIRITBREATH_HIT_FRAMES = 62      # 灵息之刺在战技施放后 62 帧命中
BURST_SPAWN_FRAMES = 96           # 爆发第 96 帧创造三阶（battle_timings 的 effect_frame）
BURST_RETURN_FRAMES = 306         # 爆发施放后 306 帧（四命再加 120 帧）放回柔灯之匣
PARTICLE_GATE_FRAMES = 150        # 产球限频 2.5 秒
PARTICLE_COUNT = 1

# 单目标站位与 gcsim 对照一致（同甘雨）：玩家在原点，敌人位于前方 2.4 米、半径 2。三阶创造在玩家前方 2.1 米，
# 香露降在未被选定的敌人处；敌人仍被选定时降在距三阶中心 0.5～12 米内的随机点（按面积均匀，gcsim
# CalcRandomPointFromCenter），半径 2.5 的范围碰到敌人才命中：(4.5² − 0.5²) / (12² − 0.5²) ≈ 13.9%。
BURST_CASE_OFFSET = 2.1
ENEMY_DISTANCE = 2.4
BURST_AREA_RADIUS = 12
BURST_MIN_RADIUS = 0.5
BURST_HIT_RADIUS = 2.5
ENEMY_RADIUS = 2


def random_drop_hit_chance(offset=abs(ENEMY_DISTANCE - BURST_CASE_OFFSET), reach=BURST_HIT_RADIUS + ENEMY_RADIUS,
                           inner=BURST_MIN_RADIUS, outer=BURST_AREA_RADIUS):
    """随机落点的香露命中敌人的概率：以敌人为圆心、半径 ``reach`` 的圆与落点圆环（面积均匀）的交集面积占比。"""
    def lens(r):  # 以三阶中心为圆心、半径 r 的圆与命中圆的交集面积
        d, R = offset, reach
        if r <= 0:
            return 0.
        if d + r <= R:
            return math.pi * r * r
        if d + R <= r:
            return math.pi * R * R
        if d >= r + R:
            return 0.
        a = r * r * math.acos((d * d + r * r - R * R) / (2 * d * r))
        b = R * R * math.acos((d * d + R * R - r * r) / (2 * d * R))
        c = .5 * math.sqrt((-d + r + R) * (d + r - R) * (d - r + R) * (d + r + R))
        return a + b - c
    return (lens(outer) - lens(inner)) / (math.pi * (outer * outer - inner * inner))


_IMPL = 'gi_simulator.skills.emilie.mechanics'
_BATTLE = 'gi_simulator.skills.emilie.battle'
MECHANISMS = (
    {'id': 'character:emilie.skill', 'name': f'{SKILL_NAME}：创造{CASE_NAME}', 'phase': 'build_effects',
     'condition': '施放元素战技（第 16 帧创造）；三阶存在期间只刷新品阶回落计时，不创造新的柔灯之匣',
     'effect': f'造成草元素范围伤害；创造一阶{CASE_NAME}，香韵清零，持续 22 秒',
     'implementation': f'{_IMPL}:spawn_case'},
    {'id': 'character:emilie.spiritbreath', 'name': f'始基力：{SPIRITBREATH_NAME}', 'phase': 'sample_cast',
     'condition': '施放元素战技创造柔灯之匣时，距上次灵息之刺 10 秒以上',
     'effect': '施放后 62 帧降下灵息之刺，造成芒性草元素伤害（视为元素战技伤害）',
     'implementation': f'{_BATTLE}:battle_adapter'},
    {'id': 'character:emilie.case_attack', 'name': f'{CASE_NAME}：纯露芳息', 'phase': 'battle_adapter',
     'condition': f'{CASE_NAME}一阶 / 二阶存在期间，每 1.5 秒',
     'effect': '一阶发射一枚、二阶发射两枚纯露芳息（视为元素战技伤害）；命中时产生 1 个草元素微粒（2.5 秒一次）',
     'implementation': f'{_BATTLE}:battle_adapter'},
    {'id': 'character:emilie.scent', 'name': f'{CASE_NAME}：{SCENT_NAME}', 'phase': 'battle_adapter',
     'condition': '每 0.5 秒检查：敌人处于燃烧状态且距上次产生超过 2 秒',
     'effect': f'产生一枚{SCENT_NAME}，并重置 8 秒的品阶回落计时',
     'implementation': f'{_IMPL}:generate_scent'},
    {'id': 'character:emilie.collect', 'name': f'{CASE_NAME}：萃集{SCENT_NAME}与品阶', 'phase': 'battle_adapter',
     'condition': f'每 0.5 秒及每次攻击时；萃集到两枚{SCENT_NAME}',
     'effect': '一阶提升为二阶；8 秒内未产生香韵时二阶回到一阶并清空香韵',
     'implementation': f'{_IMPL}:collect_scents'},
    {'id': 'character:emilie.burst', 'name': f'{BURST_NAME}：{CASE_NAME}·三阶', 'phase': 'build_effects',
     'condition': '施放元素爆发（第 96 帧创造三阶）',
     'effect': (f'收存现有{CASE_NAME}，三阶持续 2.8 秒，每 0.3 秒降下香露（视为元素爆发伤害；同一敌人 0.7 秒内只被'
                '选定一次，否则降在随机位置）；施放后 306 帧放回收存的柔灯之匣（无则一阶），持续时间重置'),
     'implementation': f'{_IMPL}:open_burst_case'},
    {'id': 'character:emilie.a1', 'name': A1_NAME, 'phase': 'battle_adapter',
     'condition': f'已解锁突破一，二阶{CASE_NAME}萃集两枚{SCENT_NAME}',
     'effect': f'消耗两枚{SCENT_NAME}，18 帧后{CLEARDEW_NAME}造成攻击力 600% 的草元素伤害（不视为元素战技伤害）',
     'implementation': f'{_IMPL}:collect_scents'},
    {'id': 'character:emilie.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '已解锁突破四；艾梅莉埃的攻击命中处于燃烧状态的敌人（按本次命中前的状态，gcsim 同）',
     'effect': '每 1000 点攻击力提升 15% 伤害，至多 36%（按命中时的攻击力）', 'snapshot': 'live',
     'implementation': f'{_IMPL}:apply_hit_modifiers'},
    {'id': 'character:emilie.c1', 'name': C1_NAME, 'phase': 'before_hit / on_event',
     'condition': '一命；撷萃调香与清露香氛的伤害；队伍触发燃烧，或对燃烧状态的敌人造成草元素伤害（2.9 秒一次）',
     'effect': '撷萃调香与清露香氛造成的伤害提升 20%；额外产生一枚香韵',
     'implementation': f'{_IMPL}:c1_scent'},
    {'id': 'character:emilie.c2', 'name': C2_NAME, 'phase': 'after_hit',
     'condition': ('二命；撷萃调香（技能伤害、灵息之刺）、香氛演绎或清露香氛命中敌人（gcsim 不含一阶 / 二阶的纯露芳息）'),
     'effect': '敌人草元素抗性降低 30%，持续 10 秒',
     'implementation': f'{_IMPL}:after_hit'},
    {'id': 'character:emilie.c4', 'name': C4_NAME, 'phase': 'battle_adapter',
     'condition': '四命', 'effect': '三阶持续时间延长 2 秒，同一敌人被选定的间隔缩短为 0.4 秒',
     'implementation': f'{_BATTLE}:battle_adapter'},
    {'id': 'character:emilie.c6', 'name': f'{C6_NAME}：{TRACE_NAME}', 'phase': 'build_effects / after_hit',
     'condition': '六命；创造柔灯之匣或三阶时获得（12 秒一次），持续 5 秒，产生 4 枚香韵后提前结束',
     'effect': ('普通攻击与重击转为不能被附魔覆盖的草元素伤害，提升攻击力 300% 的伤害；施放时处于该状态的普通攻击 / 重击'
                '命中后产生一枚香韵'),
     'implementation': f'{_IMPL}:apply_trace'},
)
