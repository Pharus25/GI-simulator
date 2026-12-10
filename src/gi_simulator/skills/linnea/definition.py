"""莉奈娅：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.catalog.characters import LINNEA
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent

CHARACTER_ID = LINNEA.character_id
ENERGY_MAX = 60

# 直接月结晶伤害（加力重锤、百万吨重锤）在 mechanics 中标记 reaction_damage，damage_type 为 None。
# 满蓄力瞄准射击为岩元素伤害，其余普攻、非蓄力瞄准射击与下落攻击为物理伤害。
DEFINITION = CharacterDefinition.for_character(LINNEA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param4', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param5', 'geo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'lumi_pummel': DamageComponent('combat2', 'param1', 'geo', 'defense', 'skill'),
    'lumi_heavy': DamageComponent('combat2', 'param2', 'geo', 'defense', None),
    'lumi_megaton': DamageComponent('combat2', 'param3', 'geo', 'defense', None),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'lumi_duration': ('combat2', 'param4'),
    'skill_cooldown': ('combat2', 'param5'),
    'burst_initial_heal_flat': ('combat3', 'param1'),
    'burst_initial_heal_percent': ('combat3', 'param2'),
    'burst_tick_heal_flat': ('combat3', 'param3'),
    'burst_tick_heal_percent': ('combat3', 'param4'),
    'burst_heal_duration': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param6'),
    'burst_energy': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '对策·露米呀吼吼！'
BURST_NAME = '备忘·绝境生存指南'
A1_NAME = '野外观察手记'
A4_NAME = '万类博物图鉴'
LUNAR_PASSIVE_NAME = '月兆祝赐·栖地考察'
TALENT_NAMES = {
    'combat1': '捕获方案',
    'combat2': SKILL_NAME,
    'combat3': BURST_NAME,
    'passive1': A1_NAME,
    'passive2': A4_NAME,
    'passive3': LUNAR_PASSIVE_NAME,
}

C1_NAME = '未完成的分类'
C2_NAME = '喜或悲的谕告'
C4_NAME = '专家的直感觉'
C6_NAME = '黄金猎犬之梦'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}

LUMI_NAME = '露米'
CATALOG_NAME = '历览编录'
TERMS = {
    '超厉害形态': ('talents', 'combat2'),
    '普通厉害形态': ('talents', 'combat2'),
    '究极厉害形态': ('talents', 'combat2'),
    '百万吨重锤': ('constellations', 'c1'),
    CATALOG_NAME: ('constellations', 'c1'),
}

# 上游描述中的数值（百分点、点数、层数或秒）；validation.py 核对描述。
A1_SHRED = 15
A1_GLEAM_SHRED = 15
A4_MASTERY_RATIO = 5
LUNAR_BASE_PER_100 = .7
LUNAR_BASE_MAX = 14
C1_STACKS = 6
C1_DURATION = 10
C1_MAX_STACKS = 18
C1_DEFENSE_RATIO = 75
C1_MEGATON_MAX_STACKS = 5
C1_MEGATON_DEFENSE_RATIO = 150
C2_DURATION = 8
C2_CRIT_DAMAGE = 40
C2_MEGATON_CRIT_DAMAGE = 150
C4_DURATION = 5
C4_DEFENSE_PERCENT = 25
C6_CONSUME_MULT = 2
C6_BONUS_MULT = 1.5
C6_GLEAM_ELEVATION = 25

# ellen.wiki：命中时 3 个岩元素微粒，产球冷却 9 秒；捶捶乱打 1U / 3 hits / 2.5s 标准 ICD。
# 加力重锤、百万吨重锤为直接月结晶，0U、不计 ICD（Fandom Advanced Properties；ellen.wiki 究极厉害形态元素量为空）。
PARTICLE_COUNT = 3
PARTICLE_GATE_FRAMES = 540  # 普通厉害形态按同一冷却产球（未查到，使用默认值）
LUMI_ICD_FRAMES = 150
LUMI_ICD_HITS = 3

# 露米攻击节奏取 LUNABASE Simulator 的时间轴（sim.lunabase.wiki，hits.json / combo.json）：
# 超厉害形态施放后 108 帧首次攻击，每次捶捶乱打 2 段相隔 21 帧，两次攻击相隔 141 帧；三次攻击一轮，
# 有月笼时第三次换成加力重锤：第二次捶捶乱打后 109 帧命中，再过 61 帧开始下一轮；没有月笼时第三次仍是捶捶乱打，
# 节奏不变（相隔 141 帧）。普通厉害形态在百万吨重锤命中后 132 帧首次攻击，之后每 321 帧一次。
# 投喂动作帧数取实测：连续点按 60 帧，完成后即可取消/切人并锁定面板，露米约在第 100 帧命中百万吨重锤；
# 连续点按期间露米停止攻击，这 60 帧不计入露米持续时间（实测）。普攻/蓄力/施法帧借用 gcsim 同体型弓角色菲谢尔（provisional=true）。
LUMI_FIRST_ATTACK_FRAMES = 108
LUMI_SUPER_INTERVAL_FRAMES = 141
LUMI_HEAVY_DELAY_FRAMES = 109
LUMI_AFTER_HEAVY_FRAMES = 61
LUMI_ATTACKS_PER_CYCLE = 3
LUMI_NORMAL_FIRST_FRAMES = 132
LUMI_NORMAL_INTERVAL_FRAMES = 321
LUMI_PUMMEL_SECOND_HIT_FRAMES = 21
SKILL_FEED_DURATION_FRAMES = 60  # 实测
SKILL_FEED_CANCEL_FRAMES = 60  # 实测：点按完成即可取消/切人
SKILL_FEED_SNAPSHOT_FRAME = 60  # 实测：点按完成时锁定面板，之后切人仍按锁定时（含前台）的增益结算
SKILL_FEED_HIT_FRAME = 100  # 实测约 100 帧
SKILL_FEED_WINDOW_FRAMES = 30  # 实测：战技动作结束后 30 帧内开始连续点按才能投喂
BURST_HEAL_INTERVAL_FRAMES = 60  # 未查到，使用默认值

MECHANISMS = (
    {'id': 'character:linnea.lunar_enable', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
     'condition': '莉奈娅在队伍中', 'effect': '队伍的水元素结晶转为月结晶；莉奈娅计为月兆角色，队伍月兆提升一级',
     'implementation': 'gi_simulator.skills.linnea.mechanics:reaction_capabilities'},
    {'id': 'character:linnea.lunar_base', 'name': '月结晶基础伤害提升', 'phase': 'prepare_reaction_damage',
     'condition': '队伍角色造成月结晶伤害（含直接月结晶）',
     'effect': '基于莉奈娅防御力，每 100 点提升 0.7% 基础伤害，至多 14%',
     'implementation': 'gi_simulator.skills.linnea.mechanics:prepare_reaction_damage'},
    {'id': 'character:linnea.lumi', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
     'condition': '点按战技以超厉害形态召唤露米（持续 25 秒）；战技动作结束后 30 帧内连续点按 skill_feed 投喂',
     'effect': '超厉害形态周期造成 2 段捶捶乱打，三次一轮，有月笼时第三次换成加力重锤（直接月结晶）；加力重锤与百万吨重锤不附着元素；skill_feed 连续点按期间露米停止攻击且不消耗持续时间，百万吨重锤（直接月结晶）按点按完成时锁定的面板结算，命中后转为普通厉害形态；其余攻击按命中时实时属性结算',
     'implementation': 'gi_simulator.skills.linnea.mechanics:build_effects'},
    {'id': 'character:linnea.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发',
     'effect': '首次治疗全队并持续 12 秒治疗当前场上角色（按防御力）；露米不在场时以超厉害形态召唤，在场时仅重置持续时间',
     'implementation': 'gi_simulator.skills.linnea.mechanics:build_effects'},
    {'id': 'character:linnea.a1', 'name': A1_NAME, 'phase': 'action / applied_effects',
     'condition': '突破一，露米在场上',
     'effect': '敌人岩元素抗性降低 15%；月兆·满辉时再降低 15%；露米离场即失效',
     'implementation': 'gi_simulator.skills.linnea.mechanics:apply_lumi_shred'},
    {'id': 'character:linnea.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四',
     'effect': '当前场上角色为月兆角色时提升其元素精通，否则提升莉奈娅自己的元素精通，提升值为莉奈娅防御力的 5%',
     'implementation': 'gi_simulator.skills.linnea.mechanics:collect_buffs'},
    {'id': 'character:linnea.c1', 'name': C1_NAME, 'phase': 'action / on_reaction_state / prepare_reaction_damage',
     'condition': '一命，施放战技或触发月笼谐奏获得 6 层历览编录（持续 10 秒，至多 18 层）',
     'effect': '月结晶伤害消耗 1 层增加防御力×75% 基础伤害；百万吨重锤消耗至多 5 层，每层增加防御力×150%',
     'implementation': 'gi_simulator.skills.linnea.mechanics:prepare_reaction_damage'},
    {'id': 'character:linnea.c2', 'name': C2_NAME, 'phase': 'on_reaction_state / buffs / prepare_reaction_damage / battle resolved',
     'condition': '二命，触发月笼谐奏后 8 秒内；月兆·满辉时加力重锤或百万吨重锤命中',
     'effect': '队伍水/岩角色暴击伤害 +40%，百万吨重锤暴击伤害再 +150%；满辉时加力重锤与百万吨重锤命中触发一次月笼谐奏',
     'implementation': 'gi_simulator.skills.linnea.mechanics:reaction_state'},
    {'id': 'character:linnea.c4', 'name': C4_NAME, 'phase': 'on_reaction_state / buffs',
     'condition': '四命，触发月笼谐奏后 5 秒内',
     'effect': '莉奈娅与当前场上角色防御力各提升 25%（莉奈娅在场上时叠加至 50%）',
     'implementation': 'gi_simulator.skills.linnea.mechanics:collect_buffs'},
    {'id': 'character:linnea.c6', 'name': C6_NAME, 'phase': 'action / on_reaction_state / prepare_reaction_damage',
     'condition': '六命；月兆·满辉',
     'effect': '一命获得时直接叠满 18 层，消耗 2 倍层数且加成为原本的 150%；满辉时队伍月结晶伤害擢升 25%',
     'implementation': 'gi_simulator.skills.linnea.mechanics:prepare_reaction_damage'},
    {'id': 'character:linnea.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在 3 命提升 3 级；爆发在 5 命提升 3 级；总等级封顶 15，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.linnea.definition:talent_level'},
    # 非战斗探索天赋「大师级的冒险者」不模拟。
)
