"""尼可：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import NICOLE

CHARACTER_ID = NICOLE.character_id
CONSTELLATION_RECORD_ID = 13101
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(NICOLE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'pyro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'pyro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'pyro', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'pyro', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'pyro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'pyro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'pyro', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    # 奥迹造影：视为由当前场上角色造成，元素改为该角色的元素，倍率读取该角色的攻击力；
    # 不属于普攻、战技或爆发（gcsim AttackTagNone），也不附着元素（gcsim 元素量为 0）。
    'projection': DamageComponent('combat3', 'param2', 'pyro', 'attack', None, name='奥迹造影'),
    # 一命：奥迹造影·合一，相当于该角色攻击力的 600%（命座描述）。
    'c1_projection': DamageComponent(None, None, 'pyro', 'attack', None, fixed_multiplier=600,
                                     name='奥迹造影·合一'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'shield_attack_ratio': ('combat2', 'param2'),
    'shield_flat': ('combat2', 'param3'),
    'shield_duration': ('combat2', 'param4'),
    'kenosis_attack_ratio': ('combat2', 'param5'),
    'kenosis_attack_max': ('combat2', 'param6'),
    'kenosis_duration': ('combat2', 'param7'),
    'skill_cooldown': ('combat2', 'param8'),
    'projection_count': ('combat3', 'param3'),
    'contemplation_duration': ('combat3', 'param4'),
    'burst_cooldown': ('combat3', 'param5'),
    'burst_energy': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '圣言默示·未现之光'  # combat2
BURST_NAME = '圣言默示·天路历程'  # combat3
A1_NAME = '分有'  # passive1
A4_NAME = '慕善'  # passive2
C1_NAME = '「不要惧怕，蒙眷爱的人之子呀」'
C2_NAME = '「我要教导你，指引你应走的路」'
C4_NAME = '「向左或向右，无论你行往何方」'
C6_NAME = '「这便是正确的道路，莫要彷徨」'
TALENT_NAMES = {'combat1': '托喻', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
KENOSIS_NAME = '虚己之赐'
THEOSIS_NAME = '圣祝之引'
SHIELD_NAME = '炽光护盾'
CONTEMPLATION_NAME = '默观颂祷'
PROJECTION_NAME = '奥迹造影'
C1_PROJECTION_NAME = '奥迹造影·合一'
C4_BLESSING_NAME = '先导之佑'
TERMS = {
    KENOSIS_NAME: ('talents', 'combat2'), SHIELD_NAME: ('talents', 'combat2'),
    CONTEMPLATION_NAME: ('talents', 'combat3'), PROJECTION_NAME: ('talents', 'combat3'),
    THEOSIS_NAME: ('talents', 'passive1'), C1_PROJECTION_NAME: ('constellations', 'c1'),
    C4_BLESSING_NAME: ('constellations', 'c4'),
}

# 天赋与命座描述中的数值（百分点、点数或秒）；业务代码只引用这些名称，validation.py 核对描述。
A1_OBSERVE_SECONDS = 3           # 受观测的角色持续处于场上 3 秒后升变（魔导角色直接升变）
THEOSIS_ATTACK = 300             # 圣祝之引额外提升 300 点攻击力
A4_SELF_DURATION = 8             # 突破四：尼可自己的圣祝之引持续 8 秒
PROJECTION_INTERVAL = 3          # 奥迹造影每 3 秒至多触发一次
C1_RATIO = 600                   # 奥迹造影·合一：该角色攻击力的 600%
C1_INTERVAL = 6                  # 每 6 秒至多触发一次
C2_ATTACK = 300                  # 虚己之赐额外提升 300 点攻击力（不计入上限）
C2_SHRED = 25                    # 圣祝之引使对应元素抗性降低 25%
C4_DURATION = 20                 # 先导之佑持续 20 秒
C4_INTERVAL = 16                 # 每名角色每 16 秒至多获得一次
C4_ATTACK_RATIO = 70             # 伤害提升值相当于尼可攻击力的 70%
C4_STACKS = 8                    # 生效 8 次后解除
C4_DAMAGE_TYPES = ('normal', 'charged', 'plunge', 'skill', 'burst')
C6_DEFENSE_IGNORE = 40           # 拥有圣祝之引的角色无视敌人 40% 的防御力

# 魔导·秘仪（队伍至少两名魔女会成员，见 catalog.affiliations）：本地数据未收录，按 gcsim
# hexereiOnProjection：魔女会角色的奥迹造影（含一命的合一）额外造成尼可攻击力 300% 的伤害。
RITE_PROJECTION_RATIO = 300

# 按帧战斗（gcsim）：战技在第 8 帧施加虚己之赐与护盾、第 9 帧命中；命中产生 5 个火元素微粒（0.5 秒一次）；
# 爆发第 108 帧命中，第 109 帧进入默观颂祷；奥迹造影在触发后 30 帧命中；二命减抗每 0.3 秒刷新一次、持续 1 秒。
SKILL_PARTICLES = 5
SKILL_PARTICLE_GATE_FRAMES = 30
PROJECTION_DELAY_FRAMES = 30
C2_TICK_FRAMES = 18
C2_SHRED_DURATION = 1
# gcsim：在普攻状态中接第一段普攻时起手多 7 帧，重击后接普攻多 3 帧；待机起手的重击少 2 帧。
NORMAL_LOOP_WINDUP = 7
AFTER_CHARGED_WINDUP = 3
IDLE_CHARGED_SAVING = 2

MECHANISMS = (
    {
        'id': 'character:nicole.skill', 'name': SKILL_NAME, 'phase': 'action',
        'condition': '施放圣言默示·未现之光',
        'effect': '造成火元素伤害；清除旧的虚己之赐与圣祝之引后，按施放时尼可的攻击力为全队赋予虚己之赐'
                  '（攻击力提升，有上限，持续二十秒），并为尼可展开炽光护盾（火元素护盾，保护当前场上角色）',
        'implementation': 'gi_simulator.skills.nicole.mechanics:cast_skill',
    },
    {
        'id': 'character:nicole.kenosis', 'name': KENOSIS_NAME, 'phase': 'buffs',
        'condition': '虚己之赐持续期间',
        'effect': '队伍中所有角色的攻击力提升施放时算出的固定数值；二命另提升三百点（不计入上限）',
        'implementation': 'gi_simulator.skills.nicole.mechanics:collect_buffs',
    },
    {
        'id': 'character:nicole.a1', 'name': A1_NAME, 'phase': 'battle',
        'condition': '突破一，虚己之赐持续期间切换到尼可以外的角色：持续在场三秒（魔导角色立即）',
        'effect': '该角色的虚己之赐升变为圣祝之引，额外提升三百点攻击力，直到虚己之赐结束；'
                  '尼可以外的角色退场时还原（六命不还原）。显式接口中由调用方在状态中声明圣祝之引持有者',
        'implementation': 'gi_simulator.skills.nicole.battle:party_switch',
    },
    {
        'id': 'character:nicole.a4', 'name': A4_NAME, 'phase': 'before_hit / on_reaction_damage',
        'condition': '突破四，虚己之赐持续期间当前场上角色的元素伤害（含其触发的剧变反应伤害）命中敌人',
        'effect': '尼可自己的虚己之赐升变为圣祝之引，持续八秒（六命持续到虚己之赐结束）；'
                  '攻击力加成从下一次命中起生效（gcsim 在命中前已锁定本次面板）',
        'implementation': 'gi_simulator.skills.nicole.mechanics:before_hit',
    },
    {
        'id': 'character:nicole.theosis', 'name': THEOSIS_NAME, 'phase': 'buffs',
        'condition': '角色持有圣祝之引',
        'effect': '攻击力额外提升三百点',
        'implementation': 'gi_simulator.skills.nicole.mechanics:collect_buffs',
    },
    {
        'id': 'character:nicole.burst', 'name': BURST_NAME, 'phase': 'action',
        'condition': '施放圣言默示·天路历程',
        'effect': '造成火元素伤害，命中后进入默观颂祷模式，持续二十秒，重新施放时重置',
        'implementation': 'gi_simulator.skills.nicole.mechanics:after_hit',
    },
    {
        'id': 'character:nicole.projection', 'name': PROJECTION_NAME, 'phase': 'before_hit / on_reaction_damage',
        'condition': '默观颂祷模式中，当前场上角色的攻击或其触发的剧变反应伤害命中敌人；每三秒至多一次，每次进入模式后至多四次',
        'effect': '三十帧后召唤奥迹造影协同攻击：按该角色的元素与攻击力造成伤害，视为由该角色造成，不附着元素',
        'implementation': 'gi_simulator.skills.nicole.mechanics:trigger_projection',
    },
    {
        'id': 'character:nicole.rite', 'name': '魔导·秘仪', 'snapshot': 'live', 'phase': 'before_hit',
        'condition': '队伍中至少两名魔女会角色，奥迹造影（含合一）由魔女会角色造成',
        'effect': '额外造成相当于尼可攻击力百分之三百的伤害（gcsim；本地数据未收录）',
        'implementation': 'gi_simulator.skills.nicole.mechanics:apply_rite',
    },
    {
        'id': 'character:nicole.c1', 'name': C1_NAME, 'phase': 'before_hit / on_reaction_damage',
        'condition': '一命，当前场上角色的攻击或其触发的剧变反应伤害命中敌人；每六秒至多一次',
        'effect': '三十帧后召唤奥迹造影·合一：该角色攻击力百分之六百的对应元素伤害，视为由该角色造成',
        'implementation': 'gi_simulator.skills.nicole.mechanics:trigger_c1',
    },
    {
        'id': 'character:nicole.c2', 'name': C2_NAME, 'phase': 'before_hit',
        'condition': '二命，角色的虚己之赐升变为圣祝之引',
        'effect': '持有期间每零点三秒使敌人对应元素抗性降低百分之二十五一秒（gcsim），同元素不叠加；'
                  '升变当次命中即生效（剧变反应伤害引起的升变从下一次命中起生效）',
        'implementation': 'gi_simulator.skills.nicole.mechanics:upgrade',
    },
    {
        'id': 'character:nicole.c4', 'name': C4_NAME, 'phase': 'before_hit',
        'condition': '四命，角色的虚己之赐升变为圣祝之引（每名角色每十六秒至多一次）',
        'effect': '获得先导之佑二十秒：普攻、重击、下落攻击、战技与爆发伤害提升尼可攻击力的百分之七十，生效八次后解除',
        'implementation': 'gi_simulator.skills.nicole.mechanics:apply_c4',
    },
    {
        'id': 'character:nicole.c6', 'name': C6_NAME, 'phase': 'before_hit',
        'condition': '六命，尼可的虚己之赐升变为圣祝之引；或拥有圣祝之引的角色造成伤害',
        'effect': '队伍中所有拥有虚己之赐的角色一同升变，圣祝之引不再还原；拥有圣祝之引的角色伤害无视敌人百分之四十防御',
        'implementation': 'gi_simulator.skills.nicole.mechanics:before_hit',
    },
    {
        'id': 'character:nicole.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.nicole.definition:talent_level',
    },
)
