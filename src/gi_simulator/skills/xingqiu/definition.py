"""行秋：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import XINGQIU

CHARACTER_ID = XINGQIU.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(XINGQIU, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5_hit_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'normal_attack_5_hit_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param8', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param9', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param13', 'none', 'attack', 'plunge'),
    'skill_hit_1': DamageComponent('combat2', 'param1', 'hydro', 'attack', 'skill'),
    'skill_hit_2': DamageComponent('combat2', 'param2', 'hydro', 'attack', 'skill'),
    'sword_rain': DamageComponent('combat3', 'param1', 'hydro', 'attack', 'burst'),
    # 雨帘剑环绕的水元素附着：gcsim 为 0 伤害、无攻击类型的攻击，命中敌人时同样触发命中类效果（如尼可的奥迹造影）。
    'orbital': DamageComponent(None, None, 'hydro', 'attack', None, fixed_multiplier=0, name='雨帘剑环绕'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'rain_sword_reduction': ('combat2', 'param3'),
    'rain_screen_duration': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_duration': ('combat3', 'param2'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '古华剑·画雨笼山'
BURST_NAME = '古华剑·裁雨留虹'
A1_NAME = '生水要诀'
A4_NAME = '虚实工笔'
C1_NAME = '重帘留香'
C2_NAME = '天青现虹'
C4_NAME = '孤舟斩蛟'
C6_NAME = '万文集此'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
RAIN_SWORD_NAME = '雨帘剑'
STANCE_NAME = '虹剑势'
TERMS = {RAIN_SWORD_NAME: ('talents', 'combat2'), STANCE_NAME: ('talents', 'combat3')}

# 天赋与命座描述中的数值（百分点、柄数、点数或秒）；业务代码只引用这些名称。
RAIN_SWORDS = 3
HYDRO_TO_REDUCTION = 20  # 水元素伤害加成的 20% 转为额外减伤
MAX_EXTRA_REDUCTION = 24
A1_HEAL_HP_PERCENT = 6
A4_HYDRO_BONUS = 20
C1_EXTRA_SWORDS = 1
C2_DURATION_EXTENSION = 3
C2_HYDRO_SHRED = 15
C2_SHRED_DURATION = 4
C4_SKILL_MULTIPLIER = 1.5
C6_ENERGY = 3
# 剑雨每波柄数：通常 2、3 交替；六命 2、3、5 循环，第三波（五柄）命中时回能（gcsim）。
WAVE_PATTERN = (2, 3)
C6_WAVE_PATTERN = (2, 3, 5)

# 按帧战斗（gcsim）：当前场上角色开始普通攻击时触发，每 60 帧至多一次；持续普攻期间每 60 帧再触发；剑雨在 20 帧后命中。
WAVE_GATE_FRAMES = 60
WAVE_HIT_FRAME = 20
# 按帧战斗（gcsim）：虹剑势状态比持续时间多 33 帧（施放动画），雨帘剑环绕仍按持续时间结束。
STANCE_ANIMATION_FRAMES = 33
# 按帧战斗（gcsim）：雨帘剑环绕对附近敌人造成 0 伤害的 1U 水元素命中（无附着冷却），每 135 帧一次；
# 战技后第 44 帧、爆发后（环绕未生效时）第 19 帧首次施加。战技持续 15 秒，爆发按虹剑势时长重新设定结束时间。
ORBITAL_UNITS = 1
ORBITAL_INTERVAL_FRAMES = 135
ORBITAL_SKILL_DELAY_FRAMES = 44
ORBITAL_BURST_DELAY_FRAMES = 19


MECHANISMS = (
    {
        'id': 'character:xingqiu.rain_screen',
        'name': '雨帘剑',
        'phase': 'action',
        'condition': '施放元素战技，或施放元素爆发',
        'effect': '生成最大数量的雨帘剑（一命多一柄）；之后的施放重新设定持续时间',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:summon_rain_swords',
    },
    {
        'id': 'character:xingqiu.orbital',
        'name': '雨帘剑环绕',
        'phase': 'battle',
        'condition': '按帧战斗中施放元素战技或元素爆发，环绕持续期间（战技十五秒，爆发为虹剑势时长）',
        'effect': '每 135 帧对敌人造成一次 0 伤害的 1U 水元素命中，不受附着冷却限制，可触发命中类效果（gcsim）；'
                  '首次在战技后 44 帧或爆发后 19 帧',
        'implementation': 'gi_simulator.skills.xingqiu.battle:start_orbital',
    },
    {
        'id': 'character:xingqiu.rain_sword_shatter',
        'name': '雨帘剑破碎',
        'phase': 'finalize_action',
        'condition': '当前场上角色本次动作受到伤害且有雨帘剑',
        'effect': '按技能减伤比例与水伤加成换算的额外减伤（至多百分之二十四）降低受到的伤害；虹剑势期间数量维持不变，否则破碎一柄',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:shatter_rain_sword',
    },
    {
        'id': 'character:xingqiu.a1_heal',
        'name': '生水要诀',
        'phase': 'action',
        'condition': '突破一，雨帘剑受击破碎或持续时间结束（每柄一次）',
        'effect': '基于行秋生命值上限的百分之六治疗当前场上角色',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:build_effects',
    },
    {
        'id': 'character:xingqiu.rain_screen_expire',
        'name': '雨帘剑到期',
        'phase': 'expiry',
        'condition': '雨帘剑持续时间结束',
        'effect': '移除剩余雨帘剑，按剩余柄数安排突破一治疗',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:expire_xingqiu',
    },
    {
        'id': 'character:xingqiu.a4_hydro',
        'name': '虚实工笔',
        'phase': 'buffs',
        'condition': '突破四',
        'effect': '行秋水元素伤害加成提高百分之二十',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:collect_buffs',
    },
    {
        'id': 'character:xingqiu.burst_stance',
        'name': '虹剑势',
        'phase': 'action',
        'condition': '施放元素爆发',
        'effect': '十五秒内当前场上角色普通攻击时召唤剑雨（每秒一次）；二命延长三秒',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:start_stance',
    },
    {
        'id': 'character:xingqiu.sword_rain',
        'name': '剑雨',
        'phase': 'action',
        'condition': '虹剑势期间，调用方确认或按帧战斗中场上角色开始普通攻击（持续普攻时每 60 帧再触发）',
        'effect': '按 2、3 柄交替（六命 2、3、5 循环）造成水元素爆发伤害，等级取施放时的爆发等级',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:build_effects',
    },
    {
        'id': 'character:xingqiu.c2_shred',
        'name': '天青现虹',
        'phase': 'after_hit',
        'condition': '二命，剑雨命中',
        'effect': '敌人水元素抗性降低百分之十五，持续四秒',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:after_own_hit',
    },
    {
        'id': 'character:xingqiu.c4_skill',
        'name': '孤舟斩蛟',
        'phase': 'before_hit',
        'condition': '四命，虹剑势期间元素战技命中',
        'effect': '元素战技伤害提升百分之五十',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:apply_c4',
    },
    {
        'id': 'character:xingqiu.c6_energy',
        'name': '万文集此',
        'phase': 'after_hit',
        'condition': '六命，五柄剑雨的首次命中',
        'effect': '为行秋恢复三点元素能量',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:after_own_hit',
    },
    {
        'id': 'character:xingqiu.stance_expire',
        'name': '虹剑势结束',
        'phase': 'expiry',
        'condition': '持续时间结束',
        'effect': '停止剑雨',
        'implementation': 'gi_simulator.skills.xingqiu.mechanics:expire_xingqiu',
    },
    {
        'id': 'character:xingqiu.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.xingqiu.definition:talent_level',
    },
)
