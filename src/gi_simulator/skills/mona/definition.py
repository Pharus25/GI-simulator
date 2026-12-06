"""莫娜：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import MONA

CHARACTER_ID = MONA.character_id
ENERGY_MAX = 60
CONSTELLATION_ID = 4101

NORMAL_NAME = '因果点破'
SKILL_NAME = '水中幻愿'
DASH_NAME = '虚实流动'
BURST_NAME = '星命定轨'
A1_NAME = '「老太婆来抓我啊！」'
A4_NAME = '「托付于命运吧！」'
C1_NAME = '沉没的预言'
C2_NAME = '星月的连珠'
C4_NAME = '灭绝的预言'
C6_NAME = '厄运的修辞'
PHANTOM_NAME = '虚影'
BUBBLE_NAME = '泡影'
OMEN_NAME = '星异'

TALENT_NAMES = {'combat1': NORMAL_NAME, 'combat2': SKILL_NAME, 'combatsp': DASH_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TERMS = {PHANTOM_NAME: ('talents', 'combat2'), BUBBLE_NAME: ('talents', 'combat3'), OMEN_NAME: ('talents', 'combat3')}

# 描述中的数值；业务代码只引用这些名称。
SKILL_COOLDOWN = 12
BURST_COOLDOWN = 15
BUBBLE_DURATION = 8
A1_DELAY_SECONDS = 2
A1_RATIO = 0.5
A4_ER_TO_HYDRO = 0.2
C1_REACTION_BONUS = 15
C1_DURATION = 8
C2_CHANCE = 0.2
C2_ICD = 5
C4_CRIT_RATE = 15
C6_BONUS_PER_STACK = 60
C6_MAX_STACKS = 3
C6_DURATION = 8

# 按帧战斗（gcsim，非魔女会版本，对应本地数据）：
# - 普攻四段（11/14/25/27 帧），1U 水，共用附着冷却 mona.water；重击（第 66 帧，1U 水，无附着冷却），
#   处于非待机/切人动画中省去 14 帧前摇。
# - 替代冲刺虚实流动（dash / dash[f=N]，默认 f=0）：第 20+f 帧 0 伤害 1U 水（mona.dash）；持续移动满 2 秒
#   （每 120 帧）触发突破一自动虚影，2 秒后（+120 帧）造成 50% 爆裂倍率的 1U 水战技伤害（无附着冷却，不产球）；
#   六命在虚实流动中第 59 帧起每 60 帧叠加 1 层（至多 3 层，刷新 8 秒），每层重击增伤 +60%，重击命中后清零。
# - 水中幻愿（skill 点按 / skill_hold 或 skill[hold=1] 长按）：冷却 12 秒（第 24 帧起算），施放第 0 帧锁面板，
#   4 次持续伤害（点按 86/145/204/263 帧，长按 101/160/219/278 帧，各 1U 水共用 mona.skill）+ 1 次爆裂
#   （点按 329 / 长按 344 帧，1U 水无附着冷却，命中产 3 个水微粒、33% 几率 4 个，1 秒冷却）。
# - 星命定轨：第 0 帧进 15 秒冷却、第 5 帧扣 60 能量，第 107 帧 0 伤害 1U 水施加持续 8 秒（480 帧）的泡影；
#   泡影或星异存在期间全队命中实时获得星异伤害加成（按爆发天赋等级 42%～60%）与四命 15% 暴击率。
#   敌人未被冻结时受到伤害立即打破泡影（被冻结时延后，即冻延长），或 8 秒到期自动破裂：清除泡影、开启星异
#   （持续 4/4.5/5 秒，按爆发等级）并在 1 帧后造成泡影破裂伤害（2U 水，与泡影共用爆发附着冷却 mona.burst）。
# - 一命：命中处于星异状态下的敌人（含刚打破泡影的命中）1 帧后为攻击者提供 8 秒水相关反应 +15%
#   （蒸发、感电、月感电、水扩散、月结晶；冻结延长在游戏与 gcsim 均未生效）。
# - 二命：普攻命中 20% 几率（5 秒冷却）在 53 帧后自动施放一次重击（同样清除六命层数）。
CHARGE_WINDUP_FRAMES = 14
DASH_BASE_HITMARK = 20
DASH_BASE_DURATION = 500
DASH_BASE_TRANSITIONS = {'normal': 42, 'charged': 36, 'skill': 35, 'burst': 21, 'dash': 30, 'swap': 34}
SKILL_TAP_HITS = (86, 145, 204, 263, 329)
SKILL_HOLD_HITS = (101, 160, 219, 278, 344)
SKILL_HOLD_DURATION = 80
SKILL_HOLD_TRANSITIONS = {'normal': 80, 'charged': 76, 'skill': 80, 'burst': 58, 'dash': 66, 'jump': 59, 'swap': 73}
SKILL_PARTICLE_BASE = 3
SKILL_PARTICLE_EXTRA_CHANCE = 0.33
SKILL_PARTICLE_ICD_FRAMES = 60
BURST_EXPLOSION_DELAY = 1
A1_CHECK_FRAMES = 120
A1_EXPLOSION_DELAY = 120
C1_APPLY_DELAY = 1
C2_ICD_FRAMES = C2_ICD * 60
C2_CA_DELAY = 53
C6_FIRST_TICK = 59
C6_TICK_INTERVAL = 60

DASH_PARAMS = frozenset({'f'})
SKILL_PARAMS = frozenset({'hold'})

DEFINITION = CharacterDefinition.for_character(MONA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'hydro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'hydro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'hydro', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'hydro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'hydro', 'attack', 'charged'),
    # 下坠期间伤害（low/high_plunge[collision=1]）：gcsim 没有碰撞帧，按惯例取低空下落命中前 6 帧（timings.json 第 24 帧）。
    'plunge_collision': DamageComponent('combat1', 'param7', 'hydro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'hydro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'hydro', 'attack', 'plunge'),
    'skill_dot': DamageComponent('combat2', 'param1', 'hydro', 'attack', 'skill'),
    'skill_explosion': DamageComponent('combat2', 'param2', 'hydro', 'attack', 'skill'),
    'a1_explosion': DamageComponent('combat2', 'param2', 'hydro', 'attack', 'skill',
                                    ratio=A1_RATIO, name=f'{A1_NAME}·{PHANTOM_NAME}破裂'),
    'dash_wet': DamageComponent(None, None, 'hydro', 'attack', None, fixed_multiplier=0, name=DASH_NAME),
    'burst_bubble': DamageComponent(None, None, 'hydro', 'attack', None, fixed_multiplier=0,
                                    name=f'{BURST_NAME}·{BUBBLE_NAME}'),
    'burst_explosion': DamageComponent('combat3', 'param2', 'hydro', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param6'),
    'skill_cooldown': ('combat2', 'param5'),
    'bubble_duration': ('combat3', 'param1'),
    'omen_duration': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
    'omen_bonus': ('combat3', 'param10'),
})

talent_level = DEFINITION.talent_level

MECHANISMS = (
    {'id': 'character:mona.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '点按或长按施放元素战技（冷却 12 秒，支持 skill_hold 或 skill[hold=1]）',
     'effect': '施放时锁面板，造成 4 段水元素持续伤害与 1 段水元素爆裂伤害；爆裂命中产 3 个水微粒（33% 几率 4 个）',
     'implementation': 'gi_simulator.skills.mona.mechanics:build_effects'},
    {'id': 'character:mona.torrent', 'name': DASH_NAME, 'phase': 'action / battle',
     'condition': '冲刺自动改为替代冲刺虚实流动（支持 dash[f=N] 延长移动帧数）',
     'effect': '现身时造成 0 伤害 1U 水附着；持续移动触发突破一虚影与六命重击叠层',
     'implementation': 'gi_simulator.skills.mona.mechanics:build_effects'},
    {'id': 'character:mona.burst', 'name': BURST_NAME, 'phase': 'action / after_hit',
     'condition': '施放元素爆发（冷却 15 秒，消耗 60 能量）',
     'effect': '施加持续 8 秒的泡影与 1U 水附着；非冻结敌人受击或 8 秒到期时泡影破裂，1 帧后造成 2U 水爆发伤害并开启星异',
     'implementation': 'gi_simulator.skills.mona.mechanics:build_effects'},
    {'id': 'character:mona.omen', 'name': OMEN_NAME, 'phase': 'buffs', 'snapshot': 'live',
     'condition': '敌人处于泡影或星异状态期间（命中时实时读取，不随锁面板冻结）',
     'effect': '全队攻击该敌人时获得按爆发天赋等级计的伤害加成（42%～60%）',
     'implementation': 'gi_simulator.skills.mona.mechanics:collect_buffs'},
    {'id': 'character:mona.a1', 'name': A1_NAME, 'phase': 'battle / action',
     'condition': '突破一，进入虚实流动持续满 2 秒（每 120 帧）',
     'effect': '自动凝聚持续 2 秒的虚影，破裂造成 50% 水中幻愿爆裂倍率的水元素战技伤害（1U 水，不产球）',
     'implementation': 'gi_simulator.skills.mona.battle:battle_adapter'},
    {'id': 'character:mona.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四，常驻',
     'effect': '莫娜的水元素伤害加成提升，提升量相当于元素充能效率的 20%',
     'implementation': 'gi_simulator.skills.mona.mechanics:collect_buffs'},
    {'id': 'character:mona.c1', 'name': C1_NAME, 'phase': 'after_hit / battle', 'snapshot': 'live',
     'condition': '一命，队伍成员攻击命中处于星异状态下的敌人（按帧战斗 1 帧后生效，持续 8 秒）',
     'effect': '攻击者的蒸发、感电、月感电、水元素扩散与月结晶反应伤害提升 15%（冻结延长游戏与 gcsim 均未生效）',
     'implementation': 'gi_simulator.skills.mona.mechanics:after_hit'},
    {'id': 'character:mona.c2', 'name': C2_NAME, 'phase': 'battle',
     'condition': '二命，莫娜的普通攻击命中敌人（5 秒冷却）',
     'effect': '20% 几率在 53 帧后自动施放一次重击',
     'implementation': 'gi_simulator.skills.mona.battle:battle_adapter'},
    {'id': 'character:mona.c4', 'name': C4_NAME, 'phase': 'buffs', 'snapshot': 'live',
     'condition': '四命，敌人处于泡影或星异状态期间（命中时实时读取）',
     'effect': '队伍中所有角色暴击率提升 15%',
     'implementation': 'gi_simulator.skills.mona.mechanics:collect_buffs'},
    {'id': 'character:mona.c6', 'name': C6_NAME, 'phase': 'buffs / after_hit / battle', 'snapshot': 'live',
     'condition': '六命，虚实流动移动期间第 59 帧起每 60 帧叠 1 层（至多 3 层，刷新 8 秒）',
     'effect': '每层使莫娜下一次重击伤害提升 60%（至多 180%），重击命中后清零',
     'implementation': 'gi_simulator.skills.mona.mechanics:collect_buffs'},
    {'id': 'character:mona.expire', 'name': '莫娜状态到期', 'phase': 'expiry',
     'condition': '泡影、星异或六命层数到期',
     'effect': '清除对应状态（按帧战斗中泡影到期自动破裂并开启星异）',
     'implementation': 'gi_simulator.skills.mona.mechanics:expire_mona'},
    {'id': 'character:mona.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或天赋受队伍等级加成',
     'effect': '爆发在 3 命提升三级；战技在 5 命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.mona.definition:talent_level'},
)
