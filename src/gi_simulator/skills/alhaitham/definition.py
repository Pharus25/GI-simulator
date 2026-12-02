"""艾尔海森：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import ALHAITHAM

CHARACTER_ID = ALHAITHAM.character_id
CONSTELLATION_RECORD_ID = 7801
ENERGY_MAX = 70

# 突进、光幕与爆发为攻击力倍率 + 元素精通附加基础伤害（命中阶段由 mechanics.apply_hit_modifiers 追加）。
DEFINITION = CharacterDefinition.for_character(ALHAITHAM, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal', name='溯因反绎法 · 三段伤害 · 1'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal', name='溯因反绎法 · 三段伤害 · 2'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'charged_attack_1': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged', name='溯因反绎法 · 重击伤害 · 1'),
    'charged_attack_2': DamageComponent('combat1', 'param8', 'none', 'attack', 'charged', name='溯因反绎法 · 重击伤害 · 2'),
    'plunge_collision': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param12', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill', name='共相·理式摹写 · 突进攻击伤害'),
    'projection_1': DamageComponent('combat2', 'param4', 'dendro', 'attack', 'skill',
                                    name='琢光镜 · 1枚光幕攻击伤害'),
    'projection_2': DamageComponent('combat2', 'param6', 'dendro', 'attack', 'skill',
                                    name='琢光镜 · 2枚光幕攻击伤害'),
    'projection_3': DamageComponent('combat2', 'param8', 'dendro', 'attack', 'skill',
                                    name='琢光镜 · 3枚光幕攻击伤害'),
    'burst': DamageComponent('combat3', 'param1', 'dendro', 'attack', 'burst', name='殊境·显象缚结 · 单次伤害'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_mastery': ('combat2', 'param2'),
    'projection_interval': ('combat2', 'param3'),
    'projection_1_mastery': ('combat2', 'param5'),
    'projection_2_mastery': ('combat2', 'param7'),
    'projection_3_mastery': ('combat2', 'param9'),
    'mirror_decay': ('combat2', 'param10'),
    'skill_cooldown': ('combat2', 'param11'),
    'burst_mastery': ('combat3', 'param2'),
    'burst_hits_0': ('combat3', 'param3'),
    'burst_hits_1': ('combat3', 'param4'),
    'burst_hits_2': ('combat3', 'param5'),
    'burst_hits_3': ('combat3', 'param6'),
    'burst_cooldown': ('combat3', 'param7'),
    'burst_energy': ('combat3', 'param8'),
})

talent_level = DEFINITION.talent_level

NORMAL_NAME = '溯因反绎法'
SKILL_NAME = '共相·理式摹写'
BURST_NAME = '殊境·显象缚结'
A1_NAME = '四因订顽'
A4_NAME = '谜林道破'
TALENT_NAMES = {'combat1': NORMAL_NAME, 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '直观'
C2_NAME = '辩章'
C4_NAME = '义贯'
C6_NAME = '正理'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
MIRROR_NAME = '琢光镜'
PROJECTION_NAME = '光幕攻击'
TERMS = {MIRROR_NAME: ('talents', 'combat2'), '殊相缚境': ('talents', 'combat3')}

MAX_MIRRORS = 3
# 施放战技时：产生 1 枚，若未持有则额外 1 枚。爆发 2 秒后产生 3 − 消耗数（六命固定 3 枚）。
SKILL_MIRRORS = 1
SKILL_EXTRA_MIRRORS = 1
BURST_MIRRORS = 3
# 附魔与光幕触发：普通攻击、重击与下落攻击。
INFUSION_DAMAGE_TYPES = ('normal', 'charged', 'plunge')

A1_INTERVAL = 12
A4_BONUS_PER_MASTERY = 0.1
A4_BONUS_MAX = 100
C1_REDUCTION = 1.2
C1_INTERVAL = 1
C2_MASTERY = 50
C2_DURATION = 8
C2_STACKS = 4
C4_MASTERY = 30
C4_DENDRO_BONUS = 10
C4_DURATION = 15
C6_CRIT_RATE = 10
C6_CRIT_DAMAGE = 70
C6_DURATION = 6

# 按帧战斗（gcsim）：战技点按第 15 帧（长按第 23 帧）产生琢光镜并开始冷却；光幕攻击 1.6 秒一次（取上游
# 光幕攻击间隔），触发后 1 / 2 / 3 枚分别在第 39 / 28、37 / 32、41、51 帧命中（gcsim 的 1、2 枚另有左右两种
# 各 50% 的命中帧，这里固定取左侧）；光幕命中产 1 个草元素微粒（1.5 秒一次）。爆发施放时立即消耗琢光镜，
# 第 184 帧若艾尔海森仍在场则产生琢光镜。琢光镜每 4 秒（上游 param10；gcsim 为 233 帧）消失一枚，
# 从持有数由 0 变为正数或溢出时重新计时。
SKILL_MIRROR_FRAME = 15
SKILL_HOLD_MIRROR_FRAME = 23
BURST_MIRROR_FRAME = 184
PARTICLE_GATE_FRAMES = 90

# gcsim ``low_plunge[short=1]``：长按战技后的下落攻击省去 20 帧（命中与全部衔接帧提前）。
LOW_PLUNGE_PARAMS = frozenset({'short'})
SHORT_PLUNGE_SKIP = 20

MECHANISMS = (
    {'id': 'character:alhaitham.mirror', 'name': MIRROR_NAME, 'phase': 'action',
     'condition': '施放共相·理式摹写（点按或长按）', 'effect': '产生 1 枚琢光镜，未持有时额外 1 枚；至多 3 枚',
     'implementation': 'gi_simulator.skills.alhaitham.mechanics:gain_mirrors'},
    {'id': 'character:alhaitham.infusion', 'name': f'{MIRROR_NAME}·草元素转化', 'phase': 'before_hit',
     'condition': '持有琢光镜时，艾尔海森的普通攻击、重击与下落攻击', 'effect': '转为无法被附魔覆盖的草元素伤害',
     'implementation': 'gi_simulator.skills.alhaitham.mechanics:infuse'},
    {'id': 'character:alhaitham.projection', 'name': PROJECTION_NAME, 'phase': 'battle',
     'condition': '艾尔海森在场、持有琢光镜，普通攻击、重击或下落攻击命中敌人（1.6 秒一次）',
     'effect': '按琢光镜数量造成 1～3 次草元素伤害（攻击力 + 元素精通）；命中产 1 个草元素微粒（1.5 秒一次）',
     'implementation': 'gi_simulator.skills.alhaitham.battle:battle_adapter'},
    {'id': 'character:alhaitham.mirror_decay', 'name': f'{MIRROR_NAME}·消失', 'phase': 'expiry',
     'condition': '琢光镜持有期间每 4 秒；艾尔海森退场', 'effect': '琢光镜逐枚消失；退场时全部消失',
     'implementation': 'gi_simulator.skills.alhaitham.mechanics:expire_in_place'},
    {'id': 'character:alhaitham.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '消耗全部琢光镜，造成 4 + 2 × 消耗数次草元素伤害；2 秒后若在场，产生 3 − 消耗数枚',
     'implementation': 'gi_simulator.skills.alhaitham.mechanics:build_effects'},
    {'id': 'character:alhaitham.a1', 'name': A1_NAME, 'phase': 'battle',
     'condition': '突破一，按帧战斗中重击或下落攻击命中敌人（12 秒一次）', 'effect': '产生 1 枚琢光镜（先于本次光幕攻击判定）',
     'implementation': 'gi_simulator.skills.alhaitham.battle:battle_adapter'},
    {'id': 'character:alhaitham.a4', 'name': A4_NAME, 'phase': 'before_hit',
     'condition': '突破四，光幕攻击与殊境·显象缚结造成伤害', 'effect': '每点元素精通使伤害提升 0.1%，至多 100%（命中时读取）',
     'implementation': 'gi_simulator.skills.alhaitham.mechanics:apply_hit_modifiers', 'snapshot': 'live'},
    {'id': 'character:alhaitham.c1', 'name': C1_NAME, 'phase': 'battle',
     'condition': '一命，按帧战斗中光幕攻击命中敌人（1 秒一次）', 'effect': '共相·理式摹写冷却时间减少 1.2 秒',
     'implementation': 'gi_simulator.skills.alhaitham.battle:battle_adapter'},
    {'id': 'character:alhaitham.c2', 'name': C2_NAME, 'phase': 'action',
     'condition': '二命，每产生 1 枚琢光镜（数量已达上限也触发）', 'effect': '元素精通提升 50 点，持续 8 秒，至多 4 层，独立计时',
     'implementation': 'gi_simulator.skills.alhaitham.mechanics:gain_mirrors'},
    {'id': 'character:alhaitham.c4', 'name': C4_NAME, 'phase': 'action',
     'condition': '四命，施放殊境·显象缚结', 'effect': '每消耗 1 枚使其他角色元素精通提升 30 点；每产生 1 枚使艾尔海森获得 10% 草元素伤害加成；持续 15 秒',
     'implementation': 'gi_simulator.skills.alhaitham.mechanics:build_effects'},
    {'id': 'character:alhaitham.c6', 'name': C6_NAME, 'phase': 'action / buffs',
     'condition': '六命：爆发后固定产生 3 枚；产生琢光镜时数量已达上限', 'effect': '暴击率提升 10%、暴击伤害提升 70%，持续 6 秒；持续期间再次触发则剩余时间增加 6 秒',
     'implementation': 'gi_simulator.skills.alhaitham.mechanics:gain_mirrors'},
    {'id': 'character:alhaitham.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.alhaitham.definition:talent_level'},
)
