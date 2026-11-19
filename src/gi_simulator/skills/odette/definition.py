"""奥黛塔：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ODETTE

CHARACTER_ID = ODETTE.character_id
ENERGY_MAX = 60

# 直接星超导/星扩散伤害（星烁反应）在 mechanics 中标记 reaction_damage，damage_type 为 None。
DEFINITION = CharacterDefinition.for_character(ODETTE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'cryo', 'attack', 'skill'),
    'coda_tick': DamageComponent('combat2', 'param2', 'cryo', 'attack', 'skill'),
    'coda_conduct': DamageComponent('combat2', 'param3', 'cryo', 'attack', None),
    'coda_swirl': DamageComponent('combat2', 'param4', 'cryo', 'attack', None),
    'plume': DamageComponent('combat2', 'param5', 'cryo', 'attack', 'skill'),
    'plume_conduct': DamageComponent('combat2', 'param6', 'cryo', 'attack', None),
    'plume_swirl': DamageComponent('combat2', 'param7', 'cryo', 'attack', None),
    'wing': DamageComponent('combat2', 'param8', 'cryo', 'attack', 'skill'),
    'wing_conduct': DamageComponent('combat2', 'param9', 'cryo', 'attack', None),
    'wing_swirl': DamageComponent('combat2', 'param10', 'cryo', 'attack', None),
    'burst_slash': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'burst_final': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
    'c1_conduct': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=300, name='破晓终奏·一命星超导'),
    'c1_swirl': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=450, name='破晓终奏·一命星扩散'),
    'c4_conduct': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=66, name='奥黛塔·四命星超导'),
    'c4_swirl': DamageComponent(None, None, 'cryo', 'attack', None, fixed_multiplier=99, name='奥黛塔·四命星扩散'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'double_duration': ('combat2', 'param11'),
    'skill_cooldown': ('combat2', 'param12'),
    'coda_cooldown': ('combat2', 'param13'),
    'dream_bonus': ('combat3', 'param3'),
    'dream_duration': ('combat3', 'param4'),
    'burst_double_duration': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param6'),
    'burst_energy': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '柔板·幻灵夜舞'
BURST_NAME = '疾板·苍羽一梦'
A1_NAME = '获选者的春祭'
A4_NAME = '赤忱者的悲歌'
STELLAR_PASSIVE_NAME = '星耀祝礼·银晓之舞'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME,
                'passive3': STELLAR_PASSIVE_NAME}
CONSTELLATION_NAMES = {'c1': '「不曾起舞的清晨，她望向倒影」', 'c2': '「她想，我要见证雪鹄未见之梦」',
                       'c4': '「向上，坠往恍惚、燃烧的蓝空」', 'c6': '「伸出手，触及苍穹永恒的面容」'}
DOUBLE_NAME = '独舞倒影'
CODA_NAME = '柔板·破晓终奏'
DREAM_NAME = '雪鹄之梦'
SPLENDOR_NAME = '华彩'
TERMS = {DOUBLE_NAME: ('talents', 'combat2'), CODA_NAME: ('talents', 'combat2'), DREAM_NAME: ('talents', 'combat3'),
         SPLENDOR_NAME: ('talents', 'passive1'), '极星辉域': ('talents', 'passive3')}

# 描述中的数值（百分点、层数或秒）；业务代码只引用这些名称。
RECAST_WINDOW = 6
UPGRADE_DURATION = 20  # gcsim：破晓终奏后独舞倒影的舞步附带星烁伤害，持续 20 秒（本地描述未写明）
A1_STACKS = 4
SPLENDOR_BONUS = 15  # gcsim：每层华彩使星烁反应伤害提升 15%（本地描述未写明数值）
A4_THRESHOLD = 1000
A4_PER_100 = 1.5
A4_MAX = 30
STELLAR_BASE_PER_100 = .7
STELLAR_BASE_MAX = 14
C1_EXTRA_STACKS = 2
C1_TRANSFER_RATE = 2
C2_ATTACK_PER_STACK = 7
C2_SHRED = 20
C4_PARTY_RATIO = .5
C4_INTERVAL = 3.5
C6_ELEVATION = 25
C6_ODETTE_EXTRA = 20

# 按帧战斗（gcsim）：倒影首跳在战技召唤后 134 帧、爆发召唤后 252 帧；拂羽后 109 帧接旋翼，旋翼后 125 帧接拂羽；
# 破晓终奏后 52 帧以拂羽重新开始；华彩每 59.25 帧转移一次；四命协同攻击 5 帧后命中。
SKILL_SUMMON_FRAME = 23
BURST_SUMMON_FRAME = 1
SKILL_FIRST_TICK = 134
BURST_FIRST_TICK = 252
PLUME_TO_WING = 109
WING_TO_PLUME = 125
CODA_FINAL_FRAME = 62
CODA_RESTART_DELAY = 52
SPLENDOR_TICK_FRAMES = 59.25
C4_DELAY_FRAMES = 5

STELLAR_REACTIONS = ('stellar_conduct', 'stellar_swirl')


MECHANISMS = (
    {'id': 'character:odette.stellar_enable', 'name': '星耀祝礼·银晓之舞', 'phase': 'reaction_capabilities',
     'condition': '奥黛塔在队伍中', 'effect': '队伍的超导/冰扩散转为星超导/星扩散',
     'implementation': 'gi_simulator.skills.odette.mechanics:reaction_capabilities'},
    {'id': 'character:odette.stellar_base', 'name': '星烁基础伤害提升', 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成星超导或星扩散伤害',
     'effect': '基于奥黛塔攻击力，每 100 点提升 0.7% 基础伤害，至多 14%',
     'implementation': 'gi_simulator.skills.odette.mechanics:prepare_reaction_damage'},
    {'id': 'character:odette.double', 'name': '独舞倒影', 'phase': 'action',
     'condition': '施放元素战技或元素爆发', 'effect': '召唤或刷新独舞倒影，交替以拂羽、旋翼舞步造成冰元素伤害',
     'implementation': 'gi_simulator.skills.odette.mechanics:summon_double'},
    {'id': 'character:odette.coda', 'name': '柔板·破晓终奏', 'phase': 'action',
     'condition': '施放战技或爆发后六秒内再次施放元素战技',
     'effect': '三次冰元素伤害后造成一次星超导（辉映·星扩散时为星扩散）伤害，之后二十秒倒影舞步附带星烁伤害',
     'implementation': 'gi_simulator.skills.odette.mechanics:build_effects'},
    {'id': 'character:odette.double_stellar', 'name': '舞步星烁伤害', 'phase': 'action',
     'condition': '破晓终奏后二十秒内且奥黛塔处于辉映状态', 'effect': '拂羽/旋翼舞步额外造成对应星烁伤害',
     'implementation': 'gi_simulator.skills.odette.mechanics:build_effects'},
    {'id': 'character:odette.dream', 'name': '雪鹄之梦', 'phase': 'action / prepare_reaction_damage',
     'condition': '元素爆发最终段命中后二十秒内', 'effect': '奥黛塔造成的星烁反应伤害提升；四命时其他角色获得一半',
     'implementation': 'gi_simulator.skills.odette.mechanics:prepare_reaction_damage'},
    {'id': 'character:odette.a1_splendor', 'name': '华彩', 'phase': 'action / prepare_reaction_damage',
     'condition': '突破一，召唤独舞倒影；奥黛塔在后台时每秒向队友转移一层（一命两层）',
     'effect': '每层使持有者的星烁反应伤害提升 15%，倒影退场时清除',
     'implementation': 'gi_simulator.skills.odette.mechanics:transfer_in_place'},
    {'id': 'character:odette.a4_glimmer', 'name': '赤忱者的悲歌', 'phase': 'before_hit',
     'condition': '突破四，奥黛塔造成直接星烁伤害', 'effect': '攻击力超过 1000 的部分每 100 点额外造成原本 1.5% 伤害，至多 30%',
     'implementation': 'gi_simulator.skills.odette.mechanics:apply_a4'},
    {'id': 'character:odette.c1_extra', 'name': '一命追加星烁', 'phase': 'action',
     'condition': '一命施放破晓终奏', 'effect': '共舞结束时追加攻击力 300% 星超导或 450% 星扩散伤害；华彩多两层、转移加速',
     'implementation': 'gi_simulator.skills.odette.mechanics:build_effects'},
    {'id': 'character:odette.c2', 'name': '二命攻击力与减抗', 'phase': 'buffs',
     'condition': '二命，独舞倒影在场', 'effect': '每层华彩攻击力 +7%；奥黛塔处于辉映时敌人冰与雷/风抗性 -20%',
     'implementation': 'gi_simulator.skills.odette.mechanics:collect_buffs'},
    {'id': 'character:odette.c4_strike', 'name': '四命协同攻击', 'phase': 'on_reaction_damage',
     'condition': '四命，队伍角色造成星烁反应伤害，3.5 秒限频', 'effect': '造成攻击力 66% 星超导或 99% 星扩散伤害',
     'implementation': 'gi_simulator.skills.odette.mechanics:on_reaction_damage'},
    {'id': 'character:odette.c6_elevation', 'name': '六命擢升', 'phase': 'prepare_reaction_damage',
     'condition': '六命，独舞倒影在场且持有华彩', 'effect': '星烁反应伤害擢升 25%，奥黛塔再擢升 20%；奥黛塔的华彩不再减少',
     'implementation': 'gi_simulator.skills.odette.mechanics:prepare_reaction_damage'},
    {'id': 'character:odette.expire', 'name': '奥黛塔状态到期', 'phase': 'expiry',
     'condition': '倒影、破晓终奏窗口、舞步强化、雪鹄之梦或四命限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.odette.mechanics:expire_odette'},
    {'id': 'character:odette.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.odette.definition:talent_level'},
)
