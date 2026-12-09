"""妮露：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import NILOU

CHARACTER_ID = NILOU.character_id
ENERGY_MAX = 70

# 翩转状态下的剑舞步 / 旋舞步与水月 / 水轮为按生命值上限计算的水元素战技伤害（上游 combat2）。
DEFINITION = CharacterDefinition.for_character(NILOU, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param4', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param5', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'skill'),
    'sword_dance_1': DamageComponent('combat2', 'param6', 'hydro', 'hp', 'skill'),
    'sword_dance_2': DamageComponent('combat2', 'param7', 'hydro', 'hp', 'skill'),
    'luminous_illusion': DamageComponent('combat2', 'param4', 'hydro', 'hp', 'skill'),
    'whirling_steps_1': DamageComponent('combat2', 'param2', 'hydro', 'hp', 'skill'),
    'whirling_steps_2': DamageComponent('combat2', 'param3', 'hydro', 'hp', 'skill'),
    'water_wheel': DamageComponent('combat2', 'param5', 'hydro', 'hp', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
    'lingering_aeon': DamageComponent('combat3', 'param2', 'hydro', 'hp', 'burst'),
    # 净天水环：只附着水元素，不造成伤害。
    'tranquility_aura': DamageComponent(None, None, 'hydro', 'attack', None, fixed_multiplier=0, name='净天水环'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'aura_duration': ('combat2', 'param8'),
    'skill_cooldown': ('combat2', 'param9'),
    'prayer_duration': ('combat2', 'param10'),
    'pirouette_duration': ('combat2', 'param11'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '七域舞步'
BURST_NAME = '浮莲舞步·远梦聆泉'
A1_NAME = '折旋落英之庭'
A4_NAME = '翩舞永世之梦'
TALENT_NAMES = {'combat1': '弦月舞步', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '却月的轻舞'
C2_NAME = '星天的花雨'
C4_NAME = '挽漪的节音'
C6_NAME = '断霜的弦歌'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
PIROUETTE_NAME = '翩转'
PRAYER_NAME = '祷月'
AURA_NAME = '净天水环'
CHALICE_NAME = '金杯的丰馈'
TERMS = {PIROUETTE_NAME: ('talents', 'combat2'), PRAYER_NAME: ('talents', 'combat2'), AURA_NAME: ('talents', 'combat2'),
         CHALICE_NAME: ('talents', 'passive1')}

CHALICE_DURATION = 30
A1_MASTERY = 100
A1_MASTERY_DURATION = 10
A4_HP_THRESHOLD = 30000
A4_BONUS_PER_1000 = 9
A4_BONUS_MAX = 400
C1_ILLUSION_BONUS = 65
C1_AURA_EXTENSION = 6
C2_SHRED = 35
C2_DURATION = 10
C4_ENERGY = 15
C4_BURST_BONUS = 50
C4_DURATION = 8
C6_CRIT_RATE_PER_1000 = .6
C6_CRIT_DAMAGE_PER_1000 = 1.2
C6_CRIT_RATE_MAX = 30
C6_CRIT_DAMAGE_MAX = 60

# 按帧战斗（gcsim）：战技第 16 帧命中；剑舞步第 14/12/35 帧、旋舞步第 21/29/43 帧命中，第三段舞步后 30 / 40 帧结束
# 翩转并开始祷月、净天水环与金杯的丰馈；净天水环每 30 帧附着一次水元素；爆发第 91 帧命中，永世流沔再 121 帧后命中。
# 丰穰之核生成后 25 帧迸发。产球：战技命中 1 或 2 个（各 50%），翩转期间舞步命中 1 个。
BOUNTIFUL_LIFETIME = 25
AEON_DELAY_FRAMES = 121
AURA_INTERVAL_FRAMES = 30


MECHANISMS = (
    {'id': 'character:nilou.pirouette', 'name': PIROUETTE_NAME, 'phase': 'action / resolve_action',
     'condition': '施放元素战技', 'effect': '十秒内普攻转为剑舞步、战技转为旋舞步；第三段舞步结束翩转（离场时结束）',
     'implementation': 'gi_simulator.skills.nilou.mechanics:build_effects'},
    {'id': 'character:nilou.prayer', 'name': PRAYER_NAME, 'phase': 'action',
     'condition': '以剑舞步完成第三段', 'effect': '八秒内普攻转为剑舞步，最后一击释放水月',
     'implementation': 'gi_simulator.skills.nilou.mechanics:finish_steps'},
    {'id': 'character:nilou.aura', 'name': AURA_NAME, 'phase': 'action / periodic',
     'condition': '以旋舞步完成第三段', 'effect': '持续为敌人附着水元素（每 0.5 秒，按 1.9 秒附着计时）',
     'implementation': 'gi_simulator.skills.nilou.mechanics:finish_steps'},
    {'id': 'character:nilou.burst', 'name': BURST_NAME, 'phase': 'action / after_hit',
     'condition': '施放元素爆发', 'effect': '按生命值上限的水元素伤害，命中后施加永世流沔，短暂间隔后再造成伤害',
     'implementation': 'gi_simulator.skills.nilou.mechanics:after_own_hit'},
    {'id': 'character:nilou.a1', 'name': CHALICE_NAME, 'phase': 'action / bloom_core_lifetime',
     'condition': '突破一，队伍只有草、水角色且两种都有；完成第三段舞步',
     'effect': '全队获得 30 秒金杯的丰馈：绽放改为生成丰穰之核（快速迸发、不能超绽放 / 烈绽放）；草原核或丰穰之核爆炸命中角色后全队精通 +100（10 秒）',
     'implementation': 'gi_simulator.skills.nilou.mechanics:bloom_core_lifetime'},
    {'id': 'character:nilou.a4', 'name': A4_NAME, 'phase': 'prepare_reaction_damage',
     'condition': '突破四，金杯的丰馈期间丰穰之核伤害', 'effect': '妮露生命值上限超过 30000 的部分每 1000 点提升 9%，至多 400%',
     'implementation': 'gi_simulator.skills.nilou.mechanics:prepare_reaction_damage'},
    {'id': 'character:nilou.c1', 'name': C1_NAME, 'phase': 'buffs / action',
     'condition': '一命', 'effect': '水月伤害提升 65%；净天水环延长 6 秒',
     'implementation': 'gi_simulator.skills.nilou.mechanics:apply_hit_modifiers'},
    {'id': 'character:nilou.c2', 'name': C2_NAME, 'phase': 'after_hit / on_reaction_damage',
     'condition': '二命，金杯的丰馈期间', 'effect': '水元素伤害后敌人水抗 -35%；绽放 / 月绽放伤害后草抗 -35%（10 秒）',
     'implementation': 'gi_simulator.skills.nilou.mechanics:after_own_hit'},
    {'id': 'character:nilou.c4', 'name': C4_NAME, 'phase': 'after_hit',
     'condition': '四命，翩转状态的第三段舞步命中', 'effect': '恢复 15 点能量，元素爆发伤害提升 50%（8 秒）',
     'implementation': 'gi_simulator.skills.nilou.mechanics:after_own_hit'},
    {'id': 'character:nilou.c6', 'name': C6_NAME, 'phase': 'buffs',
     'condition': '六命', 'effect': '每 1000 点生命值上限暴击率 +0.6%、暴伤 +1.2%（至多 30% / 60%）',
     'implementation': 'gi_simulator.skills.nilou.mechanics:collect_buffs'},
    {'id': 'character:nilou.expire', 'name': '妮露状态到期', 'phase': 'expiry',
     'condition': '翩转、祷月、净天水环、金杯的丰馈或命座效果结束，或离场', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.nilou.mechanics:expire_nilou'},
    {'id': 'character:nilou.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.nilou.definition:talent_level'},
)
