"""梦见月瑞希：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import YUMEMIZUKIMIZUKI
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = YUMEMIZUKIMIZUKI.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(YUMEMIZUKIMIZUKI, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'anemo', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'anemo', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'anemo', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'anemo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'anemo', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'plunge'),
    # 秋沙歌枕巡礼：施放时的一次范围伤害与梦浮状态下的持续攻击。
    'skill': DamageComponent('combat2', 'param4', 'anemo', 'attack', 'skill'),
    'cloud': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    # 安乐秘汤疗法：施放伤害与梦见风名物点心爆炸的梦念冲击波。
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'snack': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param5'),
    'swirl_bonus_per_mastery': ('combat2', 'param2'),          # 每 100 点精通提升扩散伤害的比例（0.18 = 18%）
    'skill_cooldown': ('combat2', 'param3'),
    'dreamdrifter_duration': ('combat2', 'param5'),
    'stellar_swirl_bonus_per_mastery': ('combat2', 'param6'),  # 每 100 点精通提升星扩散伤害的比例
    'snack_heal_mastery': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
    'burst_duration': ('combat3', 'param6'),
    'snack_heal_flat': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '秋沙歌枕巡礼'
BURST_NAME = '安乐秘汤疗法'
A1_NAME = '名月浮声'
A4_NAME = '昼想夜梦'
TALENT_NAMES = {
    'combat1': '梦我梦心',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
C1_NAME = '宿雾若水遥'
C2_NAME = '缠忆君影梦相见'
C4_NAME = '泉轻流花暖'
C6_NAME = '慕念萦心间'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
DREAMDRIFTER_TERM = '梦浮'
SNACK_TERM = '梦见风名物点心'
SHOCKWAVE_TERM = '梦念冲击波'
C1_TERM = '二十三夜待'
TERMS = {
    DREAMDRIFTER_TERM: ('talents', 'combat2'),
    SNACK_TERM: ('talents', 'combat3'),
    SHOCKWAVE_TERM: ('talents', 'combat3'),
    C1_TERM: ('constellations', 'c1'),
}

# 描述与上游常量；validation.py 核对。
DREAMDRIFTER_DURATION = 5.0
SKILL_COOLDOWN = 15.0
BURST_DURATION = 12.0
BURST_COOLDOWN = 15.0
SNACK_HP_THRESHOLD = 70           # 拾取者生命值高于 70% 时爆炸，否则治疗
SNACK_SELF_HEAL_BONUS = 100       # 梦见月瑞希自己拾取并触发治疗时，治疗量提升 100%
A1_EXTENSION = 2.5
A1_ICD = 0.3
A1_MAX_EXTENSIONS = 2
A4_MASTERY = 100
A4_DURATION = 4.0
C1_INTERVAL = 3.5
C1_DURATION = 3.0
C1_SWIRL_RATIO = 1100             # 扩散：梦见月瑞希元素精通的 1100%
C1_STELLAR_RATIO = 550            # 星扩散：元素精通的 550%
C2_BONUS_PER_MASTERY = 0.04       # 每点元素精通提供 0.04% 火/水/冰/雷元素伤害加成
C4_ENERGY = 5.0
C4_TIMES = 4
C6_CRIT_RATE = 30
C6_CRIT_DAMAGE = 100
C6_STELLAR_CRIT_RATE = 10
C6_STELLAR_CRIT_DAMAGE = 20

# 本地数据未给出、按 gcsim 取值：
# - 突破四每 0.3 秒至多触发一次；gcsim 先进入间隔再判断元素，其他队员的风/岩/草/物理攻击命中也会占用这次间隔。
A4_ICD = 0.3
C2_ELEMENTS = ('pyro', 'hydro', 'cryo', 'electro')
A4_ELEMENTS = ('pyro', 'hydro', 'cryo', 'electro')

# 按帧战斗（gcsim）：
# - 普攻 3 段：第 7 / 19 / 37 帧出手锁面板，弹体飞行 10 帧后命中（可用 normal[travel=N] 调整），1U 标准附着冷却。
# - 重击：从空闲状态施放第 39 帧命中；上一动作的动画尚未结束时（gcsim 非 Idle 状态）省去 14 帧前摇。
# - 元素战技：第 0 帧锁面板并进入 5 秒（300 帧）梦浮状态，第 2 帧造成 1U 风元素战技伤害（无附着冷却）；
#   第 23 帧进入 15 秒冷却。梦浮期间每 44 帧发射一次持续攻击（首次第 18 帧，使用施放时锁定的面板），
#   飞行 30 帧命中（skill[travel=N] 调整为 0～120 帧；skill[skip_ticks=N] 将首次发射推迟 N×15 帧），
#   1U 风元素战技伤害，附着冷却组 1.2 秒内只附着第一次（gcsim ICDGroupMizukiSkill）。
#   战技伤害（施放与持续攻击）命中时产 1 个风元素微粒，每 0.5 秒至多一次，每次施放至多 4 个。
#   梦浮期间只能冲刺、行走、切人、施放元素爆发或再次施放元素战技（结束梦浮，不进冷却，衔接帧同施放）。
# - 元素爆发：第 1 帧进 15 秒冷却，第 4 帧扣 60 能量，第 93 帧造成 2U 风元素爆发伤害（无附着冷却）；
#   自第 93 帧起每 90 帧生成 1 枚梦见风名物点心，共 8 枚（第 183～813 帧）。单目标点心生成在角色与敌人之间，
#   生成 18 帧后由当前场上角色拾取（burst[pickup=0] 表示不拾取，240 帧后自行爆炸）；梦念冲击波按生成时锁定的面板
#   造成 1U 风元素爆发伤害（标准附着冷却）。
# - 突破一 / 突破四间隔 0.3 秒；一命首次在施放后第 4 帧施加二十三夜待，此后每 210 帧一次（梦浮期间）。
NORMAL_TRAVEL = 10
CHARGED_WINDUP = 14
CLOUD_FIRST = 18
CLOUD_INTERVAL = 44
CLOUD_TRAVEL = 30
CLOUD_TRAVEL_MAX = 120
SKIP_TICK_FRAMES = 15
SKILL_PARTICLES = 4
PARTICLE_ICD_FRAMES = 30
C1_FIRST_FRAME = 4
C1_INTERVAL_FRAMES = 210
SNACK_PICKUP_FRAME = 18
SNACK_EXPIRY_FRAME = 240
NORMAL_PARAMS = frozenset(('travel',))
SKILL_PARAMS = frozenset(('travel', 'skip_ticks'))
BURST_PARAMS = frozenset(('pickup',))
# 梦浮状态最长持续时间（含突破一两次延长），用于持续攻击周期的上限。
CLOUD_PERIOD_SECONDS = DREAMDRIFTER_DURATION + A1_EXTENSION * A1_MAX_EXTENSIONS + 1

MECHANISMS = (
    {'id': 'character:yumemizukimizuki.skill', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
     'condition': '施放元素战技（第 0 帧锁面板，进入持续 5 秒的梦浮状态；退场或再次施放元素战技时结束）',
     'effect': '造成 1U 风元素范围伤害；梦浮期间每 44 帧发射持续攻击（飞行 30 帧，按施放时面板造成 1U 风元素战技伤害，'
               '1.2 秒附着冷却组）；战技伤害命中每 0.5 秒产 1 个风元素微粒，每次施放至多 4 个；'
               '梦浮期间不能普攻、重击、下落攻击与跳跃，再次施放元素战技只结束梦浮',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:build_effects'},
    {'id': 'character:yumemizukimizuki.swirl_bonus', 'name': f'{DREAMDRIFTER_TERM}·扩散增伤', 'phase': 'prepare_reaction_damage',
     'condition': '梦浮状态下，队伍中任意角色触发扩散或星扩散造成伤害',
     'effect': '扩散伤害提升「战技等级比例 × 梦见月瑞希元素精通 / 100」，星扩散按星扩散比例提升；伤害时读取实时元素精通',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:prepare_reaction_damage'},
    {'id': 'character:yumemizukimizuki.burst', 'name': BURST_NAME, 'phase': 'action / periodic',
     'condition': '施放元素爆发（第 93 帧命中，之后每 1.5 秒生成 1 枚梦见风名物点心，共 8 枚）',
     'effect': '造成 2U 风元素爆发伤害；点心在生成 18 帧后被当前场上角色拾取：生命值高于 70% 时爆炸造成 1U 梦念冲击波伤害'
               '（生成时锁面板），否则按元素精通治疗拾取者（梦见月瑞希自己拾取时治疗量 +100%）；burst[pickup=0] 时 4 秒后自行爆炸',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:snack_effects'},
    {'id': 'character:yumemizukimizuki.a1', 'name': A1_NAME, 'phase': 'on_event',
     'condition': '突破一，梦见月瑞希在梦浮状态下触发扩散或星扩散（每 0.3 秒至多一次，每次梦浮至多两次）',
     'effect': '梦浮持续时间延长 2.5 秒',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:on_event'},
    {'id': 'character:yumemizukimizuki.a4', 'name': A4_NAME, 'phase': 'on_party_damage / on_reaction_damage',
     'condition': '突破四，梦浮状态下其他队员的火/水/冰/雷元素攻击（含其触发的剧变反应伤害）命中敌人（每 0.3 秒至多一次，按 gcsim）',
     'effect': '梦见月瑞希元素精通 +100，持续 4 秒',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:trigger_a4'},
    {'id': 'character:yumemizukimizuki.c1', 'name': C1_NAME, 'phase': 'battle adapter / prepare_reaction_damage',
     'condition': '一命，梦浮状态下每 3.5 秒对敌人施加 3 秒的二十三夜待（记录施加时的元素精通）；敌人受到扩散或星扩散（风元素部分）伤害时移除',
     'effect': '此次扩散伤害提升元素精通的 1100%，星扩散提升 550%（附加基础伤害）',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:prepare_reaction_damage'},
    {'id': 'character:yumemizukimizuki.c2', 'name': C2_NAME, 'phase': 'buffs',
     'condition': '二命，进入梦浮状态时（按本地描述取进入时的元素精通）',
     'effect': '梦浮期间其他队员火、水、冰、雷元素伤害加成提升「元素精通 × 0.04%」',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:collect_buffs'},
    {'id': 'character:yumemizukimizuki.c4', 'name': C4_NAME, 'phase': 'action',
     'condition': '四命，拾取梦见风名物点心',
     'effect': '同时造成伤害与治疗，并为梦见月瑞希恢复 5 点元素能量（每次元素爆发至多 4 次）',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:snack_effects'},
    {'id': 'character:yumemizukimizuki.c6', 'name': C6_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '六命，梦浮状态下队伍中角色触发扩散或星扩散',
     'effect': '扩散伤害可以暴击（暴击率固定 30%、暴击伤害固定 100%）；星扩散暴击率 +10%、暴击伤害 +20%',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:prepare_reaction_damage'},
    {'id': 'character:yumemizukimizuki.expire', 'name': '梦见月瑞希状态到期', 'phase': 'expiry',
     'condition': '梦浮、二十三夜待或突破一/突破四间隔到期',
     'effect': '清除或复位对应状态',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.mechanics:expire'},
    {'id': 'character:yumemizukimizuki.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或战技受队伍天赋加成',
     'effect': '战技在 3 命提升三级；爆发在 5 命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.yumemizukimizuki.definition:talent_level'},
)
