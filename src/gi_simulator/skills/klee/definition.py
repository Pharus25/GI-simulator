"""可莉：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import KLEE

CHARACTER_ID = KLEE.character_id
ENERGY_MAX = 60
CONSTELLATION_ID = 2901

NORMAL_NAME = '砰砰'
SKILL_NAME = '蹦蹦炸弹'
BURST_NAME = '轰轰火花'
A1_NAME = '砰砰礼物'
A4_NAME = '火花无限'
C1_NAME = '连环轰隆'
C2_NAME = '破破弹片'
C4_NAME = '一触即发'
C6_NAME = '火力全开'
SPARK_NAME = '爆裂火花'
MINE_NAME = '诡雷'

TALENT_NAMES = {'combat1': NORMAL_NAME, 'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TERMS = {SPARK_NAME: ('talents', 'passive1'), MINE_NAME: ('talents', 'combat2')}

# 描述中的数值；业务代码只引用这些名称。
SKILL_CHARGES = 2
SKILL_COOLDOWN = 20
MINE_DURATION = 15
BURST_DURATION = 10
BURST_COOLDOWN = 15
A1_CHANCE = 0.5
A1_CHARGED_BONUS = 50
A4_ENERGY = 2
C1_RATIO = 1.2
C2_DEFENSE_SHRED = 23
C2_DURATION = 10
C4_MULTIPLIER = 555
C6_ENERGY = 3
C6_ENERGY_INTERVAL = 3
C6_PYRO_BONUS = 10
C6_DURATION = 25

# 按帧战斗（gcsim）：
# - 普通攻击三段默认飞行 10 帧（normal[travel=N]），钝击 1U 火，与蹦蹦炸弹弹跳和诡雷共用附着冷却（klee.fire）；
#   在冲刺、战技、爆发后立即接普攻一段有 9 帧延迟；一、二段被战技、爆发、冲刺、跳跃提前取消时在取消帧出手并锁面板。
# - 重击默认飞行 10 帧（charged_attack[travel=N]），钝击 1U 火，无附着冷却；在普攻一/二段或战技后省去 14 帧前摇；
#   于 61 帧（省前摇时 47 帧）锁面板并检查消耗爆裂火花（伤害 +50%，体力不模拟）。
# - 蹦蹦炸弹初始 2 次可用（冷却 20 秒，第 33 帧起算），施放第 0 帧锁面板；默认命中 1 次弹跳（71/111/140 帧，前两跳
#   1U 钝击、第三跳 2U 钝击，首次弹跳命中产 4 个火微粒）与 2 枚诡雷（默认第 240 帧，1U 非钝击）；参数
#   skill[bounce=N,mine=M,mine_delay=F,release=0|1]，release=0 为战技接爆发取消（仅触发施放事件、不耗冷却也不造成伤害）。
# - 轰轰火花第 9 帧进入 15 秒冷却，第 12 帧消耗 60 能量，第 100 帧锁面板；持续至第 746 帧（146+600，退场即结束），
#   于 186/294/401/503/610/718 帧各发动 1 波（每波三段 0/+12/+24 帧：1 次、1+30% 几率 1 次、1+50% 几率 1 次，各 1U 火，
#   共用爆发附着冷却 klee.burst）。
# - 突破一：普攻或弹跳命中时 50% 几率赋予爆裂火花（持续 30 秒，已有时不刷新），触发成功才进入 5 秒冷却。
# - 突破四：重击暴击为全队恢复 2 点能量（0.6 秒冷却）。
# - 一命：普攻出手、重击、战技第 33 帧与爆发施放时按递增概率（初始 0%、失败 +8%、触发后重置 10%）召唤 120% 爆发倍率的
#   火花攻击（与爆发共用附着冷却，触发时锁面板）。
# - 二命：诡雷命中降低敌人防御力 23%，持续 10 秒（本地数据 23%；gcsim 为 23.3%）。
# - 四命：轰轰火花期间退场引发 555% 攻击力火元素范围伤害（2U 火，无附着冷却，不属普/重/战/爆伤害类型）。
# - 六命：轰轰火花施放后 25 秒全队火伤 +10%；持续期间每 3 秒（326/506/686 帧）为除可莉外全队恢复 3 点能量。
NORMAL_TRAVEL_DEFAULT = 10
NORMAL_BASE_HITMARKS = {'normal_attack_1': 16, 'normal_attack_2': 23, 'normal_attack_3': 37}
NORMAL_LAG_FRAMES = 9
EARLY_CANCEL_CATEGORIES = frozenset({'skill', 'burst', 'dash', 'jump'})
CHARGE_HITMARK = 76
CHARGE_SNAPSHOT_FRAME = 61
CHARGE_WINDUP_FRAMES = 14
PLUNGE_COLLISION_HITMARK = 41
SKILL_BOUNCE_HITMARKS = (71, 111, 140)
SKILL_COOLDOWN_DELAY = 33
SKILL_CANCEL_BURST_FRAME = 5
SKILL_DEFAULT_BOUNCE = 1
SKILL_MAX_BOUNCE = 3
SKILL_DEFAULT_MINE = 2
SKILL_MAX_MINE = 8
SKILL_DEFAULT_MINE_DELAY = 240
SKILL_PARTICLES = 4
BURST_START_FRAMES = 146
BURST_TOTAL_FRAMES = BURST_DURATION * 60 + BURST_START_FRAMES
BURST_SNAPSHOT_FRAME = 100
BURST_WAVE_HITMARKS = (186, 294, 401, 503, 610, 718)
BURST_SUBWAVE_2_DELAY = 12
BURST_SUBWAVE_3_DELAY = 24
BURST_SUBWAVE_2_EXTRA_CHANCE = 0.3
BURST_SUBWAVE_3_EXTRA_CHANCE = 0.5
C6_ENERGY_FRAMES = (BURST_START_FRAMES + 180, BURST_START_FRAMES + 360, BURST_START_FRAMES + 540)
A1_ICD_FRAMES = 5 * 60
A1_SPARK_DURATION = 30
A4_ICD = 0.6
C1_BASE_CHANCE = 0.1
C1_FAIL_STEP = 0.08

TRAVEL_PARAMS = frozenset({'travel'})
PLUNGE_PARAMS = frozenset({'collision'})
SKILL_PARAMS = frozenset({'bounce', 'mine', 'mine_delay', 'release'})

DEFINITION = CharacterDefinition.for_character(KLEE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'pyro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'pyro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'pyro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'pyro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'pyro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'pyro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'pyro', 'attack', 'plunge'),
    'skill_bounce': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
    'skill_mine': DamageComponent('combat2', 'param4', 'pyro', 'attack', 'skill'),
    'burst_spark': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    'c1_spark': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst', ratio=C1_RATIO, name=C1_NAME),
    'c4_explosion': DamageComponent(None, None, 'pyro', 'attack', None, fixed_multiplier=C4_MULTIPLIER, name=C4_NAME),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param5'),
    'mine_duration': ('combat2', 'param5'),
    'skill_cooldown': ('combat2', 'param6'),
    'burst_cooldown': ('combat3', 'param2'),
    'burst_energy': ('combat3', 'param3'),
    'burst_duration': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

MECHANISMS = (
    {'id': 'character:klee.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技（初始 2 次可用，冷却 20 秒；支持 bounce / mine / mine_delay / release 参数）',
     'effect': '施放时锁面板，按参数结算至多 3 次弹跳与至多 8 枚诡雷的火元素伤害；首次弹跳命中产 4 个火微粒；release=0 时仅触发施放事件供接爆发取消',
     'implementation': 'gi_simulator.skills.klee.mechanics:build_effects'},
    {'id': 'character:klee.burst', 'name': BURST_NAME, 'phase': 'action / battle',
     'condition': '施放元素爆发（冷却 15 秒，消耗 60 能量）',
     'effect': '开启轰轰火花状态（持续至第 746 帧，退场即结束），第 100 帧锁面板并在 6 个波次各造成 3～5 次火元素爆发伤害',
     'implementation': 'gi_simulator.skills.klee.mechanics:build_effects'},
    {'id': 'character:klee.a1', 'name': A1_NAME, 'phase': 'before_hit / battle',
     'condition': '突破一，普通攻击或蹦蹦炸弹弹跳命中（触发成功进 5 秒冷却）',
     'effect': '50% 几率获得持续 30 秒的爆裂火花（已有时不刷新）；下次重击消耗爆裂火花，伤害提升 50%（体力不模拟）',
     'implementation': 'gi_simulator.skills.klee.mechanics:before_own_hit'},
    {'id': 'character:klee.a4', 'name': A4_NAME, 'phase': 'after_hit',
     'condition': '突破四，可莉的重击造成暴击（0.6 秒冷却）',
     'effect': '为队伍中所有角色恢复 2 点元素能量',
     'implementation': 'gi_simulator.skills.klee.mechanics:after_own_hit'},
    {'id': 'character:klee.c1', 'name': C1_NAME, 'phase': 'battle / action',
     'condition': '一命，普攻、重击、战技或爆发时按递增概率触发（初始 0%、失败 +8%、触发后重置 10%）',
     'effect': '触发时锁面板，造成相当于轰轰火花 120% 的火元素爆发伤害（与爆发共用附着冷却）',
     'implementation': 'gi_simulator.skills.klee.battle:battle_adapter'},
    {'id': 'character:klee.c2', 'name': C2_NAME, 'phase': 'after_hit',
     'condition': '二命，蹦蹦炸弹的诡雷命中敌人',
     'effect': '使敌人防御力降低 23%，持续 10 秒',
     'implementation': 'gi_simulator.skills.klee.mechanics:after_own_hit'},
    {'id': 'character:klee.c4', 'name': C4_NAME, 'phase': 'battle / action',
     'condition': '四命，轰轰火花持续期间退场',
     'effect': '结束轰轰火花并立即引发 555% 攻击力的火元素范围伤害（2U 火，无附着冷却）',
     'implementation': 'gi_simulator.skills.klee.battle:battle_adapter'},
    {'id': 'character:klee.c6', 'name': C6_NAME, 'phase': 'action / battle',
     'condition': '六命，施放轰轰火花及处于轰轰火花持续期间',
     'effect': '施放后 25 秒内全队获得 10% 火元素伤害加成；持续期间每 3 秒为除可莉外的全队角色恢复 3 点元素能量',
     'implementation': 'gi_simulator.skills.klee.mechanics:build_effects'},
    {'id': 'character:klee.expire', 'name': '可莉状态到期', 'phase': 'expiry',
     'condition': '爆裂火花、轰轰火花或突破四冷却到期',
     'effect': '清除对应状态或重置冷却',
     'implementation': 'gi_simulator.skills.klee.mechanics:expire_klee'},
    {'id': 'character:klee.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或天赋受队伍等级加成',
     'effect': '战技在 3 命提升三级；爆发在 5 命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.klee.definition:talent_level'},
)
