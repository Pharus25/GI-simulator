"""法尔伽：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import VARKA

CHARACTER_ID = VARKA.character_id
ENERGY_MAX = 60

# 狂飙突进的普攻、重击、四风将起、苍噬与爆发第一段：*_elem 分量在施放时改为队伍转化元素
# （火、水、雷、冰优先级；无则普攻与重击为物理、爆发为风），*_wind 分量固定为风元素。
# 同一段两次命中按 gcsim 的命中顺序排列（二、三段先风后转化元素，其余先转化元素后风）。
DEFINITION = CharacterDefinition.for_character(VARKA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_2_hit_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'normal'),
    'normal_attack_4_hit_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'normal'),
    'normal_attack_5_hit_1': DamageComponent('combat1', 'param8', 'none', 'attack', 'normal'),
    'normal_attack_5_hit_2': DamageComponent('combat1', 'param9', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param10', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param11', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param13', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param14', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param15', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    'storm_1_elem': DamageComponent('combat2', 'param3', 'none', 'attack', 'normal'),
    'storm_2_wind': DamageComponent('combat2', 'param5', 'anemo', 'attack', 'normal'),
    'storm_2_elem': DamageComponent('combat2', 'param4', 'none', 'attack', 'normal'),
    'storm_3_wind': DamageComponent('combat2', 'param7', 'anemo', 'attack', 'normal'),
    'storm_3_elem': DamageComponent('combat2', 'param6', 'none', 'attack', 'normal'),
    'storm_4_elem': DamageComponent('combat2', 'param8', 'none', 'attack', 'normal'),
    'storm_4_wind': DamageComponent('combat2', 'param9', 'anemo', 'attack', 'normal'),
    'storm_5_elem': DamageComponent('combat2', 'param10', 'none', 'attack', 'normal'),
    'storm_5_wind': DamageComponent('combat2', 'param11', 'anemo', 'attack', 'normal'),
    'storm_charged_elem': DamageComponent('combat2', 'param12', 'none', 'attack', 'charged'),
    'storm_charged_wind': DamageComponent('combat2', 'param13', 'anemo', 'attack', 'charged'),
    'four_winds_elem': DamageComponent('combat2', 'param14', 'none', 'attack', 'skill'),
    'four_winds_wind': DamageComponent('combat2', 'param15', 'anemo', 'attack', 'skill'),
    'azure_devour_elem': DamageComponent('combat2', 'param16', 'none', 'attack', 'charged'),
    'azure_devour_wind': DamageComponent('combat2', 'param17', 'anemo', 'attack', 'charged'),
    'burst_1_elem': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'burst_2_wind': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
    'c2': DamageComponent(None, None, 'anemo', 'attack', None, fixed_multiplier=800, name='「待天光破晓」额外攻击'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'mode_duration': ('combat2', 'param2'),
    'four_winds_cooldown': ('combat2', 'param18'),
    'skill_cooldown': ('combat2', 'param19'),
    'skill_hold_cooldown': ('combat2', 'param20'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '烈风终坠'
BURST_NAME = '我即朔风'
A1_NAME = '晓风的行军'
A4_NAME = '风帜的先引'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': '「来吧，朋友，让我们在月下共舞」', 'c2': '「待天光破晓，我们便要踏上征途」',
                       'c3': '「朋友，莫要再饮令人落泪的苦酒」', 'c4': '「因为无人能夺去我们歌唱的自由」',
                       'c5': '「斟满杯中佳酿吧，暴君来了又去」', 'c6': '「我心爱的蒙德呀，依然屹立如初」'}
MODE_NAME = '狂飙突进'
FOUR_WINDS_NAME = '四风将起'
AZURE_DEVOUR_NAME = '苍噬'
OATH_NAME = '苍牙之誓'
BREW_NAME = '歌中的佳酿'
TERMS = {MODE_NAME: ('talents', 'combat2'), FOUR_WINDS_NAME: ('talents', 'combat2'),
         AZURE_DEVOUR_NAME: ('talents', 'combat2'), OATH_NAME: ('talents', 'passive2'),
         BREW_NAME: ('constellations', 'c1')}

# 转化元素的优先级（爆发第一段、突破一同此）。
CONVERSION_PRIORITY = ('pyro', 'hydro', 'electro', 'cryo')

# 描述中的数值；业务代码只引用这些名称。
MODE_DURATION = 12
SKILL_COOLDOWN = 16
FOUR_WINDS_COOLDOWN = 11
AZURE_DEVOUR_HITS = 2          # 苍噬：转化元素与风元素各两次
A1_BONUS_PER_1000_ATK = 10
A1_MAX_BONUS = 25
A1_MULTIPLIERS = (1.0, 1.4, 2.2)
A4_BONUS_PER_STACK = 7.5
A4_DURATION = 8
A4_MAX_STACKS = 4
A4_MEMBER_INTERVAL = 1
C1_MULTIPLIER = 2
C4_BONUS = 20
C4_DURATION = 10
C6_CRIT_DAMAGE_PER_STACK = 20

# 本地数据未给出的机制，按 gcsim：
FOUR_WINDS_CHARGES = 2         # 四风将起两次可用次数，依次恢复
FOUR_WINDS_REDUCTION = .5      # 狂飙突进普攻每一下命中缩短当前恢复 0.5 秒
RITE_FOUR_WINDS_REDUCTION = 1  # 队伍有魔导·秘仪（至少两名魔女会成员，见 catalog.affiliations）时 1 秒
MAX_REDUCTIONS = 15            # 每次狂飙突进至多缩短 15 次
BURST_MODE_EXTENSION = 2.3     # 元素爆发延长狂飙突进 2.3 秒（描述未提及，gcsim 实测）
C6_WINDOW = 3                  # 六命「短暂时间」按 3 秒
SKILL_PARTICLES = 6
NORMAL_WINDUP = 5              # 从待机、冲刺、跳跃、切人起手的普攻前摇
CHARGED_WINDUP = 14            # 非普攻、重击之后起手的重击前摇
C2_DELAY_FRAMES = 10           # gcsim 亦为暂定


MECHANISMS = (
    {'id': 'character:varka.mode', 'name': '狂飙突进', 'phase': 'action',
     'condition': '点按元素战技', 'effect': '风元素伤害，进入十二秒狂飙突进；四风将起两次可用次数全部进入冷却；退场时结束',
     'implementation': 'gi_simulator.skills.varka.mechanics:enter_mode'},
    {'id': 'character:varka.storm_attacks', 'name': '狂飙突进·普攻与重击', 'phase': 'action',
     'condition': '处于狂飙突进', 'effect': '普攻与重击改用狂飙突进倍率，双剑分别造成转化元素（无则物理）与风元素伤害；不可下落攻击',
     'implementation': 'gi_simulator.skills.varka.mechanics:build_effects'},
    {'id': 'character:varka.four_winds', 'name': '四风将起', 'phase': 'action',
     'condition': '狂飙突进中、队伍有火水雷冰角色且有可用次数', 'effect': '战技改为四风将起；重击改为不耗体力的苍噬；各消耗一次可用次数（十一秒依次恢复）',
     'implementation': 'gi_simulator.skills.varka.mechanics:use_four_winds'},
    {'id': 'character:varka.cd_reduction', 'name': '四风将起冷却缩短', 'phase': 'action',
     'condition': '狂飙突进中的普攻（gcsim）', 'effect': '每一下命中缩短当前恢复 0.5 秒（魔导·秘仪时 1 秒），每次狂飙突进至多 15 次',
     'implementation': 'gi_simulator.skills.varka.mechanics:reduce_recovery'},
    {'id': 'character:varka.burst', 'name': '我即朔风', 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '两段伤害，第一段按优先级转为转化元素；延长狂飙突进 2.3 秒（gcsim）',
     'implementation': 'gi_simulator.skills.varka.mechanics:build_effects'},
    {'id': 'character:varka.a1', 'name': '晓风的行军', 'phase': 'buffs / before_hit',
     'condition': '突破一；队伍有火水雷冰角色（伤害加成）', 'effect': '每 1000 攻击力风与转化元素伤害加成 +10%（至多 25%）；按队伍构成狂飙突进的攻击造成 140% / 220% 伤害',
     'implementation': 'gi_simulator.skills.varka.mechanics:apply_hit_modifiers'},
    {'id': 'character:varka.a4', 'name': '风帜的先引', 'phase': 'on_event / before_hit',
     'condition': '突破四，队伍中角色触发扩散或星扩散（每名角色 1 秒一次）', 'effect': '苍牙之誓：普攻、重击、苍噬、四风将起伤害每层 +7.5%，8 秒，至多 4 层',
     'implementation': 'gi_simulator.skills.varka.mechanics:on_swirl'},
    {'id': 'character:varka.c1', 'name': '「来吧，朋友，让我们在月下共舞」', 'phase': 'action / before_hit',
     'condition': '一命，进入狂飙突进', 'effect': '额外获得一次四风将起；歌中的佳酿使下一次四风将起或苍噬造成 200% 伤害',
     'implementation': 'gi_simulator.skills.varka.mechanics:apply_hit_modifiers'},
    {'id': 'character:varka.c2', 'name': '「待天光破晓，我们便要踏上征途」', 'phase': 'action',
     'condition': '二命，施放四风将起或苍噬', 'effect': '额外造成 800% 攻击力风元素伤害',
     'implementation': 'gi_simulator.skills.varka.mechanics:use_four_winds'},
    {'id': 'character:varka.c4', 'name': '「因为无人能夺去我们歌唱的自由」', 'phase': 'on_event',
     'condition': '四命，法尔伽触发扩散或星扩散', 'effect': '全队风元素与参与元素伤害加成 +20%，10 秒',
     'implementation': 'gi_simulator.skills.varka.mechanics:on_swirl'},
    {'id': 'character:varka.c6', 'name': '「我心爱的蒙德呀，依然屹立如初」', 'phase': 'action / buffs',
     'condition': '六命', 'effect': '四风将起后三秒内一次免费苍噬，苍噬后三秒内一次免费四风将起（免费的不再触发）；每层苍牙之誓暴击伤害 +20%',
     'implementation': 'gi_simulator.skills.varka.mechanics:use_four_winds'},
    {'id': 'character:varka.expire', 'name': '法尔伽状态到期', 'phase': 'expiry',
     'condition': '狂飙突进、苍牙之誓、六命窗口或每名角色的叠层间隔结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.varka.mechanics:expire_varka'},
    {'id': 'character:varka.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.varka.definition:talent_level'},
)
