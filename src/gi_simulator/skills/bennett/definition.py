"""班尼特：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import BENNETT

CHARACTER_ID = BENNETT.character_id
CONSTELLATION_RECORD_ID = 3201
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(BENNETT, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_5': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill_press': DamageComponent('combat2', 'param1', 'pyro', 'attack', 'skill'),
    'skill_hold_hit_1': DamageComponent('combat2', 'param2', 'pyro', 'attack', 'skill'),
    'skill_hold_hit_2': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill'),
    'skill_hold_2_hit_1': DamageComponent('combat2', 'param4', 'pyro', 'attack', 'skill'),
    'skill_hold_2_hit_2': DamageComponent('combat2', 'param5', 'pyro', 'attack', 'skill'),
    'skill_hold_2_explosion': DamageComponent('combat2', 'param6', 'pyro', 'attack', 'skill'),
    # 四命追击：伤害等同于一段蓄力第二段攻击的 135%（C4_FOLLOWUP_RATIO）。
    'skill_hold_c4_followup': DamageComponent('combat2', 'param3', 'pyro', 'attack', 'skill',
                                              name='热情过载 · 四命追击', ratio=1.35),
    'burst': DamageComponent('combat3', 'param1', 'pyro', 'attack', 'burst'),
}, talent_upgrades={'combat2': 3, 'combat3': 5}, extra_parameters={
    'skill_press_cooldown': ('combat2', 'param7'),
    'skill_hold_cooldown': ('combat2', 'param8'),
    'skill_hold_2_cooldown': ('combat2', 'param9'),
    'field_heal_percent': ('combat3', 'param2'),
    'field_heal_flat': ('combat3', 'param3'),
    'field_attack_ratio': ('combat3', 'param4'),
    'burst_duration': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param6'),
    'burst_energy': ('combat3', 'param7'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '热情过载'  # combat2
BURST_NAME = '美妙旅程'  # combat3
A1_NAME = '热情复燃'  # passive1
A4_NAME = '无畏的热血'  # passive2
C1_NAME = '冒险憧憬'
C2_NAME = '踏破绝境'
C4_NAME = '热情不灭'
C6_NAME = '烈火与勇气'
TALENT_NAMES = {'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME, 'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
FIELD_NAME = '鼓舞领域'
TERMS = {FIELD_NAME: ('talents', 'combat3')}

# 天赋与命座描述中的数值（百分点、比例或秒）；业务代码只引用这些名称。
FIELD_THRESHOLD = 70
A1_COOLDOWN_REDUCTION = 20
A4_COOLDOWN_REDUCTION = 50
C1_EXTRA_RATIO = 20
C2_THRESHOLD = 70
C2_ENERGY_RECHARGE = 30
C4_FOLLOWUP_RATIO = 135
C6_PYRO_BONUS = 15
C6_WEAPONS = ('WEAPON_SWORD_ONE_HAND', 'WEAPON_CLAYMORE', 'WEAPON_POLE')

# 按帧战斗（gcsim）：领域从爆发第 34 帧起每 60 帧判定一次，共 13 次；每次给当前场上角色
# 2.1 秒（126 帧）的攻击力加成，首次判定不治疗。
FIELD_TICKS = 13
FIELD_BUFF_DURATION = 126 / 60

MECHANISMS = (
    {
        'id': 'character:bennett.skill',
        'name': SKILL_NAME,
        'phase': 'action',
        'condition': '点按、一段蓄力或二段蓄力施放热情过载',
        'effect': '点按一次、一段蓄力两次、二段蓄力三次（含最后的爆炸）火元素伤害；突破一冷却缩短百分之二十（按帧战斗）',
        'implementation': 'gi_simulator.skills.bennett.battle:adjust_timing',
    },
    {
        'id': 'character:bennett.a4',
        'name': A4_NAME,
        'phase': 'battle',
        'condition': '突破四，按帧战斗中班尼特自己受鼓舞领域攻击力加成时施放热情过载',
        'effect': '冷却时间再减少百分之五十；二段蓄力不会击飞班尼特，动作改用不击飞的帧数据（gcsim）',
        'implementation': 'gi_simulator.skills.bennett.battle:adjust_timing',
    },
    {
        'id': 'character:bennett.field',
        'name': FIELD_NAME,
        'phase': 'action',
        'condition': '施放美妙旅程',
        'effect': '造成火元素伤害并生成鼓舞领域，领域按固定间隔作用于当前场上角色（锁定施放时的面板）；按帧战斗中每次判定使当前场上角色附着火元素 126 帧，可被以角色为中心的元素转化吸收（gcsim）',
        'implementation': 'gi_simulator.skills.bennett.mechanics:open_field',
    },
    {
        'id': 'character:bennett.field_attack',
        'name': f'{FIELD_NAME}·攻击力加成',
        'phase': 'action',
        'condition': '领域判定时当前场上角色生命值高于百分之七十（一命无限制）',
        'effect': '获得基于班尼特基础攻击力的攻击力加成，持续二点一秒（一命追加百分之二十）',
        'implementation': 'gi_simulator.skills.bennett.mechanics:field_tick',
    },
    {
        'id': 'character:bennett.field_heal',
        'name': f'{FIELD_NAME}·治疗',
        'phase': 'action',
        'condition': '领域判定（首次除外）时当前场上角色生命值低于百分之七十',
        'effect': '按班尼特生命值上限恢复生命值',
        'implementation': 'gi_simulator.skills.bennett.mechanics:field_tick',
    },
    {
        'id': 'character:bennett.c2',
        'name': C2_NAME,
        'phase': 'buffs',
        'condition': '二命，班尼特的生命值低于百分之七十',
        'effect': '元素充能效率提高百分之三十',
        'implementation': 'gi_simulator.skills.bennett.mechanics:collect_buffs',
    },
    {
        'id': 'character:bennett.c4',
        'name': C4_NAME,
        'phase': 'action',
        'condition': '四命，以 skill_hold[hold_c4=1] 施放一段蓄力（在第二段攻击中进行普通攻击）',
        'effect': '额外一次追击，伤害等同于第二段攻击的百分之一百三十五',
        'implementation': 'gi_simulator.skills.bennett.mechanics:build_effects',
    },
    {
        'id': 'character:bennett.c6',
        'name': C6_NAME,
        'phase': 'action',
        'condition': '六命，领域判定时当前场上角色使用单手剑、双手剑或长柄武器并获得攻击力加成',
        'effect': '火元素伤害加成提高百分之十五',
        'implementation': 'gi_simulator.skills.bennett.mechanics:field_tick',
    },
    {
        'id': 'character:bennett.c6_infusion',
        'name': f'{C6_NAME}·火元素附魔',
        'phase': 'before_hit',
        'condition': '六命，持有鼓舞领域攻击力加成的单手剑、双手剑或长柄武器角色的普攻、重击或下落攻击为物理伤害',
        'effect': '转为火元素伤害（不覆盖角色自身的元素伤害）',
        'implementation': 'gi_simulator.skills.bennett.mechanics:apply_c6_infusion',
    },
    {
        'id': 'character:bennett.talent_levels',
        'name': '命座与队伍天赋等级',
        'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '战技在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.bennett.definition:talent_level',
    },
)
