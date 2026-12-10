"""伊涅芙：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import INEFFA

CHARACTER_ID = INEFFA.character_id
ENERGY_MAX = 60

# 直接月感电伤害（突破一、二命、六命）在 mechanics 中标记 reaction_damage，damage_type 为 None。
DEFINITION = CharacterDefinition.for_character(INEFFA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'electro', 'attack', 'skill'),
    'birgitta_discharge': DamageComponent('combat2', 'param4', 'electro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'electro', 'attack', 'burst'),
    'a1_discharge': DamageComponent(None, None, 'electro', 'attack', None, fixed_multiplier=65,
                                    name='薇尔琪塔·额外放电'),
    'c2_edict': DamageComponent(None, None, 'electro', 'attack', None, fixed_multiplier=300, name='惩戒敕谕'),
    'c6_strike': DamageComponent(None, None, 'electro', 'attack', None, fixed_multiplier=135,
                                 name='献予你的明晨'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'shield_attack_ratio': ('combat2', 'param2'),
    'shield_flat': ('combat2', 'param3'),
    'birgitta_duration': ('combat2', 'param5'),
    'shield_duration': ('combat2', 'param6'),
    'skill_cooldown': ('combat2', 'param7'),
    'burst_cooldown': ('combat3', 'param2'),
    'burst_energy': ('combat3', 'param3'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '涤净模式·稳态载频'
BURST_NAME = '至高律令·全域扫灭'
A1_NAME = '频率超限回路'
A4_NAME = '全相重构协议'
LUNAR_PASSIVE_NAME = '月兆祝赐·象拟中继'
TALENT_NAMES = {'combat1': '除尘旋刃', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': LUNAR_PASSIVE_NAME}
C1_NAME = '循环整流引擎'
C2_NAME = '辅助清理模块'
C4_NAME = '敕谕未至之路'
C6_NAME = '献予你的明晨'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
BIRGITTA_NAME = '薇尔琪塔'
SHIELD_NAME = '光流屏障护盾'
A4_BUFF_NAME = '参数重构'
C1_BUFF_NAME = '载流复合'
C2_EDICT_NAME = '惩戒敕谕'
TERMS = {BIRGITTA_NAME: ('talents', 'combat2'), SHIELD_NAME: ('talents', 'combat2'),
         A4_BUFF_NAME: ('talents', 'passive2'), C1_BUFF_NAME: ('constellations', 'c1'),
         C2_EDICT_NAME: ('constellations', 'c2')}

# 天赋与命座描述中的数值（百分点、点数或秒）；业务代码只引用这些名称。validation.py 核对描述。
A4_MASTERY_RATIO = 6  # 元素精通 = 伊涅芙攻击力 × 6%
A4_DURATION = 20
LUNAR_BASE_PER_100 = .7
LUNAR_BASE_MAX = 14
C1_BONUS_PER_100 = 2.5
C1_BONUS_MAX = 50
C1_DURATION = 20
C4_ENERGY = 5
C4_INTERVAL = 4
C6_INTERVAL = 3.5

# 按帧战斗（gcsim）：战技第 26 帧命中、第 4 帧展开护盾、第 68 帧召唤薇尔琪塔；爆发第 111 帧命中并重新召唤
# 薇尔琪塔（施放时移除旧的）。召唤后 42 帧首次放电，之后每 119 帧一次，召唤后持续 20 秒。
# 突破一额外放电在放电后 38 帧命中；二命惩戒敕谕在爆发命中后 60 帧爆炸（gcsim 也标为未确认）；
# 六命追击在雷暴云雷击后 10 帧命中。放电命中产球：0.3 秒内一次，66% 概率 1 个雷元素微粒。
SKILL_SUMMON_FRAME = 68
BURST_SUMMON_FRAME = 111
DISCHARGE_FIRST = 42
DISCHARGE_INTERVAL = 119
A1_DELAY_FRAMES = 38
C2_DELAY_FRAMES = 60
C6_DELAY_FRAMES = 10
PARTICLE_GATE_FRAMES = 18
PARTICLE_CHANCE = .66

LUNAR_CHARGED = 'lunar_charged'


MECHANISMS = (
    {'id': 'character:ineffa.lunar_enable', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '伊涅芙在队伍中', 'effect': '队伍的感电转为月感电；伊涅芙计为月兆角色，队伍月兆提升一级',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:reaction_capabilities'},
    {'id': 'character:ineffa.lunar_base', 'name': '月感电基础伤害提升', 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成月感电伤害（含直接月感电）',
     'effect': '基于伊涅芙攻击力，每 100 点提升 0.7% 基础伤害，至多 14%',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:prepare_reaction_damage'},
    {'id': 'character:ineffa.shield', 'name': SHIELD_NAME, 'phase': 'action',
     'condition': '施放元素战技（二命时元素爆发也为当前场上角色展开）',
     'effect': '展开按攻击力计算的雷元素护盾并发出护盾事件（按帧战斗中受击吸收、可被击破）',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:deploy_shield'},
    {'id': 'character:ineffa.birgitta', 'name': BIRGITTA_NAME, 'phase': 'action / periodic',
     'condition': '施放元素战技或元素爆发（爆发移除旧的薇尔琪塔并重新召唤）',
     'effect': '持续 20 秒，每 119 帧放电造成雷元素战技伤害；放电命中可能产生雷元素微粒',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:summon_birgitta'},
    {'id': 'character:ineffa.a1', 'name': A1_NAME, 'phase': 'action',
     'condition': '突破一，薇尔琪塔放电时存在月感电雷暴云',
     'effect': '额外造成攻击力 65% 的直接月感电伤害',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:birgitta_discharge'},
    {'id': 'character:ineffa.a4', 'name': A4_NAME, 'phase': 'action / buffs',
     'condition': '突破四，施放元素爆发后 20 秒内',
     'effect': '伊涅芙与当前场上角色元素精通提高，数值为施放爆发时伊涅芙攻击力的 6%',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:collect_buffs'},
    {'id': 'character:ineffa.c1', 'name': C1_BUFF_NAME, 'phase': 'action / prepare_reaction_damage',
     'condition': '一命，展开光流屏障护盾后 20 秒内',
     'effect': '队伍的月感电伤害提升，每 100 点伊涅芙攻击力 2.5%，至多 50%',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:prepare_reaction_damage'},
    {'id': 'character:ineffa.c2', 'name': C2_EDICT_NAME, 'phase': 'after_hit',
     'condition': '二命，元素爆发命中敌人', 'effect': '短暂间隔后造成攻击力 300% 的直接月感电伤害',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:after_own_hit'},
    {'id': 'character:ineffa.c4', 'name': C4_NAME, 'phase': 'on_event',
     'condition': '四命，队伍触发月感电反应，4 秒一次', 'effect': '伊涅芙恢复 5 点元素能量',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:on_event'},
    {'id': 'character:ineffa.c6', 'name': C6_NAME, 'phase': 'on_reaction_damage',
     'condition': '六命，载流复合期间雷暴云造成月感电伤害，3.5 秒一次',
     'effect': '造成攻击力 135% 的直接月感电伤害',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:on_reaction_damage'},
    {'id': 'character:ineffa.expire', 'name': '伊涅芙状态到期', 'phase': 'expiry',
     'condition': '护盾、参数重构、载流复合或四命/六命限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.ineffa.mechanics:expire_ineffa'},
    {'id': 'character:ineffa.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.ineffa.definition:talent_level'},
)
