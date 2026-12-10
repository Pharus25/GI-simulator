"""刻晴：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import KEQING

CHARACTER_ID = KEQING.character_id
ENERGY_MAX = 40
CONSTELLATION_ID = 4201

SKILL_NAME = '星斗归位'
BURST_NAME = '天街巡游'
A1_NAME = '抵天雷罚'
A4_NAME = '玉衡之贵'
C1_NAME = '雷厉'
C2_NAME = '苛捐'
C4_NAME = '调律'
C6_NAME = '廉贞'
STILETTO_NAME = '雷楔'
THUNDERCLAP_NAME = '雷暴连斩'
INFUSION_NAME = '雷元素附魔'
TALENT_NAMES = {'combat1': '云来剑法', 'combat2': SKILL_NAME, 'combat3': BURST_NAME,
                'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
TERMS = {STILETTO_NAME: ('talents', 'combat2'), THUNDERCLAP_NAME: ('talents', 'combat2'),
         INFUSION_NAME: ('talents', 'passive1')}

# 描述中的数值；业务代码只引用这些名称。
SKILL_COOLDOWN = 7.5
BURST_COOLDOWN = 12
THUNDERCLAP_HITS = 2
BURST_SLASH_HITS = 8
A1_SECONDS = 5
A4_CRIT_RATE = 15
A4_ENERGY_RECHARGE = 15
A4_DURATION = 8
C1_MULTIPLIER = 50
C1_HITS = 2
C2_PARTICLE_CHANCE = 0.5
C2_COOLDOWN = 5
C4_ATTACK_PERCENT = 25
C4_DURATION = 10
C6_ELECTRO_BONUS = 6
C6_DURATION = 8

# 按帧战斗（gcsim）：
# - 首段星斗归位第 20 帧进入 7.5 秒冷却、投出雷楔持续 5 秒（自施放起 320 帧），第 25 帧命中（1U 雷，无附着冷却）。
# - 雷楔存在期间再次施放星斗归位（不受战技冷却限制）：清除雷楔，第 16 帧斩击（2U 雷，技能附着冷却），产 2 个雷微粒、
#   50% 几率 3 个（0.6 秒一次）；突破一自施放起获得雷元素附魔 320 帧（约 5.33 秒，可被班尼特六命等覆盖）；一命在第 3 帧
#   与第 16 帧各造成一次 50% 攻击力雷元素战技伤害（1U 雷，与斩击共用技能附着冷却，先于斩击结算）。
# - 雷楔存在期间施放重击：清除雷楔，在第 21、24 帧与重击同步造成两次雷暴连斩（各 2U 雷，技能附着冷却，触发战技产球）。
# - 天街巡游施放时获得突破四（暴击率 +15%、充能 +15%，8 秒）；第 52 帧进 12 秒冷却，第 55 帧消耗 40 能量；10 段伤害分别在
#   56、82～159（每 11 帧 8 段）、197 帧命中（各 1U 雷，爆发附着冷却，不锁面板）；第 122～124 帧可衔接后续动作。
# - 二命在刻晴在场、普通攻击或重击命中受雷元素影响的敌人时按 50% 几率产 1 个雷微粒，触发成功时进入 5 秒冷却。
# - 六命由普攻、重击、首段战技与爆发分别独立刷新 8 秒（与 gcsim 一致：再次施放战技不刷新六命）。
STILETTO_FRAMES = 5 * 60 + 20
A1_INFUSION_FRAMES = 5 * 60 + 20
C1_START_HITMARK = 3
SKILL_RECAST_HITMARK = 16
SKILL_PARTICLE_GATE_FRAMES = 36
SKILL_TRIPLE_PARTICLE_CHANCE = 0.5
C2_COOLDOWN_FRAMES = C2_COOLDOWN * 60
# 「雷元素相关反应」（gcsim 同）：感电、月感电、超载、超导、星超导、原激化、超激化、超绽放，以及雷元素的扩散与结晶。
ELECTRO_REACTIONS = ('electro_charged', 'lunar_charged', 'overloaded', 'superconduct', 'stellar_conduct', 'quicken',
                     'aggravate', 'hyperbloom')

DEFINITION = CharacterDefinition.for_character(KEQING, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param8', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'skill_stiletto': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'skill_slash': DamageComponent('combat2', 'param2', 'electro', 'attack', 'skill'),
    'skill_thunderclap': DamageComponent('combat2', 'param3', 'electro', 'attack', 'skill'),
    'c1_thundering_might': DamageComponent(None, None, 'electro', 'attack', 'skill',
                                           fixed_multiplier=C1_MULTIPLIER, name=C1_NAME),
    'burst_initial': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'burst_slash': DamageComponent('combat3', 'param2', 'electro', 'attack', 'burst'),
    'burst_final': DamageComponent('combat3', 'param3', 'electro', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param9'),
    'skill_cooldown': ('combat2', 'param4'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

MECHANISMS = (
    {'id': 'character:keqing.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '无雷楔时施放元素战技（长按瞄准未模拟）',
     'effect': '投出雷楔造成雷元素伤害并留下持续 5 秒的雷楔标记；进入 7.5 秒冷却',
     'implementation': 'gi_simulator.skills.keqing.mechanics:build_effects'},
    {'id': 'character:keqing.skill_recast', 'name': f'{SKILL_NAME}·斩击', 'phase': 'action',
     'condition': '雷楔存在期间再次施放元素战技（不受战技冷却限制）',
     'effect': '清除雷楔并造成斩击伤害（一命先在起点与终点各造成 50% 攻击力雷元素伤害）；突破一获得雷元素附魔',
     'implementation': 'gi_simulator.skills.keqing.mechanics:build_effects'},
    {'id': 'character:keqing.thunderclap', 'name': THUNDERCLAP_NAME, 'phase': 'action',
     'condition': '雷楔存在期间施放重击',
     'effect': '清除雷楔，与重击同步造成两次雷暴连斩（元素战技伤害）',
     'implementation': 'gi_simulator.skills.keqing.mechanics:build_effects'},
    {'id': 'character:keqing.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发',
     'effect': '造成初始斩击、8 段连斩与最后一击共 10 段雷元素伤害；突破四同时获得暴击率与元素充能效率提升',
     'implementation': 'gi_simulator.skills.keqing.mechanics:build_effects'},
    {'id': 'character:keqing.a1', 'name': A1_NAME, 'phase': 'before_hit',
     'condition': '突破一，雷楔存在期间再次施放星斗归位后 5 秒内（按帧战斗 320 帧）',
     'effect': '普通攻击、重击与下落攻击的物理伤害转为雷元素伤害（可被优先级更高的火元素附魔覆盖）',
     'implementation': 'gi_simulator.skills.keqing.mechanics:before_own_hit'},
    {'id': 'character:keqing.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四，施放天街巡游后的 8 秒内',
     'effect': '刻晴的暴击率 +15%、元素充能效率 +15%',
     'implementation': 'gi_simulator.skills.keqing.mechanics:collect_buffs'},
    {'id': 'character:keqing.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命，雷楔存在期间再次施放星斗归位',
     'effect': '在起点（第 3 帧）与终点（第 16 帧）各造成 50% 攻击力的雷元素战技伤害，与斩击共用附着冷却',
     'implementation': 'gi_simulator.skills.keqing.mechanics:build_effects'},
    {'id': 'character:keqing.c2', 'name': C2_NAME, 'phase': 'battle',
     'condition': '二命，刻晴在场时普通攻击或重击命中受雷元素影响的敌人（触发后 5 秒冷却）',
     'effect': '50% 几率产生 1 个雷元素微粒（按帧战斗）',
     'implementation': 'gi_simulator.skills.keqing.battle:roll_hit'},
    {'id': 'character:keqing.c4', 'name': C4_NAME, 'phase': 'on_event / buffs',
     'condition': '四命，刻晴触发雷元素相关反应后的 10 秒内',
     'effect': '攻击力 +25%',
     'implementation': 'gi_simulator.skills.keqing.mechanics:on_event'},
    {'id': 'character:keqing.c6', 'name': C6_NAME, 'phase': 'action / buffs',
     'condition': '六命，进行普通攻击、重击、施放首段元素战技或元素爆发后的 8 秒内（四项分别独立计时）',
     'effect': '每项激活时提供 6% 雷元素伤害加成，至多 24%',
     'implementation': 'gi_simulator.skills.keqing.mechanics:collect_buffs'},
    {'id': 'character:keqing.expire', 'name': '刻晴状态到期', 'phase': 'expiry',
     'condition': '雷楔、雷元素附魔、突破四、四命或六命任一项到期',
     'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.keqing.mechanics:expire_keqing'},
    {'id': 'character:keqing.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或天赋受队伍等级加成',
     'effect': '爆发在 3 命提升三级；战技在 5 命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.keqing.definition:talent_level'},
)
