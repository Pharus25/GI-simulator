"""雅珂达：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import JAHODA

CHARACTER_ID = JAHODA.character_id
ENERGY_MAX = 70

# 软绒绒猫猫球与猫型家用互助协调器造成吸收元素的伤害：分量写成风元素占位，结算时按吸收的元素改写。
# 协调器伤害基于攻击力（gcsim 以 FlatDmg 记入，等价于攻击力倍率），突破一火元素时为原本的 130%（robot_a1，
# 比例与 A1_PYRO_DAMAGE 一致，validation 核对）。
DEFINITION = CharacterDefinition.for_character(JAHODA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),  # 每段，共 2 段
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'aimed_shot': DamageComponent('combat1', 'param4', 'none', 'attack', 'charged'),
    'charged_attack': DamageComponent('combat1', 'param5', 'anemo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'none', 'attack', 'plunge'),
    'flask_unfilled': DamageComponent('combat2', 'param2', 'anemo', 'attack', 'skill'),
    'flask_filled': DamageComponent('combat2', 'param3', 'anemo', 'attack', 'skill'),
    'meowball': DamageComponent('combat2', 'param5', 'anemo', 'attack', 'skill'),
    # 一命弹跳：与猫猫球相同倍率；独立的来源键使弹跳不再回能或弹跳（gcsim 弹跳攻击没有命中回调）。
    'meowball_c1': DamageComponent('combat2', 'param5', 'anemo', 'attack', 'skill',
                                   name='奇策·财富分配方案 · 猫猫球伤害（一命弹跳）'),
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'robot': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
    'robot_a1': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst', ratio=1.3,
                                name='秘器·猎人的七道具 · 猫型家用互助协调器伤害（突破一·火元素）'),
    # 按帧战斗：伤害值按吸收元素时的攻击力固定（gcsim FlatDmg），倍率记为 0，命中前作为附加基础伤害加入。
    'robot_snapshot': DamageComponent(None, None, 'anemo', 'attack', 'burst', fixed_multiplier=0,
                                      name='秘器·猎人的七道具 · 猫型家用互助协调器伤害'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param6'),
    'meowball_energy': ('combat2', 'param9'),
    'meowball_energy_interval': ('combat2', 'param10'),
    'burst_duration': ('combat3', 'param3'),
    'robot_heal_attack': ('combat3', 'param4'),
    'robot_heal_flat': ('combat3', 'param5'),
    'extra_heal_attack': ('combat3', 'param6'),
    'extra_heal_flat': ('combat3', 'param7'),
    'burst_cooldown': ('combat3', 'param8'),
    'burst_energy': ('combat3', 'param9'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '奇策·财富分配方案'
BURST_NAME = '秘器·猎人的七道具'
A1_NAME = '索酬的巧计'
A4_NAME = '蜜莓的嘉赏'
LUNAR_PASSIVE_NAME = '月兆祝赐·檐上趱行'
TALENT_NAMES = {'combat1': '见机行矢', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME, 'passive3': LUNAR_PASSIVE_NAME}
C1_NAME = '再来一瓶！'
C2_NAME = '律贼的临机应变'
C4_NAME = '尘沙之上的野莓'
C6_NAME = '最渺小的幸运'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
PURSUIT_NAME = '掠影追袭'
FLASK_NAME = '呼噜噜秘藏瓶'
MEOWBALL_NAME = '软绒绒猫猫球'
ROBOT_NAME = '猫型家用互助协调器'
TERMS = {PURSUIT_NAME: ('talents', 'combat2'), FLASK_NAME: ('talents', 'combat2'),
         MEOWBALL_NAME: ('talents', 'combat2'), ROBOT_NAME: ('talents', 'combat3')}

# 秘藏瓶与协调器可吸收的元素，同时存在时按此顺序（天赋描述与 gcsim 相同）。
ABSORB_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')

# 天赋与命座描述中的数值（百分点、点数、个数或秒）；validation.py 核对描述。
ROBOT_COUNT = 2
A1_PYRO_DAMAGE = 130            # 火元素：协调器造成原本 130% 的伤害
A1_HYDRO_HEALING = 120          # 水元素：协调器造成原本 120% 的治疗量
A1_ELECTRO_ROBOTS = 1           # 雷元素：协调器数量增加一个
A1_CRYO_INTERVAL = 10           # 冰元素：协调器攻击间隔减少 10%
A4_THRESHOLD = 70               # 受到治疗的当前场上角色生命值高于 70%
A4_MASTERY = 100
A4_DURATION = 6
C1_CHANCE = 50                  # 一命：猫猫球命中时 50% 概率弹跳一次
C4_ENERGY = 4                   # 四命：协调器发生元素转化时回复 4 点能量
C6_CRIT_RATE = 5
C6_CRIT_DAMAGE = 40
C6_DURATION = 20

# 按帧战斗（gcsim）：
# 战技第 30 帧进入掠影追袭（至多 334 帧），第 37 帧起每 30 帧检查附近敌人的元素：吸收的元素（首次吸收的元素，
# 或与之相同）装填 20 点，其他元素装填 10 点，满 100 点后 4 帧清空秘藏瓶；持续时间结束或再次施放战技时立即清空。
# 清空时战技进入 15 秒冷却（另加 30 帧前摇，自清空起算）；未装满的伤害在清空后 4 帧、装满的在 2 帧命中。
# 施放期间雅珂达一直处于战技动作中，清空后按下一动作的衔接帧结束（再次施放战技在第 42 帧可衔接）。
# 月兆·满辉时装满后第 129 帧起每 116 帧发射一枚猫猫球（每枚消耗 10 点，共 10 枚，飞行 13 帧，无附着冷却），
# 命中时回复 2 点能量（3.5 秒一次）；一命弹跳在命中后 45 帧命中（独立附着冷却组：15 秒内第 1、3、5、7、9 次附着）。
# 秘藏瓶的伤害命中产生 4 个风元素微粒（0.5 秒一次）。再次施放战技时停止发射猫猫球。
SKILL_WINDUP_FRAMES = 30
PURSUIT_FRAMES = 334
FIRST_FILL_FRAMES = 7
FILL_INTERVAL_FRAMES = 30
FILL_AMOUNT = 20
FILL_WEAK_AMOUNT = 10
FLASK_MAX = 100
FULL_DRAIN_DELAY_FRAMES = 4
FIRST_MEOWBALL_FRAMES = 129
MEOWBALL_INTERVAL_FRAMES = 116
MEOWBALL_COST = 10
SKILL_PARTICLES = 4
PARTICLE_GATE_FRAMES = 30
# 元素爆发持续 790 帧（自施放起；gcsim），协调器第 6 帧起依次（间隔 41 帧）检查角色周围敌人的元素，没有时每
# 攻击间隔的三分之一重试；吸收后 41 帧首次攻击，此后每 140 帧（冰元素 126 帧）一次，独立附着冷却组（按元素，
# 15 秒内第 1、5、9、13、17 次附着）。治疗第 12 帧起每 87 帧一次。月兆·满辉以外协调器不造成伤害（gcsim 同）。
BURST_FRAMES = 790
ROBOT_FIRST_ABSORB_FRAMES = 6
ROBOT_ABSORB_INTERVAL_FRAMES = 41
ROBOT_FIRST_HIT_FRAMES = 41
ROBOT_INTERVAL_FRAMES = 140
FIRST_HEAL_FRAMES = 12
HEAL_INTERVAL_FRAMES = 87

MECHANISMS = (
    {
        'id': 'character:jahoda.lunar_moonsign', 'name': LUNAR_PASSIVE_NAME, 'phase': 'reaction_capabilities',
        'condition': '雅珂达在队伍中',
        'effect': '雅珂达计为月兆角色，队伍月兆提升一级；不开启月反应',
        'implementation': 'gi_simulator.skills.jahoda.mechanics:reaction_capabilities',
    },
    {
        'id': 'character:jahoda.skill', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
        'condition': '施放元素战技（单目标视为总能触及敌人；烟雾弹不模拟）',
        'effect': '进入掠影追袭，按敌人身上的火、水、雷、冰元素装填呼噜噜秘藏瓶；持续时间结束或再次施放时清空，'
                  '造成风元素伤害，装满时造成更高的伤害并退出掠影追袭；清空时进入冷却，命中产生四个风元素微粒',
        'implementation': 'gi_simulator.skills.jahoda.battle:battle_adapter',
    },
    {
        'id': 'character:jahoda.meowball', 'name': MEOWBALL_NAME, 'phase': 'battle adapter',
        'condition': '月兆·满辉，呼噜噜秘藏瓶装满',
        'effect': '此后间歇性发射软绒绒猫猫球（共十枚），造成秘藏瓶吸收元素的伤害；命中时为雅珂达恢复两点元素能量，'
                  '三点五秒一次',
        'implementation': 'gi_simulator.skills.jahoda.battle:battle_adapter',
    },
    {
        'id': 'character:jahoda.burst', 'name': BURST_NAME, 'phase': 'action / battle adapter',
        'condition': '施放元素爆发',
        'effect': '造成风元素伤害并取出两枚猫型家用互助协调器：持续治疗当前场上角色（基于攻击力）；月兆·满辉时吸收敌人身上的'
                  '火、水、雷、冰元素，持续造成对应元素的伤害（基于攻击力）',
        'implementation': 'gi_simulator.skills.jahoda.mechanics:build_effects',
    },
    {
        'id': 'character:jahoda.a1', 'name': A1_NAME, 'phase': 'action / battle adapter',
        'condition': '突破一；队伍中火、水、雷、冰元素角色数量最多的元素（数量相同时按此顺序）',
        'effect': '火元素：协调器伤害为原本的 130%；水元素：治疗量为原本的 120%；雷元素：协调器增加一个；'
                  '冰元素：攻击间隔减少 10%',
        'implementation': 'gi_simulator.skills.jahoda.mechanics:a1_elements',
    },
    {
        'id': 'character:jahoda.a4', 'name': A4_NAME, 'phase': 'action',
        'condition': '突破四；协调器治疗当前场上角色时，该角色生命值高于 70%',
        'effect': '该角色元素精通提升 100 点，持续 6 秒；同时对生命值最低的角色进行额外治疗（gcsim 同样以高于 70% 为条件）',
        'implementation': 'gi_simulator.skills.jahoda.mechanics:robot_heal',
    },
    {
        'id': 'character:jahoda.c1', 'name': C1_NAME, 'phase': 'battle adapter',
        'condition': '一命；软绒绒猫猫球命中敌人，50% 概率',
        'effect': '弹跳一次，对附近的敌人造成对应元素伤害（单目标弹回同一敌人）',
        'implementation': 'gi_simulator.skills.jahoda.battle:battle_adapter',
    },
    {
        'id': 'character:jahoda.c2', 'name': C2_NAME, 'phase': 'action',
        'condition': '二命，月兆·满辉，突破一',
        'effect': '索酬的巧计还记录剩余元素中角色数量最多的元素，至多两种效果生效',
        'implementation': 'gi_simulator.skills.jahoda.mechanics:a1_elements',
    },
    {
        'id': 'character:jahoda.c4', 'name': C4_NAME, 'phase': 'battle adapter',
        'condition': '四命；协调器发生元素转化',
        'effect': '为雅珂达回复四点元素能量（每个协调器一次）',
        'implementation': 'gi_simulator.skills.jahoda.battle:battle_adapter',
    },
    {
        'id': 'character:jahoda.c6', 'name': C6_NAME, 'phase': 'action',
        'condition': '六命，月兆·满辉，呼噜噜秘藏瓶装满',
        'effect': '二十秒内队伍中的月兆角色暴击率提升 5%，暴击伤害提升 40%',
        'implementation': 'gi_simulator.skills.jahoda.mechanics:fill_flask_damage',
    },
    {
        'id': 'character:jahoda.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.jahoda.definition:talent_level',
    },
)
