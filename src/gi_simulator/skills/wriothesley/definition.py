"""莱欧斯利：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import WRIOTHESLEY

CHARACTER_ID = WRIOTHESLEY.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(WRIOTHESLEY, {
    # 斥逐拳：法器角色，普攻与重击均为冰元素伤害。寒烈的惩裁强化时倍率另乘战技倍率（见 mechanics）。
    'normal_attack_1': DamageComponent('combat1', 'param1', 'cryo', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'cryo', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'cryo', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param4', 'cryo', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param5', 'cryo', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param6', 'cryo', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param7', 'cryo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'cryo', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'cryo', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'cryo', 'attack', 'plunge'),
    'burst': DamageComponent('combat3', 'param1', 'cryo', 'attack', 'burst'),
    'surging_blade': DamageComponent('combat3', 'param2', 'cryo', 'attack', 'burst'),
    # 启示版（gcsim revelation=1，本地数据未收录）：凌跃拳（gcsim Luster: Vaulting Fist）与六命冰锥为星超导伤害，
    # 不属于任何天赋类型；倍率按重击 / 第五段斥逐拳，冰锥为原本伤害的 60%（其余系数在命中时乘入天赋倍率修正）。
    'luster_vaulting': DamageComponent('combat1', 'param7', 'cryo', 'attack', None, name='凌跃拳·星超导'),
    'luster_icicle': DamageComponent('combat1', 'param7', 'cryo', 'attack', None, name='凌跃拳·星超导·冰锥',
                                     ratio=.6),
    'normal_attack_5_icicle': DamageComponent('combat1', 'param6', 'cryo', 'attack', None,
                                              name='第五段斥逐拳·星超导·冰锥', ratio=.8 * .6),
}, talent_upgrades={'combat1': 3, 'combat3': 5}, extra_parameters={
    'charged_stamina': ('combat1', 'param8'),
    'enhanced_ratio': ('combat2', 'param1'),
    'chilling_hp_cost': ('combat2', 'param2'),
    'chilling_duration': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
    'surging_blade_cooldown': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '冰牙突驰'
BURST_NAME = '黑金狼噬'
A1_NAME = '公理终有辩诉之日'
A4_NAME = '罪业终有报偿之时'
TALENT_NAMES = {'combat1': '迅烈倾霜拳', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '予行恶者以惩惧'
C2_NAME = '予骄暴者以镣锁'
C4_NAME = '予贞苦者以拯赎'
C6_NAME = '予无罪者以念抚'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
CHILLING_NAME = '寒烈的惩裁'
REBUKE_NAME = '恩典之诫'
VAULTING_NAME = '惩戒·凌跃拳'
EDICT_NAME = '检偿之敕'
SURGING_NAME = '流涌之刃'
TERMS = {CHILLING_NAME: ('talents', 'combat2'), REBUKE_NAME: ('talents', 'passive1'),
         VAULTING_NAME: ('talents', 'passive1'), EDICT_NAME: ('talents', 'passive2'),
         SURGING_NAME: ('talents', 'combat3')}

ENHANCE_THRESHOLD = 50   # 生命值高于 50% 时强化斥逐拳
DRAIN_INTERVAL = .1      # 每 0.1 秒至多因此损失一次生命值
A1_THRESHOLD = 60
A1_BONUS = 50
A1_HEAL = 30
A1_INTERVAL = 5
A4_MAX = 5
A4_ATTACK = 6
C1_BONUS = 200
C1_INTERVAL = 2.5
C1_EXTENSION = 4
C2_BONUS = 40
C4_HEAL = 50
C4_ACTIVE_SPEED = 20
C4_ACTIVE_DURATION = 4
C4_PARTY_SPEED = 10
C4_PARTY_DURATION = 6
C6_CRIT_RATE = 10
C6_CRIT_DAMAGE = 80

# 按帧战斗（gcsim）：寒烈的惩裁持续 601 帧（10 秒 + 1 帧），检偿之敕的攻击力加成同样从施放起持续 601 帧，
# 一命的延长与退场都不影响它。强化斥逐拳与惩戒·凌跃拳每次命中产 1 个冰元素微粒（2 秒一次）。
CHILLING_FRAMES = 601
PARTICLE_GATE_FRAMES = 120

# 「启示」版（gcsim ``revelation=1``；本地 genshin-db 只有原版技能，以下数值与时序均取自 gcsim）。成员以
# ``PartyMember.revelation`` 开启；处于北极星领域（辉映·星超导）时进入「辉映·星超导」状态：
# - 寒烈的惩裁强化的第三、五段斥逐拳改为原本 60% / 80% 的星超导伤害（不附着）；莱欧斯利的星超导伤害（直接）+30%。
# - 突破一：生命值低于 60% 时重击改为凌跃拳（不进恩典之诫间隔）：100% 重击倍率的星超导伤害，命中恢复 30% 生命值
#   上限（2 秒一次，四命不提高），不产球。
# - 一命：凌跃拳命中后 5 秒内下一次强化第五段斥逐拳星超导伤害 +50%；强化第五段命中后 5 秒内下一次凌跃拳 +50%
#   （同帧的六命冰锥同样适用）；凌跃拳命中时延长寒烈的惩裁 4 秒（与原版共用每次一次）。
# - 二命（需突破四）：寒烈的惩裁强化期间，处于辉映且检偿之敕 5 层时上述星超导伤害倍率 ×1.5；不处于辉映时强化斥逐拳
#   ×1.25、重击 ×1.3（gcsim 不检查层数）。
# - 四命：处于辉映时莱欧斯利攻击速度 +20%，其余角色 +10%（与溢出治疗的攻速不叠加，辉映期间溢出治疗不再给予攻速）；
#   减伤 25% 不模拟。
# - 六命：处于辉映时强化斥逐拳与凌跃拳暴击率 +10%、暴击伤害 +80%；强化第五段与凌跃拳额外造成原本 60% 的星超导冰锥。
STELLAR_NORMALS = {'normal_attack_3': .6, 'normal_attack_5': .8}
REVELATION_STELLAR_BONUS = 30
LUSTER_THRESHOLD = 60
LUSTER_HEAL = 30
LUSTER_HEAL_INTERVAL = 2
C1_REV_BONUS = 50
C1_REV_DURATION = 5
C2_REV_STELLAR = .5
C2_REV_NORMAL = .25
C2_REV_CHARGED = .3
C4_REV_ACTIVE_SPEED = 20
C4_REV_PARTY_SPEED = 10
REVELATION_NAME = '启示'
LUSTER_NAME = '凌跃拳·星超导'


MECHANISMS = (
    {'id': 'character:wriothesley.chilling', 'name': CHILLING_NAME, 'phase': 'action / before_hit / after_hit',
     'condition': '施放冰牙突驰后 10 秒内（退场解除）', 'effect': '生命值高于 50% 时斥逐拳倍率乘以战技倍率；强化斥逐拳命中时'
     '损失 4.5% 生命值上限（0.1 秒一次）',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:apply_hit_modifiers'},
    {'id': 'character:wriothesley.rebuke', 'name': VAULTING_NAME, 'phase': 'action / after_hit',
     'condition': '突破一，生命值低于 60% 时施放重击（5 秒一次）', 'effect': '重击强化为惩戒·凌跃拳：伤害提升 50%，命中后恢复 30% 生命值上限',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:rebuke_ready'},
    {'id': 'character:wriothesley.a4', 'name': EDICT_NAME, 'phase': 'health / buffs',
     'condition': '突破四，寒烈的惩裁期间场上的莱欧斯利生命值因有效治疗提升或降低（任意来源）',
     'effect': '获得一层检偿之敕（至多 5 层），每层攻击力 +6%；再次施放战技时清零',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:on_health_events'},
    {'id': 'character:wriothesley.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '五段冰锥伤害，之后流涌之刃造成一次不附着的冰元素伤害（10 秒一次）',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:build_effects'},
    {'id': 'character:wriothesley.c1', 'name': C1_NAME, 'phase': 'after_hit',
     'condition': '一命', 'effect': '恩典之诫改为：生命值低于 60% 或寒烈的惩裁期间第五段斥逐拳命中时获得（2.5 秒一次）；'
     '惩戒·凌跃拳伤害提升改为 200%，命中时延长寒烈的惩裁 4 秒（每次一次）',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:after_hit'},
    {'id': 'character:wriothesley.c2', 'name': C2_NAME, 'phase': 'action / before_hit',
     'condition': '二命，寒烈的惩裁期间施放黑金狼噬', 'effect': '每层检偿之敕使本次爆发伤害提升 40%（施放时锁定）',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:apply_hit_modifiers'},
    {'id': 'character:wriothesley.c4', 'name': C4_NAME, 'phase': 'health / battle',
     'condition': '四命', 'effect': '惩戒·凌跃拳的治疗提升为 50%；莱欧斯利受到溢出治疗时，在场则自身攻击速度 +20%（4 秒），'
     '后台则全队攻击速度 +10%（6 秒），后者替换前者',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:on_health_events'},
    {'id': 'character:wriothesley.c6', 'name': C6_NAME, 'phase': 'action / before_hit',
     'condition': '六命，惩戒·凌跃拳', 'effect': '暴击率 +10%、暴击伤害 +80%，并额外造成一次相同的重击伤害（冰锥）',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:apply_hit_modifiers'},
    {'id': 'character:wriothesley.revelation', 'name': f'辉映·星超导·{REVELATION_NAME}', 'phase': 'buffs / before_hit',
     'condition': '启示版（revelation），处于北极星领域（辉映·星超导）且寒烈的惩裁强化中',
     'effect': '强化的第三、五段斥逐拳改为原本 60% / 80% 的星超导伤害（不附着，仍扣血、产球）；莱欧斯利的星超导伤害（直接）+30%',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:apply_hit_modifiers'},
    {'id': 'character:wriothesley.luster', 'name': LUSTER_NAME, 'phase': 'action / after_hit',
     'condition': '启示版突破一，处于辉映·星超导且生命值低于 60% 时施放重击', 'effect': '重击改为 100% 重击倍率的星超导伤害，'
     '命中恢复 30% 生命值上限（2 秒一次），不消耗恩典之诫、不产球',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:luster_ready'},
    {'id': 'character:wriothesley.c1_revelation', 'name': f'{C1_NAME}·{REVELATION_NAME}', 'phase': 'before_hit / after_hit',
     'condition': '启示版一命，处于辉映·星超导', 'effect': '凌跃拳命中后 5 秒内下一次强化第五段、强化第五段命中后 5 秒内下一次凌跃拳'
     '星超导伤害 +50%（同帧冰锥同样适用）；凌跃拳命中延长寒烈的惩裁 4 秒（每次一次）',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:after_hit'},
    {'id': 'character:wriothesley.c2_revelation', 'name': f'{C2_NAME}·{REVELATION_NAME}', 'phase': 'action / before_hit',
     'condition': '启示版二命（需突破四），寒烈的惩裁强化中', 'effect': '处于辉映且检偿之敕 5 层：星超导斥逐拳 / 凌跃拳倍率 ×1.5；'
     '不处于辉映：强化斥逐拳 ×1.25、重击 ×1.3',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:apply_hit_modifiers'},
    {'id': 'character:wriothesley.c4_revelation', 'name': f'{C4_NAME}·{REVELATION_NAME}', 'phase': 'battle',
     'condition': '启示版四命，处于辉映·星超导', 'effect': '莱欧斯利攻击速度 +20%，其余角色 +10%（与溢出治疗攻速不叠加，'
     '期间溢出治疗不再给予攻速）；减伤不模拟',
     'implementation': 'gi_simulator.skills.wriothesley.battle:attack_speed'},
    {'id': 'character:wriothesley.c6_revelation', 'name': f'{C6_NAME}·{REVELATION_NAME}', 'phase': 'action / before_hit',
     'condition': '启示版六命', 'effect': '辉映中的强化斥逐拳与凌跃拳暴击率 +10%、暴击伤害 +80%；强化第五段与凌跃拳额外造成原本 60% 的'
     '星超导冰锥（命中时需仍处于强化状态与辉映）',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:n5_icicle'},
    {'id': 'character:wriothesley.expire', 'name': '莱欧斯利状态到期', 'phase': 'expiry',
     'condition': '寒烈的惩裁、检偿之敕、扣血 / 恩典之诫间隔或四命攻速结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.wriothesley.mechanics:expire_wriothesley'},
    {'id': 'character:wriothesley.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或受队伍天赋加成',
     'effect': '普攻在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.wriothesley.definition:talent_level'},
)
