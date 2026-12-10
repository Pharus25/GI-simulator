"""基尼奇：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import KINICH

CHARACTER_ID = KINICH.character_id
ENERGY_MAX = 70

C6_MULTIPLIER = 700  # 六命弹跳：攻击力的 700%

DEFINITION = CharacterDefinition.for_character(KINICH, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'none', 'attack', 'charged'),  # ×3
    'plunge_collision': DamageComponent('combat1', 'param6', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    # 环绕射击（每次两段）与迴猎贯鳞炮视为元素战技伤害，具有夜魂性质。
    'loop_shot': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill', nightsoul=True),
    'cannon': DamageComponent('combat2', 'param2', 'dendro', 'attack', 'skill', nightsoul=True),
    # 六命弹跳沿用迴猎贯鳞炮的攻击属性（gcsim 复制其 AttackInfo）。
    'c6_bounce': DamageComponent(None, None, 'dendro', 'attack', 'skill', fixed_multiplier=C6_MULTIPLIER,
                                 name='迴猎贯鳞炮 · 弹跳（六命）', nightsoul=True),
    'burst': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst', nightsoul=True),
    'dragon_breath': DamageComponent('combat3', 'param2', 'dendro', 'attack', 'burst', nightsoul=True),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param3'),
    'nightsoul_max': ('combat2', 'param4'),
    'ajaw_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '悬猎·游骋高狩'
BURST_NAME = '向伟大圣龙致意'
A1_NAME = '噩地的代价'
A4_NAME = '焰灵的契约'
TALENT_NAMES = {'combat1': '夜阳斗技', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '七鹦之喙'
C2_NAME = '星虎之掌'
C4_NAME = '蜂鸟之羽'
C6_NAME = '瑞兽之形'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
BLESSING_NAME = '夜魂加持·基尼奇'
LOOP_SHOT_NAME = '环绕射击'
CANNON_NAME = '迴猎贯鳞炮'
BLIND_SPOT_NAME = '死角区'
DESOLATION_NAME = '噩地'
HUNTER_NAME = '猎人心得'
TERMS = {BLESSING_NAME: ('talents', 'combat2'), LOOP_SHOT_NAME: ('talents', 'combat2'),
         CANNON_NAME: ('talents', 'combat2'), BLIND_SPOT_NAME: ('talents', 'combat2'),
         DESOLATION_NAME: ('talents', 'passive1'), HUNTER_NAME: ('talents', 'passive2')}

NIGHTSOUL_MAX = 20
BLESSING_DURATION = 10
BLESSING_POINTS_PER_SECOND = 2
LOOP_SHOT_POINTS = 3
BLIND_SPOT_POINTS = 4
BURST_EXTENSION = 1.7
A1_POINTS = 7
A1_INTERVAL = .8
A4_DURATION = 15
A4_MAX_STACKS = 2
A4_RATIO = 320
C1_CRIT_DAMAGE = 100
C2_SHRED = 30
C2_DURATION = 6
C2_BONUS = 100
C4_ENERGY = 5
C4_INTERVAL = 2.8
C4_BURST_BONUS = 70

# 按帧战斗（gcsim）：战技第 9 帧进入夜魂加持（持续 10 秒 + 10 帧），之后每 30 帧产生 1 点夜魂值；进入后 21 帧在
# 敌人左侧或右侧（各 50%）90° 处产生死角区（±35°）。环绕射击按 gcsim 默认方向（-1）绕敌人转 70°（每帧 1.75°），
# 进入死角区时产生 4 点并移除死角区；位置在最早可取消帧（第 26 / 21 帧）更新。迴猎贯鳞炮点按第 35 帧、长按第 17 帧
# 出手，下一帧消耗夜魂值并锁定面板，飞行 12 帧后命中；消耗后点按 5 帧、长按 30 帧产生新的死角区。六命弹跳在命中
# 50 帧后命中（gcsim 估计值）。圣龙阿乔的龙息第 253 帧起每 145 或 150 帧（各 50%）一次，共 6 次。
BLESSING_FRAMES = BLESSING_DURATION * 60 + 10
POINT_INTERVAL = 30
BLIND_SPOT_DELAY = 21
BLIND_SPOT_OFFSET = 90
BLIND_SPOT_HALF_WIDTH = 35
LOOP_TRAVEL = 70
ANGULAR_SPEED = 70 / 40
LOOP_SHOT_POSITION_FRAMES = {'loop_shot_1': 26, 'loop_shot_2': 21}
CANNON_BLIND_SPOT_DELAY = {'cannon': 5, 'cannon_hold': 30}
C6_TRAVEL = 50
BREATH_FIRST = 253
BREATH_INTERVALS = (145, 150)
BREATH_COUNT = 6
PARTICLE_COUNT = 5


MECHANISMS = (
    {'id': 'character:kinich.blessing', 'name': BLESSING_NAME, 'phase': 'action / battle',
     'condition': '施放元素战技（不在夜魂加持中）', 'effect': '以 0 点夜魂值进入夜魂加持（10 秒，每秒 2 点夜魂值，上限 20 点）；'
     '退场或到期时结束，清空夜魂值与噩地',
     'implementation': 'gi_simulator.skills.kinich.mechanics:enter_blessing'},
    {'id': 'character:kinich.loop_shot', 'name': LOOP_SHOT_NAME, 'phase': 'action',
     'condition': '夜魂加持中进行普通攻击', 'effect': '两段具有夜魂性质的草元素伤害（视为元素战技伤害），产生 3 点夜魂值',
     'implementation': 'gi_simulator.skills.kinich.mechanics:build_effects'},
    {'id': 'character:kinich.blind_spot', 'name': BLIND_SPOT_NAME, 'phase': 'battle',
     'condition': '夜魂加持中进入战技或施放迴猎贯鳞炮后产生；环绕射击转入死角区',
     'effect': '产生 4 点夜魂值并移除死角区（位置与转动按 gcsim 的角度模型，方向固定为默认方向）',
     'implementation': 'gi_simulator.skills.kinich.battle:enters_blind_spot'},
    {'id': 'character:kinich.cannon', 'name': CANNON_NAME, 'phase': 'action / battle',
     'condition': '夜魂加持中夜魂值达到 20 点时施放元素战技', 'effect': '消耗全部夜魂值，造成具有夜魂性质的草元素伤害；'
     '每次夜魂加持首次命中产生 5 个草元素微粒',
     'implementation': 'gi_simulator.skills.kinich.mechanics:build_effects'},
    {'id': 'character:kinich.burst', 'name': BURST_NAME, 'phase': 'action / battle',
     'condition': '施放元素爆发', 'effect': '具有夜魂性质的草元素范围伤害，圣龙阿乔释放 6 次龙息；处于夜魂加持时持续时间延长 1.7 秒',
     'implementation': 'gi_simulator.skills.kinich.mechanics:build_effects'},
    {'id': 'character:kinich.a1', 'name': A1_NAME, 'phase': 'after_hit / on_reaction_damage',
     'condition': '突破一；夜魂加持中元素战技命中使敌人陷入噩地；噩地的敌人受到燃烧或烈绽放伤害（0.8 秒一次）',
     'effect': '产生 7 点夜魂值；噩地持续到本次夜魂加持结束',
     'implementation': 'gi_simulator.skills.kinich.mechanics:on_reaction_damage'},
    {'id': 'character:kinich.a4', 'name': A4_NAME, 'phase': 'on_event / before_hit',
     'condition': '突破四；队伍触发夜魂迸发', 'effect': '获得一层猎人心得（15 秒，至多 2 层）；施放迴猎贯鳞炮时消耗全部层数，'
     '每层使其伤害基于攻击力的 320% 提高（按消耗时的攻击力）',
     'implementation': 'gi_simulator.skills.kinich.mechanics:apply_hit_modifiers'},
    {'id': 'character:kinich.c1', 'name': C1_NAME, 'phase': 'before_hit',
     'condition': '一命', 'effect': '迴猎贯鳞炮（含六命弹跳）暴击伤害 +100%（移动速度提升不模拟）',
     'implementation': 'gi_simulator.skills.kinich.mechanics:apply_hit_modifiers'},
    {'id': 'character:kinich.c2', 'name': C2_NAME, 'phase': 'after_hit / before_hit',
     'condition': '二命', 'effect': '元素战技命中使敌人草元素抗性 -30%（6 秒）；每次夜魂加持首次迴猎贯鳞炮（含其弹跳）伤害 +100%',
     'implementation': 'gi_simulator.skills.kinich.mechanics:after_hit'},
    {'id': 'character:kinich.c4', 'name': C4_NAME, 'phase': 'after_hit / before_hit',
     'condition': '四命', 'effect': '夜魂加持中环绕射击或迴猎贯鳞炮命中恢复 5 点元素能量（2.8 秒一次）；元素爆发伤害 +70%',
     'implementation': 'gi_simulator.skills.kinich.mechanics:after_hit'},
    {'id': 'character:kinich.c6', 'name': C6_NAME, 'phase': 'battle',
     'condition': '六命，迴猎贯鳞炮命中', 'effect': '弹跳一次，造成攻击力 700% 的草元素伤害，沿用本次炮击的突破四与二命增强',
     'implementation': 'gi_simulator.skills.kinich.mechanics:build_effects'},
    {'id': 'character:kinich.expire', 'name': '基尼奇状态到期', 'phase': 'expiry',
     'condition': '各窗口与限频到期', 'effect': '结束夜魂加持，清除猎人心得，恢复突破一与四命的限频',
     'implementation': 'gi_simulator.skills.kinich.mechanics:expire_kinich'},
    {'id': 'character:kinich.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.kinich.definition:talent_level'},
)
