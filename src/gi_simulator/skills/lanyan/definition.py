"""蓝砚：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import LANYAN

CHARACTER_ID = LANYAN.character_id
CONSTELLATION_RECORD_ID = 10801
ENERGY_MAX = 60

# 突破一：转化后的翦月环附加原本 50% 的对应元素伤害（视为元素战技伤害）；元素在施放时按转化结果改写。
RING_ABSORBED_RATIO = 0.5

DEFINITION = CharacterDefinition.for_character(LANYAN, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'anemo', 'attack', 'normal'),
    'normal_attack_2_hit_1': DamageComponent('combat1', 'param2', 'anemo', 'attack', 'normal'),
    'normal_attack_2_hit_2': DamageComponent('combat1', 'param3', 'anemo', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param4', 'anemo', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param5', 'anemo', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param6', 'anemo', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'charged'),  # 每段，共 3 段
    'plunge_collision': DamageComponent('combat1', 'param9', 'anemo', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'anemo', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'anemo', 'attack', 'plunge'),
    'ring': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'ring_absorbed': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill', ratio=RING_ABSORBED_RATIO,
                                     name='凤缕随翦舞 · 翦月环伤害（转化元素）'),
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),  # 每段，共 3 段
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'shield_attack': ('combat2', 'param2'),
    'shield_flat': ('combat2', 'param3'),
    'shield_duration': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_cooldown': ('combat3', 'param2'),
    'burst_energy': ('combat3', 'param3'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '凤缕随翦舞'  # combat2
BURST_NAME = '鹍弦踏月出'  # combat3
A1_NAME = '四戈封刀灵卜'  # passive1
A4_NAME = '苍翎镇邪敕符'  # passive2
C1_NAME = '「若有人兮云之际」'
C2_NAME = '「舞袂翩兮扬玉霓」'
C4_NAME = '「揽龙鹰兮结血珠」'
C6_NAME = '「愿随风兮鸣银鸾」'
TALENT_NAMES = {'combat1': '玄鸾画水', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SHIELD_NAME = '凤缕护盾'
RING_NAME = '翦月环'
TERMS = {SHIELD_NAME: ('talents', 'combat2'), RING_NAME: ('talents', 'combat2')}

# 天赋与命座描述中的数值（次数、百分点、点数、秒）；业务代码只引用这些名称，validation.py 核对描述。
RING_HITS = 3                   # 翦月环命中后在敌人间回旋两次：共 3 段
CHARGED_HITS = 3                # 重击伤害 ×3
BURST_HITS = 3                  # 爆发技能伤害 ×3
ABSORB_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')  # 突破一可转化的元素；同时存在时按 gcsim 的优先顺序
A4_RING_MASTERY = 309           # 突破四：战技伤害提升值为元素精通的 309%
A4_BURST_MASTERY = 774          # 爆发伤害提升值为元素精通的 774%
C2_RESTORE = 40                 # 二命：恢复 40% 护盾吸收量（至多恢复至创造时的吸收量）
C2_INTERVAL = 2                 # 每 2 秒至多一次
C4_MASTERY = 60                 # 四命：全队元素精通 +60
C4_DURATION = 12                # 持续 12 秒
C6_CHARGES = 2                  # 六命：凤缕随翦舞可使用次数增加 1 次

# 按帧战斗（gcsim）：突进第 7 帧接触敌人（单目标视为总能接触），向后腾跃 66 帧，其间点按普攻或战技抛出翦月环；
# 接触 11 帧后按突破一的转化结果唤出护盾。翦月环本次战技首次命中产生 3 个风元素微粒。
# 一命的额外翦月环在第 38、64、90 帧命中（本体见 battle_timings.json 的 lanyan.ring）。
DETECT_FRAME = 7
LEAP_BACK_FRAMES = 66
SHIELD_AFTER_DETECT_FRAMES = 11
SKILL_PARTICLES = 3
C1_RING_HIT_FRAMES = (38, 64, 90)
# gcsim ``skill[hold=N]``：长按 N 帧（至多 610）后才突进，接触、护盾、冷却开始与衔接帧整体推迟 N 帧。
SKILL_PARAMS = frozenset({'hold'})
SKILL_MAX_HOLD_FRAMES = 610

MECHANISMS = (
    {
        'id': 'character:lanyan.skill', 'name': SKILL_NAME, 'phase': 'action',
        'condition': '点按施放凤缕随翦舞',
        'effect': '突进并在接触敌人后向后腾跃（按帧战斗第七帧接触，腾跃六十六帧）；接触十一帧后唤出凤缕护盾'
                  '（保护当前场上角色，吸收量基于蓝砚的攻击力，持续十二点五秒，对风元素伤害 250% 吸收）。'
                  '单目标视为突进总能接触敌人；长按瞄准不支持',
        'implementation': 'gi_simulator.skills.lanyan.mechanics:dash_contact',
    },
    {
        'id': 'character:lanyan.ring', 'name': RING_NAME, 'phase': 'action / resolve_action',
        'condition': '因凤缕随翦舞腾跃至空中时点按普通攻击或元素战技（不消耗战技次数，也不推进普攻段数）',
        'effect': '抛出翦月环，在敌人间回旋，共造成三段风元素战技伤害（第三十八、六十二、八十五帧，独立附着冷却组）；'
                  '本次战技第一次命中时产生三个风元素微粒',
        'implementation': 'gi_simulator.skills.lanyan.mechanics:cast_ring',
    },
    {
        'id': 'character:lanyan.a1', 'name': A1_NAME, 'phase': 'battle',
        'condition': '突破一，突进接触敌人时角色周围（敌人附着或角色自身）存在火、水、雷、冰元素（按此优先顺序）',
        'effect': '凤缕护盾转化为对应元素（对该元素伤害 250% 吸收）；这次战技的翦月环每段附加原本 50% 的对应元素伤害'
                  '（元素战技伤害，独立的附着冷却组）',
        'implementation': 'gi_simulator.skills.lanyan.mechanics:absorb_element',
    },
    {
        'id': 'character:lanyan.a4', 'name': A4_NAME, 'phase': 'before_hit',
        'condition': '突破四，翦月环（含转化元素伤害）或鹍弦踏月出的伤害',
        'effect': '伤害值分别提升蓝砚元素精通的 309% 与 774%；元素精通取抛出翦月环或施放爆发时的数值'
                  '（gcsim 同，爆发不计同时获得的四命元素精通）',
        'implementation': 'gi_simulator.skills.lanyan.mechanics:apply_hit_modifiers',
    },
    {
        'id': 'character:lanyan.burst', 'name': BURST_NAME, 'phase': 'action',
        'condition': '施放鹍弦踏月出',
        'effect': '造成三段风元素范围伤害（2U，标准附着冷却）；牵引效果不模拟',
        'implementation': 'gi_simulator.skills.lanyan.mechanics:build_effects',
    },
    {
        'id': 'character:lanyan.c1', 'name': C1_NAME, 'phase': 'action',
        'condition': '一命且有突破一，这次凤缕随翦舞触发了元素转化',
        'effect': '抛出翦月环时额外抛出一枚（同样三段，并附加转化元素伤害；按帧战斗第三十八、六十四、九十帧命中）',
        'implementation': 'gi_simulator.skills.lanyan.mechanics:cast_ring',
    },
    {
        'id': 'character:lanyan.c2', 'name': C2_NAME, 'phase': 'battle',
        'condition': '二命，凤缕护盾存在期间，当前场上角色的普通攻击命中敌人；每两秒至多一次',
        'effect': '凤缕护盾恢复百分之四十吸收量（按当前攻击力计算的完整吸收量），至多恢复至完整吸收量，'
                  '元素与到期时间不变。只在按帧战斗中生效（显式接口不跟踪护盾）',
        'implementation': 'gi_simulator.skills.lanyan.mechanics:restore_shield',
    },
    {
        'id': 'character:lanyan.c4', 'name': C4_NAME, 'phase': 'action',
        'condition': '四命，施放鹍弦踏月出',
        'effect': '施放时即生效（gcsim 同）：十二秒内队伍中所有角色元素精通提升六十点',
        'implementation': 'gi_simulator.skills.lanyan.mechanics:build_effects',
    },
    {
        'id': 'character:lanyan.c6', 'name': C6_NAME, 'phase': 'battle',
        'condition': '六命',
        'effect': '凤缕随翦舞可使用两次（冷却依次恢复）',
        'implementation': 'gi_simulator.skills.lanyan.battle:battle_adapter',
    },
    {
        'id': 'character:lanyan.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.lanyan.definition:talent_level',
    },
)
