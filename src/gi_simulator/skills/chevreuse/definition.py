"""夏沃蕾：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import CHEVREUSE

CHARACTER_ID = CHEVREUSE.character_id
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(CHEVREUSE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'skill_press': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
    'skill_hold': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill'),
    'skill_overcharged': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill'),
    'arkhe': DamageComponent('combat2', 'param7', 'pyro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
    'burst_shell': DamageComponent('combat3', 'param2', 'pyro', 'attack', 'burst'),
    # 二命连锁殉爆：120% 攻击力，视为元素战技伤害。
    'c2_explosion': DamageComponent(None, None, 'pyro', 'attack', 'skill', fixed_multiplier=120,
                                    name='诱导殉爆的狙击·殉爆'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'heal_duration': ('combat2', 'param4'),
    'heal_hp_ratio': ('combat2', 'param5'),
    'heal_flat': ('combat2', 'param6'),
    'arkhe_interval': ('combat2', 'param8'),
    'skill_cooldown': ('combat2', 'param9'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '近迫式急促拦射'
BURST_NAME = '圆阵掷弹爆轰术'
A1_NAME = '尖兵协同战法'
A4_NAME = '纵阵武力统筹'
TALENT_NAMES = {'combat1': '线列枪刺·改', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '稳固阵线的魄力'
C2_NAME = '诱导殉爆的狙击'
C4_NAME = '多重速射的秘诀'
C6_NAME = '终结罪恶的追缉'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
BALL_NAME = '超量装药弹头'
TACTICS_NAME = '协同战法'
ARKHE_NAME = '流涌之刃'
TERMS = {BALL_NAME: ('talents', 'combat2'), ARKHE_NAME: ('talents', 'combat2'), TACTICS_NAME: ('talents', 'passive1')}

A1_SHRED = 40
A1_DURATION = 6
A4_PER_1000_HP = 1
A4_CAP = 40
A4_DURATION = 30
C1_ENERGY = 6
C1_INTERVAL = 10
C2_INTERVAL = 10
C4_SHOTS = 2
C4_DURATION = 6
C6_HEAL_RATIO = 10
C6_BONUS = 20
C6_DURATION = 8
C6_STACKS = 3

# 按帧战斗（gcsim）：点按 / 长按在第 18 / 13 帧进入冷却并开始治疗状态（12 秒 + 1 帧），首次治疗在其后 120 帧，
# 之后每 120 帧一次；命中产 4 个火元素微粒（10 秒一次）。流涌之刃在命中后 34 / 36 帧造成伤害（10 秒一次，
# 不附着元素）。二命殉爆在长按命中后 36～60 帧（各自随机）。
SKILL_COOLDOWN_START = {'skill': 18, 'skill_hold': 13}
HEAL_FIRST = 120
HEAL_INTERVAL = 120
ARKHE_DELAY = {'skill': 34, 'skill_hold': 36}
PARTICLES = 4
PARTICLE_GATE_FRAMES = 600
C2_DELAY = (.6, 1.0)


MECHANISMS = (
    {'id': 'character:chevreuse.skill', 'name': SKILL_NAME, 'phase': 'action',
     'condition': '点按或长按（持有超量装药弹头时长按发射弹头）', 'effect': '火元素战技伤害；之后 12 秒每 2 秒按生命值上限治疗当前场上角色',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:build_effects'},
    {'id': 'character:chevreuse.ball', 'name': BALL_NAME, 'phase': 'on_event',
     'condition': '队伍中的角色触发超载', 'effect': '获得 1 枚超量装药弹头（至多 1 枚）',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:on_event'},
    {'id': 'character:chevreuse.arkhe', 'name': ARKHE_NAME, 'phase': 'battle',
     'condition': '近迫式急促拦射命中（10 秒一次）', 'effect': '唤出流涌之刃，造成火元素伤害（不附着元素）',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:build_effects'},
    {'id': 'character:chevreuse.heal', 'name': f'{SKILL_NAME}·治疗', 'phase': 'periodic',
     'condition': '施放近迫式急促拦射', 'effect': '每 2 秒按夏沃蕾生命值上限治疗当前场上角色，持续 12 秒',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:heal_tick'},
    {'id': 'character:chevreuse.burst', 'name': BURST_NAME, 'phase': 'action',
     'condition': '施放元素爆发', 'effect': '爆轰榴弹与 8 枚二重毁伤弹的火元素伤害',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:build_effects'},
    {'id': 'character:chevreuse.a1', 'name': TACTICS_NAME, 'phase': 'reaction_damage',
     'condition': '突破一，队伍只有火、雷元素角色且两者都有；队伍造成超载伤害', 'effect': '敌人火、雷元素抗性降低 40%，持续 6 秒',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:on_reaction_damage'},
    {'id': 'character:chevreuse.a4', 'name': A4_NAME, 'phase': 'action',
     'condition': '突破四，发射超量装药弹头', 'effect': '队伍中的火、雷元素角色攻击力提升（每 1000 点生命值上限 1%，至多 40%），持续 30 秒',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:a4_effects'},
    {'id': 'character:chevreuse.c1', 'name': C1_NAME, 'phase': 'on_event',
     'condition': '一命且满足协同战法，当前场上的其他角色触发超载（10 秒一次）', 'effect': '该角色恢复 6 点元素能量',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:on_event'},
    {'id': 'character:chevreuse.c2', 'name': C2_NAME, 'phase': 'battle',
     'condition': '二命，长按施放命中（10 秒一次）', 'effect': '引发 2 次 120% 攻击力的火元素战技伤害',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:build_effects'},
    {'id': 'character:chevreuse.c4', 'name': C4_NAME, 'phase': 'action / battle',
     'condition': '四命，施放元素爆发后 6 秒内', 'effect': '长按施放不进入冷却，至多 2 次',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:build_effects'},
    {'id': 'character:chevreuse.c6', 'name': C6_NAME, 'phase': 'periodic',
     'condition': '六命：受到战技治疗；治疗持续 12 秒后', 'effect': '获得 20% 火、雷元素伤害加成（8 秒，至多 3 层，独立计时）；'
     '全队恢复夏沃蕾生命值上限 10% 的生命值',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:c6_stack'},
    {'id': 'character:chevreuse.expire', 'name': '夏沃蕾状态到期', 'phase': 'expiry',
     'condition': '一命限频或四命效果结束', 'effect': '恢复触发 / 清除四命次数',
     'implementation': 'gi_simulator.skills.chevreuse.mechanics:expire_chevreuse'},
    {'id': 'character:chevreuse.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.chevreuse.definition:talent_level'},
)
