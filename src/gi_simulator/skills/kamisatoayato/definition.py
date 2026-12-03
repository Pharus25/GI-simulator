"""神里绫人：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import KAMISATOAYATO
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = KAMISATOAYATO.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(KAMISATOAYATO, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'shunsuiken_1': DamageComponent('combat2', 'param1', 'hydro', 'attack', 'normal'),
    'shunsuiken_2': DamageComponent('combat2', 'param2', 'hydro', 'attack', 'normal'),
    'shunsuiken_3': DamageComponent('combat2', 'param3', 'hydro', 'attack', 'normal'),
    'water_illusion': DamageComponent('combat2', 'param6', 'hydro', 'attack', 'skill'),
    'bloomwater_blade': DamageComponent('combat3', 'param1', 'hydro', 'attack', 'burst'),
    'c6_shunsuiken': DamageComponent(
        'combat2', 'param1', 'hydro', 'attack', 'normal',
        fixed_multiplier=450.0, name='滥觞无底·瞬水剑',
    ),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param7'),
    'skill_duration': ('combat2', 'param4'),
    'namisen_hp_ratio': ('combat2', 'param5'),
    'illusion_duration': ('combat2', 'param7'),
    'skill_cooldown': ('combat2', 'param8'),
    'burst_normal_bonus': ('combat3', 'param2'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '神里流·镜花'
BURST_NAME = '神里流·水囿'
A1_NAME = '神里流·清泷绕峰'
A4_NAME = '神里流·破月渐盈'
TALENT_NAMES = {
    'combat1': '神里流·转',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
C1_NAME = '镜华风姿'
C2_NAME = '世有源泉'
C4_NAME = '不厌细流'
C6_NAME = '滥觞无底'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TAKIMEGURI_TERM = '泷廻鉴花'
SHUNSUIKEN_TERM = '瞬水剑'
NAMISEN_TERM = '浪闪'
ILLUSION_TERM = '水影'
BLOOMWATER_TERM = '水花剑'
TERMS = {
    TAKIMEGURI_TERM: ('talents', 'combat2'),
    SHUNSUIKEN_TERM: ('talents', 'combat2'),
    NAMISEN_TERM: ('talents', 'combat2'),
    ILLUSION_TERM: ('talents', 'combat2'),
    BLOOMWATER_TERM: ('talents', 'combat3'),
}

# 描述与上游常量；validation.py 核对。
SKILL_DURATION = 6.0
ILLUSION_DURATION = 6.0
SKILL_COOLDOWN = 12.0
NAMISEN_BASE_MAX = 4
NAMISEN_STACK_ICD = 0.1
BURST_DURATION = 18.0
BURST_COOLDOWN = 20.0
A1_INITIAL_STACKS = 2
A4_ENERGY_THRESHOLD = 40.0
A4_ENERGY_GAIN = 2.0
A4_INTERVAL = 1.0
C1_HP_THRESHOLD = 50
C1_DAMAGE_BONUS = 40.0
C2_MAX_STACKS = 5
C2_MIN_STACKS = 3
C2_HP_BONUS = 50.0
C4_ATTACK_SPEED = 15.0
C4_DURATION = 15.0
C6_EXTRA_STRIKES = 2
C6_ATK_RATIO = 450.0

# 按帧战斗（gcsim）：
# - 元素战技：第 0 帧进 12 秒（720 帧）冷却并开启 6 秒（360 帧）泷廻鉴花状态（退场解除），
#   突破一立即获 2 层浪闪；水影默认第 35 帧破裂（可用 skill[illusion_delay=N] 调整，夹于 35～360 帧），
#   造成 1U 水元素战技伤害（标准附着冷却，破裂帧实时读取面板）并由突破一将浪闪叠至上限。
# - 瞬水剑：3 段循环（第 0 帧锁面板并读取浪闪层数与生命值上限，第 5 帧命中，23 帧衔接受攻速缩短，
#   1U 水元素普通攻击伤害、标准附着冷却）；命中产 1 个水元素微粒、50% 几率 2 个（1.9 秒 / 114 帧间隔），
#   并叠 1 层浪闪；六命在施放战技后的首次瞬水剑命中触发 2 次额外瞬水剑（分别于命中后 20 / 22 帧以实时面板命中，
#   450% 攻击力、1U 无附着冷却、不吃浪闪、不产球）。
# - 元素爆发：第 0 帧进 20 秒（1200 帧）冷却（四命同时赋予全队 15% 普攻攻速 15 秒），第 5 帧扣 80 能量，
#   第 101 帧锁面板并开始每 30 帧（0.5 秒）一跳共 36 跳水花剑（每跳延迟 38 帧命中，1U 水元素爆发伤害、标准附着冷却），
#   每跳同时立即为当时场上角色刷新 90 帧（1.5 秒）普通攻击增伤（命中时读取，对应 gcsim AttackMod）。
#   单目标时水花剑命中标记敌人 1.45 秒（87 帧）：每 3 跳第 1 跳必中，其余 2 跳随机落在 1.5～9.5 米圆环内，
#   按敌人碰撞圆（水花剑半径 2.5 + 敌人半径 2，敌人距中心 2.4 米）占圆环面积比例
#   (4.5² − 1.5²) / (9.5² − 1.5²) = 9/44 命中。
# - 突破四：开局后台或退场 60 帧后，处于后台且能量低于 40 点时每 60 帧恢复 2 点元素能量。
# - 下落攻击：gcsim 碰撞伤害固定在低空下落命中前 6 帧（第 39 帧）。
DEFAULT_ILLUSION_DELAY = 35
MAX_ILLUSION_DELAY = 360
PARTICLE_ICD_FRAMES = 114
PARTICLE_EXTRA_CHANCE = 0.5
BURST_START = 101
BURST_TICK_INTERVAL = 30
BURST_TICK_COUNT = 36
BURST_BUFF_LINGER_FRAMES = 90
BURST_BUFF_DURATION = BURST_BUFF_LINGER_FRAMES / 60
BURST_MARK_CYCLE = 3
BURST_RANDOM_HIT = 9 / 44
A4_INTERVAL_FRAMES = 60
C6_FIRST_DELAY = 20
C6_STRIKE_GAP = 2
PLUNGE_COLLISION_FRAME = 39
SKILL_PARAMS = frozenset(('illusion_delay',))
PLUNGE_PARAMS = frozenset(('collision',))

MECHANISMS = (
    {'id': 'character:kamisatoayato.skill', 'name': SKILL_NAME, 'phase': 'action / after_damage_phase / battle adapter',
     'condition': '施放元素战技进入泷廻鉴花状态（持续 6 秒，退场解除；期间无法施放重击与下落攻击）',
     'effect': '将普通攻击转为 3 段水元素范围伤害的瞬水剑（无法被附魔覆盖，1U、标准附着冷却，命中每 1.9 秒产 1～2 个水元素微粒）；'
               '同时留下的水影于延迟后（默认 35 帧，可由 skill[illusion_delay=N] 设为 35～360 帧）破裂造成 1U 水元素战技伤害',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:build_effects'},
    {'id': 'character:kamisatoayato.namisen', 'name': NAMISEN_TERM, 'phase': 'before_hit / after_hit',
     'condition': '泷廻鉴花期间瞬水剑攻击命中敌人（每 0.1 秒至多叠加 1 层，初始上限 4 层，二命 5 层；泷廻鉴花结束时消失）',
     'effect': '按当前浪闪层数与神里绫人生命值上限（战技等级倍率 × 层数）提升瞬水剑的基础伤害值（不影响六命额外瞬水剑）',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:before_hit'},
    {'id': 'character:kamisatoayato.burst', 'name': BURST_NAME, 'phase': 'action / periodic / battle adapter',
     'condition': '施放元素爆发展开清净之园囿（第 101 帧锁面板，每 0.5 秒降下水花剑，共 36 跳，延迟 38 帧命中）',
     'effect': '每枚水花剑造成 1U 水元素爆发伤害（标准附着冷却）；单目标每 3 跳第 1 跳必中，其余按圆环面积比例 9/44 命中',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:bloomwater_tick'},
    {'id': 'character:kamisatoayato.burst_buff', 'name': f'{BURST_NAME}·普通攻击增伤', 'phase': 'periodic',
     'snapshot': 'live',
     'condition': '水囿领域存在期间，每 0.5 秒为当前场上角色刷新增益（持续 1.5 秒 / 90 帧）',
     'effect': '提高场上角色的普通攻击伤害（按爆发等级 11%～20%），命中时读取',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:bloomwater_tick'},
    {'id': 'character:kamisatoayato.a1', 'name': A1_NAME, 'phase': 'action / after_damage_phase',
     'condition': '突破一，施放神里流·镜花或水影破裂时',
     'effect': '施放后立即获得 2 层浪闪；水影破裂时（处于泷廻鉴花状态下）获得等同于叠加上限（4 / 5 层）的浪闪',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:after_damage_phase'},
    {'id': 'character:kamisatoayato.a4', 'name': A4_NAME, 'phase': 'battle adapter',
     'condition': '突破四，神里绫人处于队伍后台且元素能量低于 40 点',
     'effect': '每 1 秒（60 帧）为神里绫人恢复 2 点元素能量',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:a4_energy_event'},
    {'id': 'character:kamisatoayato.c1', 'name': C1_NAME, 'phase': 'before_hit', 'snapshot': 'live',
     'condition': '一命，瞬水剑（含六命额外瞬水剑）命中生命值低于或等于 50% 的敌人（由 KamisatoayatoState.c1_enemy_below_half 显式声明，默认关闭）',
     'effect': '造成的伤害提升 40%',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:before_hit'},
    {'id': 'character:kamisatoayato.c2', 'name': C2_NAME, 'phase': 'buffs',
     'condition': '二命，浪闪叠加上限提升至 5 层；处于泷廻鉴花状态且至少拥有 3 层浪闪',
     'effect': '神里绫人的生命值上限提升 50%',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:collect_buffs'},
    {'id': 'character:kamisatoayato.c4', 'name': C4_NAME, 'phase': 'action / battle adapter',
     'condition': '四命，施放神里流·水囿后 15 秒内',
     'effect': '队伍中所有角色普通攻击的攻击速度提升 15%',
     'implementation': 'gi_simulator.skills.kamisatoayato.battle:battle_adapter'},
    {'id': 'character:kamisatoayato.c6', 'name': C6_NAME, 'phase': 'after_hit / battle adapter',
     'condition': '六命，施放神里流·镜花后神里绫人处于场上并以瞬水剑首次命中敌人',
     'effect': '追加 2 次额外瞬水剑攻击（分别于命中后 20 / 22 帧命中），各自造成 450% 攻击力的 1U 水元素普通攻击伤害（无附着冷却、不受浪闪增益、不产球）',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:after_hit'},
    {'id': 'character:kamisatoayato.expire', 'name': '神里绫人状态到期', 'phase': 'expiry',
     'condition': '泷廻鉴花、浪闪叠层间隔、水囿领域或四命攻速窗口到期',
     'effect': '清除或复位对应状态',
     'implementation': 'gi_simulator.skills.kamisatoayato.mechanics:expire'},
    {'id': 'character:kamisatoayato.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或普攻/战技受队伍天赋加成',
     'effect': '战技在 3 命提升三级；爆发在 5 命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.kamisatoayato.definition:talent_level'},
)
