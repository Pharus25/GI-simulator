"""白术：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import BAIZHU

CHARACTER_ID = BAIZHU.character_id
ENERGY_MAX = 80

DEFINITION = CharacterDefinition.for_character(BAIZHU, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'dendro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'dendro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'dendro', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'dendro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param5', 'dendro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'dendro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'dendro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'dendro', 'attack', 'plunge'),
    'sprite': DamageComponent('combat2', 'param1', 'dendro', 'attack', 'skill'),
    'spiritvein': DamageComponent('combat3', 'param7', 'dendro', 'attack', 'burst'),
    'c2_splice': DamageComponent(None, None, 'dendro', 'attack', 'skill', fixed_multiplier=250, name='游丝徵灵·切'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_heal_hp': ('combat2', 'param2'),
    'skill_heal_flat': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'shield_hp': ('combat3', 'param1'),
    'shield_flat': ('combat3', 'param2'),
    'shield_duration': ('combat3', 'param3'),
    'shield_heal_hp': ('combat3', 'param5'),
    'shield_heal_flat': ('combat3', 'param6'),
    'burst_duration': ('combat3', 'param8'),
    'burst_cooldown': ('combat3', 'param9'),
    'burst_energy': ('combat3', 'param10'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '太素诊要'
BURST_NAME = '愈气全形论'
A1_NAME = '五运终天'
A4_NAME = '在地为化'
TALENT_NAMES = {'combat1': '金匮针解', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '呿吟至微'
C2_NAME = '动静精明'
C4_NAME = '法古观冥'
C6_NAME = '真邪合离'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SPRITE_NAME = '游丝徵灵'
SHIELD_NAME = '无郤气护盾'
WOOD_NAME = '木运之岁'
TERMS = {SPRITE_NAME: ('talents', 'combat2'), SHIELD_NAME: ('talents', 'combat3'), WOOD_NAME: ('talents', 'passive2')}

SPRITE_HITS = 3
A1_HEALING_BONUS = 20
A1_DENDRO_BONUS = 25
A4_HP_CAP = 50000
A4_BLOOM_PER_1000 = 2
A4_CATALYZE_PER_1000 = .8
A4_LUNAR_PER_1000 = .7
A4_DURATION = 6
C2_DAMAGE = 250
C2_HEAL_RATIO = 20
C2_INTERVAL = 5
C4_MASTERY = 80
C4_DURATION = 15
C6_FLAT_HP = 8

# 按帧战斗（gcsim）：游丝徵灵第 13 / 61 / 109 帧命中，第 160 帧返回治疗；首次命中产生 3 或 4 个草元素微粒（各 50%）。
# 爆发第 81 帧展开护盾，第 223 帧起每 146 帧刷新一次（共 5 次，最后一面护盾 152 帧后结束）；刷新或结束时治疗
# 当前场上角色并释放灵气脉（21 帧后释放、再飞行 8 帧）。二命游丝徵灵·切 13 帧后命中，51 帧后治疗。
SHIELD_FIRST_FRAME = 81
# 每面护盾存在 152 帧（gcsim burstShieldExpiry；天赋描述 2.5 秒），刷新间隔更短，只有最后一面会到期。
SHIELD_EXPIRY_FRAMES = 152
REFRESH_FIRST = 223
REFRESH_INTERVAL = 146
LAST_SHIELD_FRAMES = 152  # 第 5 次刷新的护盾到期时再治疗一次；周期总时长 223 + 4 × 146 + 152 = 959 帧写在 timings.json
SPIRITVEIN_DELAY = 29
C2_HIT_DELAY = 13
C2_HEAL_DELAY = 51


MECHANISMS = (
    {'id': 'character:baizhu.sprite', 'name': SPRITE_NAME, 'phase': 'action',
     'condition': '施放元素战技', 'effect': '三次草元素战技伤害，返回后为全队恢复生命值',
     'implementation': 'gi_simulator.skills.baizhu.mechanics:build_effects'},
    {'id': 'character:baizhu.shield', 'name': SHIELD_NAME, 'phase': 'action / periodic',
     'condition': '施放元素爆发', 'effect': '护盾每 2.5 秒刷新；刷新或结束时治疗当前场上角色并释放灵气脉',
     'implementation': 'gi_simulator.skills.baizhu.mechanics:shield_refresh'},
    {'id': 'character:baizhu.a1', 'name': A1_NAME, 'phase': 'buffs',
     'condition': '突破一，按当前场上角色的生命值比例', 'effect': '低于 50%：治疗加成 +20%；不低于 50%：草元素伤害加成 +25%',
     'implementation': 'gi_simulator.skills.baizhu.mechanics:collect_buffs'},
    {'id': 'character:baizhu.a4', 'name': WOOD_NAME, 'phase': 'action', 'snapshot': 'live',  # gcsim ReactBonusMod
     'condition': '突破四，受到无郤气护盾治疗', 'effect': '6 秒内该角色的绽放类与燃烧伤害、激化加成、月绽放按白术生命值提升（至多按 50000 计）',
     'implementation': 'gi_simulator.skills.baizhu.mechanics:shield_refresh'},
    {'id': 'character:baizhu.c2', 'name': C2_NAME, 'phase': 'after_hit',
     'condition': '二命，当前场上角色的攻击命中，5 秒一次', 'effect': '攻击力 250% 的草元素战技伤害，并治疗当前场上角色',
     'implementation': 'gi_simulator.skills.baizhu.mechanics:after_hit'},
    {'id': 'character:baizhu.c4', 'name': C4_NAME, 'phase': 'action',
     'condition': '四命，施放元素爆发', 'effect': '全队元素精通提升 80 点，持续 15 秒',
     'implementation': 'gi_simulator.skills.baizhu.mechanics:build_effects'},
    {'id': 'character:baizhu.c6', 'name': C6_NAME, 'phase': 'before_hit',
     'condition': '六命，灵气脉', 'effect': '伤害提高白术生命值上限的 8%（游丝徵灵命中产生护盾未实现）',
     'implementation': 'gi_simulator.skills.baizhu.mechanics:apply_hit_modifiers'},
    {'id': 'character:baizhu.expire', 'name': '白术状态到期', 'phase': 'expiry',
     'condition': '脉摄宣明结束或二命限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.baizhu.mechanics:expire_baizhu'},
    {'id': 'character:baizhu.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.baizhu.definition:talent_level'},
)
