"""纳西妲：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import NAHIDA

CHARACTER_ID = NAHIDA.character_id
ENERGY_MAX = 50

# 灭净三业为攻击力倍率 + 元素精通附加基础伤害（命中阶段追加）。
DEFINITION = CharacterDefinition.for_character(NAHIDA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'dendro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'dendro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'dendro', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'dendro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'dendro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'dendro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'dendro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'dendro', 'attack', 'plunge'),
    'skill_press': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param2', 'dendro', 'attack', 'skill'),
    'tri_karma': DamageComponent('combat2', 'param3', 'dendro', 'attack', 'skill'),
    'c6_karma': DamageComponent(None, None, 'dendro', 'attack', 'skill', fixed_multiplier=200,
                                name='灭净三业·业障除'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'tri_karma_mastery': ('combat2', 'param4'),
    'tri_karma_interval': ('combat2', 'param5'),
    'seed_duration': ('combat2', 'param6'),
    'press_cooldown': ('combat2', 'param7'),
    'hold_cooldown': ('combat2', 'param8'),
    'pyro_bonus_1': ('combat3', 'param1'),
    'pyro_bonus_2': ('combat3', 'param2'),
    'electro_reduction_1': ('combat3', 'param3'),
    'electro_reduction_2': ('combat3', 'param4'),
    'hydro_extension_1': ('combat3', 'param5'),
    'hydro_extension_2': ('combat3', 'param6'),
    'shrine_duration': ('combat3', 'param7'),
    'burst_cooldown': ('combat3', 'param8'),
    'burst_energy': ('combat3', 'param9'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '所闻遍计'
BURST_NAME = '心景幻成'
A1_NAME = '净善摄受明论'
A4_NAME = '慧明缘觉智论'
TALENT_NAMES = {'combat1': '行相', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '心识蕴藏之种'
C2_NAME = '正等善见之根'
C4_NAME = '比量现行之茎'
C6_NAME = '大辨圆成之实'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SEED_NAME = '蕴种印'
KARMA_NAME = '灭净三业'
SHRINE_NAME = '摩耶之殿'
TERMS = {SEED_NAME: ('talents', 'combat2'), KARMA_NAME: ('talents', 'combat2'), SHRINE_NAME: ('talents', 'combat3')}

A1_RATIO = 25
A1_CAP = 250
A4_THRESHOLD = 200
A4_BONUS_PER_EM = .1
A4_BONUS_MAX = 80
A4_CRIT_PER_EM = .03
A4_CRIT_MAX = 24
C2_FIXED_CRIT_RATE = 20
C2_FIXED_CRIT_DAMAGE = 100
C2_DEFENSE_SHRED = 30
C2_SHRED_DURATION = 8
C2_LUNAR_CRIT_RATE = 10
C2_LUNAR_CRIT_DAMAGE = 20
C4_MASTERY = 100  # 单目标：1 名处于蕴种印的敌人
C6_MASTERY_RATIO = 400
C6_DURATION = 10
C6_MAX = 6
C6_INTERVAL = .2

# 按帧战斗（gcsim）：点按第 13 帧命中；长按（默认 1 帧蓄力）第 34 帧命中；灭净三业在触发后 3 帧命中，命中产球：
# 7 秒一次，3 个草元素微粒；爆发第 66 帧展开摩耶之殿；六命业障除在命中后 1 帧。
SHRINE_START_FRAME = 66
KARMA_DELAY_FRAMES = 3
C6_DELAY_FRAMES = 1
PARTICLE_GATE_FRAMES = 420
PARTICLE_COUNT = 3


MECHANISMS = (
    {'id': 'character:nahida.seed', 'name': SEED_NAME, 'phase': 'after_hit',
     'condition': '元素战技命中', 'effect': '为敌人施加 25 秒蕴种印（本次命中自身触发的反应先于施加，不触发灭净三业）',
     'implementation': 'gi_simulator.skills.nahida.mechanics:after_hit'},
    {'id': 'character:nahida.tri_karma', 'name': KARMA_NAME, 'phase': 'on_event / on_reaction_damage',
     'condition': '对蕴种印敌人触发元素反应，或其受到绽放 / 超绽放 / 烈绽放伤害，且间隔就绪',
     'effect': '造成攻击力与元素精通计算的草元素战技伤害',
     'implementation': 'gi_simulator.skills.nahida.mechanics:trigger_karma'},
    {'id': 'character:nahida.shrine', 'name': SHRINE_NAME, 'phase': 'action',
     'condition': '施放元素爆发（单目标：纳西妲与当前场上角色始终在领域内）',
     'effect': '按队伍火 / 雷 / 水角色数：灭净三业增伤、触发间隔缩短、领域时长延长',
     'implementation': 'gi_simulator.skills.nahida.mechanics:element_counts'},
    {'id': 'character:nahida.a1', 'name': A1_NAME, 'phase': 'buffs',
     'condition': '突破一，摩耶之殿持续期间', 'effect': '当前场上角色元素精通提升队伍最高精通的 25%（施放时计算，至多 250）',
     'implementation': 'gi_simulator.skills.nahida.mechanics:collect_buffs'},
    {'id': 'character:nahida.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '突破四，灭净三业', 'effect': '精通超过 200 的部分每点：伤害 +0.1%（至多 80%）、暴击率 +0.03%（至多 24%）',
     'implementation': 'gi_simulator.skills.nahida.mechanics:apply_hit_modifiers'},
    {'id': 'character:nahida.c1', 'name': C1_NAME, 'phase': 'action',
     'condition': '一命', 'effect': '计算摩耶之殿元素角色数时，火、雷、水各额外计入 1 名',
     'implementation': 'gi_simulator.skills.nahida.mechanics:element_counts'},
    {'id': 'character:nahida.c2', 'name': C2_NAME, 'phase': 'prepare_reaction_damage / on_event',
     'condition': '二命，敌人处于蕴种印', 'effect': '燃烧 / 绽放类可暴击（20% / 100%）；月绽放暴击率 +10%、暴伤 +20%；激化类反应后防御降低 30%',
     'implementation': 'gi_simulator.skills.nahida.mechanics:prepare_reaction_damage'},
    {'id': 'character:nahida.c4', 'name': C4_NAME, 'phase': 'buffs',
     'condition': '四命，敌人处于蕴种印', 'effect': '纳西妲元素精通提升 100 点（单目标）',
     'implementation': 'gi_simulator.skills.nahida.mechanics:collect_buffs'},
    {'id': 'character:nahida.c6', 'name': C6_NAME, 'phase': 'after_hit',
     'condition': '六命，施放爆发后 10 秒内普攻或重击命中蕴种印敌人，0.2 秒一次、至多 6 次',
     'effect': '攻击力 200% + 元素精通 400% 的草元素战技伤害',
     'implementation': 'gi_simulator.skills.nahida.mechanics:after_hit'},
    {'id': 'character:nahida.expire', 'name': '纳西妲状态到期', 'phase': 'expiry',
     'condition': '蕴种印、摩耶之殿、六命或限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.nahida.mechanics:expire_nahida'},
    {'id': 'character:nahida.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.nahida.definition:talent_level'},
)
