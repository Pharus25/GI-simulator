"""枫原万叶：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import KAEDEHARAKAZUHA

CHARACTER_ID = KAEDEHARAKAZUHA.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(KAEDEHARAKAZUHA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    # 五段为三次相同倍率的伤害（描述 {param6}*3）。
    'normal_attack_5': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param8', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    # 乱岚拨止：千早振后的高空下落攻击，转为风元素伤害，视为下落攻击伤害。
    'midare_ranzan': DamageComponent('combat1', 'param12', 'anemo', 'attack', 'plunge'),
    # 突破一：吸收元素后附加 200% 攻击力的对应元素伤害；元素在结算时替换。
    'soumon': DamageComponent(None, None, 'anemo', 'attack', 'plunge', fixed_multiplier=200, name='相闻之剑法'),
    'skill_press': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'field_tick': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
    # 元素转化后的附加伤害；元素在结算时替换为吸收的元素。
    'field_absorb': DamageComponent('combat3', 'param3', 'anemo', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_press_cooldown': ('combat2', 'param2'),
    'skill_hold_cooldown': ('combat2', 'param4'),
    'field_duration': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '千早振'
BURST_NAME = '万叶之一刀'
A1_NAME = '相闻之剑法'
A4_NAME = '风物之诗咏'
C1_NAME = '千山红遍'
C2_NAME = '山岚残芯'
C4_NAME = '大空幻法'
C6_NAME = '血赤叶红'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
MIDARE_NAME = '乱岚拨止'
FIELD_NAME = '流风秋野'
TERMS = {MIDARE_NAME: ('talents', 'combat2'), FIELD_NAME: ('talents', 'combat3')}

# 可被吸收的元素，按 gcsim AbsorbCheck 的优先顺序。
ABSORB_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')
SWIRL_REACTIONS = ('swirl', 'stellar_swirl')

# 天赋与命座描述中的数值（百分点、点数或秒）；业务代码只引用这些名称。
MIDARE_WINDOW = 10
A4_BONUS_PER_EM = .04
A4_DURATION = 8
C1_COOLDOWN_REDUCTION = 10
C2_MASTERY = 200
C4_ENERGY_THRESHOLD = 45
C4_PRESS_ENERGY = 3
C4_HOLD_ENERGY = 4
C6_DURATION = 5
C6_BONUS_PER_EM = .2

# 按帧战斗（gcsim）：流风秋野从斩击前一帧开始，首跳在施放后 140 帧、之后每 117 帧，共 5 次；
# 领域状态持续到最后一跳（59 + 117×4 帧），比描述的 8 秒略长。
FIELD_TICKS = 5
FIELD_STATE_FRAMES = 59 + 117 * 4 + 1
# 吸收检查：战技从第 1 帧起每 6 帧一次，至命中前；爆发从第 81 帧起每 18 帧一次，共 17 次。
SKILL_ABSORB_INTERVAL = 6
BURST_ABSORB_START = 81
BURST_ABSORB_INTERVAL = 18
BURST_ABSORB_CHECKS = 17


# gcsim ``skill[glide_cancel=1]``：千早振后立即滑翔取消，改用滑翔取消的衔接帧，之后不能施展乱岚拨止。
SKILL_PARAMS = frozenset({'glide_cancel'})
GLIDE_CANCEL_TIMINGS = {
    'skill': (69, {'burst': 61, 'dash': 61, 'jump': 59, 'swap': 60}),
    'skill_hold': (160, {'normal': 158, 'burst': 159, 'swap': 155}),
}

MECHANISMS = (
    {
        'id': 'character:kaedeharakazuha.chihayaburu',
        'name': '千早振',
        'phase': 'action',
        'condition': '点按或长按施放元素战技',
        'effect': '造成风元素伤害并腾空，十秒内的下落攻击转为乱岚拨止；清除上次吸收的元素',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:build_effects',
    },
    {
        'id': 'character:kaedeharakazuha.absorb',
        'name': '元素转化',
        'phase': 'battle / explicit',
        'condition': '千早振或流风秋野接触火、水、雷、冰元素（每次施放一次）',
        'effect': '记录吸收的元素；按帧战斗按敌人当前附着与当前场上角色自身的元素（如鼓舞领域的火元素）检查，显式接口由调用方确认',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:absorb_element',
    },
    {
        'id': 'character:kaedeharakazuha.midare_ranzan',
        'name': '乱岚拨止',
        'phase': 'action',
        'condition': '千早振后十秒内进行高空下落攻击',
        'effect': '下落攻击转为风元素伤害；突破一吸收元素时附加百分之二百攻击力的对应元素下落攻击伤害',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:build_effects',
    },
    {
        'id': 'character:kaedeharakazuha.field',
        'name': '流风秋野',
        'phase': 'action',
        'condition': '施放元素爆发',
        'effect': '安排五次风元素持续伤害；吸收元素后每次额外造成对应元素伤害',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:build_effects',
    },
    {
        'id': 'character:kaedeharakazuha.a4_bonus',
        'name': '风物之诗咏',
        'phase': 'on_event',
        'condition': '突破四，万叶触发扩散或星扩散',
        'effect': '按万叶元素精通每点百分之零点零四，使全队对应元素伤害加成提高，持续八秒；不同元素可共存',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:on_swirl',
    },
    {
        'id': 'character:kaedeharakazuha.c1_cooldown',
        'name': '千山红遍',
        'phase': 'battle',
        'condition': '一命',
        'effect': '千早振冷却时间减少百分之十；施放万叶之一刀时重置千早振冷却',
        'implementation': 'gi_simulator.skills.kazuha.battle:adjust_timing',
    },
    {
        'id': 'character:kaedeharakazuha.c2_mastery',
        'name': '山岚残芯',
        'phase': 'buffs',
        'condition': '二命，流风秋野存在',
        'effect': '万叶与当前场上角色元素精通提高二百点（不叠加）',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:collect_buffs',
    },
    {
        'id': 'character:kaedeharakazuha.c4_energy',
        'name': '大空幻法',
        'phase': 'action',
        'condition': '四命，元素能量低于四十五点时施放千早振',
        'effect': '点按恢复三点、长按恢复四点元素能量；不模拟滑翔回能',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:build_effects',
    },
    {
        'id': 'character:kaedeharakazuha.c6_infusion',
        'name': '血赤叶红',
        'phase': 'before_hit',
        'condition': '六命，施放千早振或万叶之一刀后五秒内',
        'effect': '普攻、重击、下落攻击转为风元素，并按元素精通每点提高百分之零点二伤害',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:apply_c6',
    },
    {
        'id': 'character:kaedeharakazuha.expire',
        'name': '万叶状态到期',
        'phase': 'expiry',
        'condition': '乱岚拨止窗口、流风秋野或六命附魔结束',
        'effect': '清除对应状态',
        'implementation': 'gi_simulator.skills.kazuha.mechanics:expire_kazuha',
    },
    {
        'id': 'character:kaedeharakazuha.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.kazuha.definition:talent_level',
    },
)
