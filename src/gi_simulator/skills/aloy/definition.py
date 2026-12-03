"""埃洛伊：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import ALOY
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = ALOY.character_id
ENERGY_MAX = 40

# 埃洛伊的六层命座均为未点亮的占位描述（「异界之星」），不提供天赋等级加成。
DEFINITION = CharacterDefinition.for_character(ALOY, {
    'normal_attack_1_hit_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_1_hit_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param7', 'cryo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'freeze_bomb': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
    'chillwater_bomblet': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
}, talent_upgrades={}, extra_parameters={
    'atk_decrease': ('combat2', 'param3'),
    'atk_decrease_duration': ('combat2', 'param4'),
    'coil_na_bonus_1': ('combat2', 'param5'),
    'coil_na_bonus_2': ('combat2', 'param6'),
    'coil_na_bonus_3': ('combat2', 'param7'),
    'rushing_ice_na_bonus': ('combat2', 'param8'),
    'rushing_ice_duration': ('combat2', 'param9'),
    'skill_cooldown': ('combat2', 'param10'),
    'burst_cooldown': ('combat3', 'param2'),
    'burst_energy': ('combat3', 'param3'),
})

talent_level = DEFINITION.talent_level

NORMAL_NAME = '快速射击'
SKILL_NAME = '冰尘雪野'
BURST_NAME = '曙光预言'
A1_NAME = '战斗覆盖'
A4_NAME = '强力攻击'
TALENT_NAMES = {
    'combat1': NORMAL_NAME,
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
CONSTELLATION_PLACEHOLDER_NAME = '异界之星'
CONSTELLATION_PLACEHOLDER_DESC = '点亮此人一方星空之刻尚未到来。'
CONSTELLATION_NAMES = {f'c{i}': CONSTELLATION_PLACEHOLDER_NAME for i in range(1, 7)}
COIL_TERM = '线圈'
RUSHING_ICE_TERM = '冰驰'
FREEZE_BOMB_TERM = '冰尘弹'
BOMBLET_TERM = '冷冻炸弹'
TERMS = {
    COIL_TERM: ('talents', 'combat2'),
    RUSHING_ICE_TERM: ('talents', 'combat2'),
    FREEZE_BOMB_TERM: ('talents', 'combat2'),
    BOMBLET_TERM: ('talents', 'combat2'),
}

# 描述与上游常量；validation.py 核对。
COIL_ICD = 0.1
COIL_TRIGGER_STACKS = 4
COIL_MAX_STORED = 3
COIL_EXIT_CLEAR_DURATION = 30.0
ATK_DECREASE_DURATION = 6.0
RUSHING_ICE_DURATION = 10.0
SKILL_COOLDOWN = 20.0
BURST_COOLDOWN = 12.0
A1_SELF_ATK = 16.0
A1_PARTY_ATK = 8.0
A1_DURATION = 10.0
A4_CRYO_PER_STACK = 3.5
A4_INTERVAL = 1.0
A4_MAX_STACKS = 10
A4_MAX_CRYO = 35.0

# 按帧战斗（gcsim）：
# - 普攻四段（一段两击）：放箭帧锁面板（并判定冰驰附魔），默认飞行 travel=10 帧后命中；
#   冰驰期间普攻转为冰元素（1U、标准 2.5 秒 / 3 击附着冷却）；非冰驰期间为物理攻击、无附着冷却（不推进普攻附着计数）。
# - 瞄准射击：hold=0 物理瞄准（15 帧放箭、25 帧），hold=1 满蓄力冰箭（86 帧放箭、96 帧，1U 无附着冷却），
#   默认飞行 travel=10 帧。
# - 元素战技：第 19 帧进 20 秒（1200 帧）冷却，第 20 帧出手并锁面板（冰尘弹与冷冻炸弹均于出手帧锁面板）；
#   冰尘弹于 20 + travel（默认 travel=5，即第 25 帧）命中（1U 冰、无附着冷却），产 5 个冰元素微粒；
#   默认 2 枚冷冻炸弹（参数 bomblets、bomb_delay）于 20 + travel + bomb_delay + 6*(i+1) 帧命中（1U 冰、标准附着冷却）。
#   按本地天赋描述，冰尘弹或冷冻炸弹命中均赋予 1 层线圈（0.1 秒 / 6 帧间隔，冰驰期间无法获得）并触发突破一；
#   （gcsim 仅在冷冻炸弹回调中叠加线圈，漏掉了冰尘弹，对照差异见 GCSIM.md）。
#   4 层线圈清除全部线圈并进入 10 秒（600 帧）冰驰（退场不解除），突破四立即获得 1 层（3.5% 冰伤）并每 60 帧 +1 层（至多 10 层 / 35%）；
#   线圈退场 30 秒（1800 帧）后清除。
# - 元素爆发：第 0 帧锁面板与进 12 秒（720 帧）冷却，第 2 帧扣 40 能量，第 100 帧造成 2U 冰伤（标准附着冷却）。
DEFAULT_TRAVEL = 10
DEFAULT_SKILL_TRAVEL = 5
DEFAULT_BOMBLET_COUNT = 2
DEFAULT_BOMB_DELAY = 0
SKILL_RELEASE_FRAME = 20
BOMBLET_STEP_FRAMES = 6
SKILL_PARTICLES = 5
COIL_EXIT_CLEAR_FRAMES = int(COIL_EXIT_CLEAR_DURATION * 60)
A4_INTERVAL_FRAMES = int(A4_INTERVAL * 60)
NORMAL_HITMARKS = {
    1: (11, 24),
    2: (16,),
    3: (23,),
    4: (30,),
}
AIMED_HITMARKS = (15, 86)
AIMED_DURATIONS = (25, 96)
NORMAL_PARAMS = frozenset(('travel',))
AIM_PARAMS = frozenset(('hold', 'travel'))
SKILL_PARAMS = frozenset(('travel', 'bomblets', 'bomb_delay'))

MECHANISMS = (
    {'id': 'character:aloy.skill', 'name': SKILL_NAME, 'phase': 'action / after_hit / battle adapter',
     'condition': '施放元素战技投掷冰尘弹并分裂为冷冻炸弹（支持 travel、bomblets、bomb_delay 参数）',
     'effect': '第 20 帧出手锁面板；冰尘弹于 20 + travel 帧命中（1U 冰、无附着冷却），产 5 个冰元素微粒；'
               '冷冻炸弹于 20 + travel + bomb_delay + 6×(i+1) 帧命中（1U 冰、标准附着冷却）；'
               '降低敌人攻击力的减益不模拟（引擎不模拟敌方伤害）',
     'implementation': 'gi_simulator.skills.aloy.mechanics:build_effects'},
    {'id': 'character:aloy.coil', 'name': f'{SKILL_NAME}·{COIL_TERM}', 'phase': 'after_hit / buffs / battle adapter',
     'snapshot': 'live',
     'condition': '冰尘弹或冷冻炸弹命中敌人，且未处于冰驰状态、不在 0.1 秒（6 帧）线圈获取冷却中',
     'effect': '获得 1 层线圈（1～3 层按战技等级提高普通攻击伤害，命中时实时读取）；'
               '集满 4 层时清除全部线圈并进入冰驰；退场 30 秒后清除未转化的线圈',
     'implementation': 'gi_simulator.skills.aloy.mechanics:after_hit'},
    {'id': 'character:aloy.rushing_ice', 'name': f'{SKILL_NAME}·{RUSHING_ICE_TERM}',
     'phase': 'before_hit / buffs / battle adapter',
     'snapshot': 'live',
     'condition': '集满 4 层线圈后进入冰驰状态，持续 10 秒（退场不解除）',
     'effect': '将埃洛伊普通攻击转为冰元素伤害（1U、标准附着冷却，放箭帧判定）并按战技等级提高普通攻击伤害（命中时实时读取）；'
               '期间无法获得新的线圈层数',
     'implementation': 'gi_simulator.skills.aloy.mechanics:before_hit'},
    {'id': 'character:aloy.aimed', 'name': f'{NORMAL_NAME}·瞄准射击', 'phase': 'action / battle adapter',
     'condition': '重击瞄准射击（hold=0 物理瞄准；hold=1 满蓄力冰箭，支持 travel 参数）',
     'effect': '满蓄力冰箭于第 86 帧放箭锁面板、86 + travel 帧命中，造成 1U 冰元素重击伤害（无附着冷却）；弱点必暴不模拟',
     'implementation': 'gi_simulator.skills.aloy.mechanics:build_effects'},
    {'id': 'character:aloy.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发（消耗 40 能量、冷却 12 秒）',
     'effect': '第 0 帧锁面板，第 100 帧造成 2U 冰元素范围爆发伤害（标准附着冷却）',
     'implementation': 'gi_simulator.skills.aloy.mechanics:build_effects'},
    {'id': 'character:aloy.a1', 'name': A1_NAME, 'phase': 'after_hit',
     'condition': '突破一，埃洛伊获得冰尘雪野的线圈效果（包含触发冰驰的第 4 层）',
     'effect': '埃洛伊攻击力提高 16%，队伍中其他角色攻击力提高 8%，持续 10 秒（可锁面板）',
     'implementation': 'gi_simulator.skills.aloy.mechanics:after_hit'},
    {'id': 'character:aloy.a4', 'name': A4_NAME, 'phase': 'buffs / battle adapter',
     'condition': '突破四，埃洛伊处于冰尘雪野的冰驰状态下',
     'effect': '进入冰驰时即获得 1 层（3.5% 冰元素伤害加成），此后每 1 秒（60 帧）额外提升 3.5%，至多 10 层（35%，可锁面板）',
     'implementation': 'gi_simulator.skills.aloy.mechanics:collect_buffs'},
    {'id': 'character:aloy.expire', 'name': '埃洛伊状态到期', 'phase': 'expiry',
     'condition': '线圈获取冷却、退场 30 秒线圈清除或冰驰状态到期',
     'effect': '复位线圈冷却、清除线圈或结束冰驰并清空突破四层数',
     'implementation': 'gi_simulator.skills.aloy.mechanics:expire'},
    {'id': 'character:aloy.talent_levels', 'name': '队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；普攻或战技受队伍天赋加成（埃洛伊无可用命座，不因命座加级）',
     'effect': '计入队伍普攻/战技等级加成，总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.aloy.definition:talent_level'},
)
