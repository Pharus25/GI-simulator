"""早柚：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import SAYU
from gi_simulator.models.reactions import Reaction
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = SAYU.character_id
ENERGY_MAX = 80
CONSTELLATION_ID = 5301

DEFINITION = CharacterDefinition.for_character(SAYU, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    # 重击：charged_attack 只结算终结挥砍，旋转循环 charged_spin 只提供单段计算（gcsim 未实现早柚重击）。
    'charged_spin': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'skill_windwheel': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'skill_windwheel_elemental': DamageComponent('combat2', 'param2', 'anemo', 'attack', 'skill'),
    'skill_kick_press': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'skill'),
    'skill_kick_hold': DamageComponent('combat2', 'param4', 'anemo', 'attack', 'skill'),
    'skill_kick_elemental': DamageComponent('combat2', 'param5', 'anemo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'daruma': DamageComponent('combat3', 'param4', 'anemo', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param8'),
    'charged_max_duration': ('combat1', 'param9'),
    'skill_max_duration': ('combat2', 'param6'),
    'skill_cooldown_min': ('combat2', 'param7'),
    'skill_cooldown_max': ('combat2', 'param8'),
    'burst_heal_flat': ('combat3', 'param2'),
    'burst_heal_percent': ('combat3', 'param3'),
    'daruma_heal_flat': ('combat3', 'param5'),
    'daruma_heal_percent': ('combat3', 'param6'),
    'burst_duration': ('combat3', 'param7'),
    'burst_cooldown': ('combat3', 'param8'),
    'burst_energy': ('combat3', 'param9'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '呜呼流·风隐急进'
BURST_NAME = '呜呼流·影貉缭乱'
WINDWHEEL_TERM = '风风轮'
DARUMA_NAME = '不倒貉貉'
A1_NAME = '更加合适的人选'
A4_NAME = '早柚不用工作啦'
C1_NAME = '一心二用之术'
C2_NAME = '理清逃跑路线'
C4_NAME = '偷懒的新方法'
C6_NAME = '呼呼大睡时间'

TALENT_NAMES = {
    'combat1': '忍刀·终末番',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
}
CONSTELLATION_NAMES = {
    'c1': C1_NAME,
    'c2': C2_NAME,
    'c4': C4_NAME,
    'c6': C6_NAME,
}
TERMS = {
    WINDWHEEL_TERM: ('talents', 'combat2'),
    DARUMA_NAME: ('talents', 'combat3'),
}

# 元素转化优先级（gcsim skill.go：火 > 水 > 雷 > 冰）
ABSORB_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')
SWIRL_REACTIONS = (Reaction.SWIRL, Reaction.STELLAR_SWIRL)

# 战技时序与参数（gcsim skill.go）
SKILL_PARAMS = frozenset({'hold', 'short_hold'})
SKILL_MAX_HOLD_FRAMES = 600
SKILL_TICK_INTERVAL = 30
SKILL_FIRST_TICK_FRAME = 18
SKILL_ABSORB_START_FRAME = 30
SKILL_ABSORB_INTERVAL = 12
SKILL_SHORT_HOLD_KICK_FRAME = 48
SKILL_SHORT_HOLD_DURATION = 89
SKILL_SHORT_HOLD_SWAP_FRAME = 87
SKILL_SHORT_HOLD_COOLDOWN = 372
SKILL_SHORT_HOLD_CD_START = 30
SKILL_HOLD_KICK_OFFSET = 67
SKILL_HOLD_DURATION_OFFSET = 109
SKILL_HOLD_DASH_OFFSET = 108
SKILL_HOLD_SWAP_OFFSET = 106
SKILL_HOLD_CD_BASE = 360
SKILL_HOLD_CD_START_OFFSET = 50
SKILL_ROLL_PARTICLE_GATE = 180
SKILL_KICK_PARTICLE_GATE = 30

# 元素爆发与不倒貉貉（gcsim burst.go）
BURST_DURATION_SECONDS = 12
DARUMA_COUNT = 6
DARUMA_HP_THRESHOLD = 0.7

# 天赋与命座数值（来自本地 genshin-db 数据）
A1_FLAT_HEAL = 300.0
A1_EM_RATIO = 120.0             # 每点元素精通额外恢复 1.2 点生命值（120% 精通）
A1_ICD_SECONDS = 2.0
C2_STACK_BONUS = 3.3            # 点按或长按每 0.5 秒使风风轮舞踢伤害提高 3.3%
C2_MAX_STACKS = 20              # 至多提高 66%（20 * 3.3%）
C4_ENERGY = 1.2
C4_ICD_SECONDS = 2.0
C6_ATK_RATIO_PER_EM = 0.002     # 每点精通使不倒貉貉攻击额外造成 0.2% 攻击力伤害
C6_MAX_ATK_RATIO = 4.0          # 至多额外造成 400% 攻击力伤害
C6_HEAL_PER_EM = 3.0            # 每点精通使不倒貉貉回复量提高 3 点
C6_MAX_HEAL = 6000.0            # 至多提高 6000 点回复量

MECHANISMS = (
    {'id': 'character:sayu.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '施放元素战技（支持点按 skill、极短按 skill[short_hold=1] 与长按 skill[hold=N]，N 至多 600 帧）',
     'effect': '点按造成 1 次风风轮伤害与风风轮舞踢点按伤害；长按每 0.5 秒造成风风轮伤害，结束时造成风风轮舞踢长按伤害；施放时锁面板',
     'implementation': 'gi_simulator.skills.sayu.mechanics:build_effects'},
    {'id': 'character:sayu.skill_absorb', 'name': f'{SKILL_NAME}·元素转化', 'phase': 'battle adapter / action',
     'condition': '长按或极短按风风轮状态下接触水、火、冰、雷元素（单目标按敌人或自身附着判定，每次施放至多一次）',
     'effect': '风风轮与风风轮舞踢命中后 1 帧额外造成对应元素伤害',
     'implementation': 'gi_simulator.skills.sayu.battle:battle_adapter'},
    {'id': 'character:sayu.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发',
     'effect': '造成风元素范围伤害并为全队恢复生命值，召唤持续 12 秒的不倒貉貉（第 145 帧起每 90 帧行动一次，共 6 次；施放时锁面板）',
     'implementation': 'gi_simulator.skills.sayu.mechanics:build_effects'},
    {'id': 'character:sayu.daruma', 'name': DARUMA_NAME, 'phase': 'periodic',
     'condition': '不倒貉貉每次周期行动（按当前场上角色生命值比例判定，一命无视限制）',
     'effect': '当前场上角色生命值 > 70% 时攻击敌人；<= 70% 时治疗当前场上角色',
     'implementation': 'gi_simulator.skills.sayu.mechanics:daruma_tick'},
    {'id': 'character:sayu.a1', 'name': A1_NAME, 'phase': 'on_event',
     'condition': '突破一，早柚在场上触发扩散或星扩散反应（每 2 秒至多一次）',
     'effect': '为全队恢复 300 + 120% 元素精通的生命值',
     'implementation': 'gi_simulator.skills.sayu.mechanics:on_event'},
    {'id': 'character:sayu.a4', 'name': A4_NAME, 'phase': 'passive',
     'condition': '突破四（联机额外治疗与范围扩大，单目标单人战斗无额外数值）',
     'effect': '不倒貉貉攻击范围扩大，治疗时为身边其他场上角色恢复 20% 生命值',
     'implementation': 'gi_simulator.skills.sayu.mechanics:build_effects'},
    {'id': 'character:sayu.c1', 'name': C1_NAME, 'phase': 'periodic',
     'condition': '一命，不倒貉貉行动时',
     'effect': '无视生命值限制，同时攻击敌人并治疗当前场上角色',
     'implementation': 'gi_simulator.skills.sayu.mechanics:daruma_actions'},
    {'id': 'character:sayu.c2', 'name': C2_NAME, 'phase': 'before_hit', 'snapshot': 'live',
     'condition': '二命，点按风风轮舞踢或长按风风轮状态中每 0.5 秒（至多 20 层）',
     'effect': '本次风风轮舞踢（含元素转化踢击）造成的伤害提高 3.3% × 层数，至多 66%',
     'implementation': 'gi_simulator.skills.sayu.mechanics:before_own_hit'},
    {'id': 'character:sayu.c4', 'name': C4_NAME, 'phase': 'on_event',
     'condition': '四命，早柚在场上触发扩散或星扩散反应（每 2 秒至多一次）',
     'effect': '恢复 1.2 点元素能量',
     'implementation': 'gi_simulator.skills.sayu.mechanics:on_event'},
    {'id': 'character:sayu.c6', 'name': C6_NAME, 'phase': 'before_hit / periodic',
     'condition': '六命，不倒貉貉攻击与治疗时（读取爆发施放时锁定的元素精通与攻击力）',
     'effect': '每点元素精通使不倒貉貉攻击额外造成 0.2% 攻击力伤害（至多 400%）、治疗量提高 3 点（至多 6000）',
     'implementation': 'gi_simulator.skills.sayu.mechanics:before_own_hit'},
    {'id': 'character:sayu.expire', 'name': '早柚状态到期', 'phase': 'expiry',
     'condition': '突破一/四命内置冷却或不倒貉貉持续时间结束',
     'effect': '重置冷却标记或结束不倒貉貉状态',
     'implementation': 'gi_simulator.skills.sayu.mechanics:expire_sayu'},
    {'id': 'character:sayu.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技/普通攻击受队伍天赋加成',
     'effect': '爆发在 3 命提升三级；战技在 5 命提升三级；总等级封顶 15，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.sayu.definition:talent_level'},
)
