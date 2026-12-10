"""塔利雅：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import DAHLIA

CHARACTER_ID = DAHLIA.character_id
CONSTELLATION_RECORD_ID = 11501
ENERGY_MAX = 60

DEFINITION = CharacterDefinition.for_character(DAHLIA, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'none', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_1': DamageComponent('combat1', 'param3', 'none', 'attack', 'normal'),
    'normal_attack_3_hit_2': DamageComponent('combat1', 'param4', 'none', 'attack', 'normal'),
    'normal_attack_4': DamageComponent('combat1', 'param5', 'none', 'attack', 'normal'),
    'charged_attack_hit_1': DamageComponent('combat1', 'param6', 'none', 'attack', 'charged'),
    'charged_attack_hit_2': DamageComponent('combat1', 'param7', 'none', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param9', 'none', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param10', 'none', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param11', 'none', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'hydro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'attack', 'burst'),
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param2'),
    'shield_flat': ('combat3', 'param2'),
    'shield_hp': ('combat3', 'param3'),
    'favor_duration': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
    'burst_cooldown': ('combat3', 'param6'),
})

talent_level = DEFINITION.talent_level

# 日志与 Buff 使用的上游中文名称；validation.validate_data 核对它们与数据一致。
SKILL_NAME = '圣浸的礼典'  # combat2
BURST_NAME = '纯耀的祷咏'  # combat3
A1_NAME = '风色柔愿的眷宠'  # passive1
A4_NAME = '黠巧欢愉的祈颂'  # passive2
C1_NAME = '无瑕之引'
C2_NAME = '眷怜启应'
C4_NAME = '众愿的集祷'
C6_NAME = '愿一切欢睦陪伴你'
TALENT_NAMES = {'combat1': '西风剑术·祭仪', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
SHIELD_NAME = '圣眷护盾'
FAVOR_NAME = '西风之眷'
BENISON_NAME = '祝颂'
TERMS = {SHIELD_NAME: ('talents', 'combat3'), FAVOR_NAME: ('talents', 'combat3'),
         BENISON_NAME: ('talents', 'combat3')}

# 天赋与命座描述中的数值（次数、层数、百分点、秒）；业务代码只引用这些名称，validation.py 核对描述。
BENISON_HITS = 4                 # 当前场上角色的普通攻击每命中 4 次获得 1 层祝颂
BENISON_LIMIT = 4                # 每次西风之眷持续期间至多获得 4 层
A1_STACKS = 2                    # 突破一：触发冻结获得 2 层祝颂
A1_INTERVAL = 8                  # 8 秒内至多一次
A4_PER_1000_HP = 0.5             # 突破四：每 1000 点生命值上限提升 0.5% 攻击速度
A4_MAX_SPEED = 20                # 至多 20%
C1_ENERGY = 2.5                  # 一命：每获得一层祝颂恢复 2.5 点能量
C2_SHIELD_STRENGTH = 25          # 二命：护盾强效提升 25%
C2_DURATION = 12                 # 持续 12 秒
C4_EXTRA_DURATION = 3            # 四命：西风之眷延长 3 秒
C6_SPEED = 10                    # 六命：攻击速度提升 10%

# 按帧战斗（gcsim）：普通攻击命中计数有 0.05 秒（3 帧）间隔；爆发施放 31 帧后进入西风之眷并唤出护盾；
# 无护盾时获得祝颂 31 帧后、护盾被击破 26 帧后消耗一层祝颂重新唤出护盾（西风之眷的剩余时间须不少于该延迟）。
# 战技命中产生 3 个水元素微粒（0.5 秒一次）。
BENISON_HIT_GATE_FRAMES = 3
REGEN_AFTER_STACK_FRAMES = 31
REGEN_AFTER_BREAK_FRAMES = 26
SKILL_PARTICLES = 3
SKILL_PARTICLE_GATE_FRAMES = 30

MECHANISMS = (
    {
        'id': 'character:dahlia.skill', 'name': SKILL_NAME, 'phase': 'action',
        'condition': '点按或长按施放圣浸的礼典',
        'effect': '唤出雾雨秘迹，接触敌人后爆炸，造成水元素范围伤害；按帧战斗中命中产生三个水元素微粒（零点五秒一次）',
        'implementation': 'gi_simulator.skills.dahlia.mechanics:build_effects',
    },
    {
        'id': 'character:dahlia.burst', 'name': BURST_NAME, 'phase': 'action',
        'condition': '施放纯耀的祷咏',
        'effect': '造成水元素范围伤害；三十一帧后为全队赋予西风之眷（十二秒，四命十五秒），清空并重置祝颂，'
                  '唤出圣眷护盾（水元素护盾，保护当前场上角色，吸收量基于塔利雅的生命值上限，西风之眷结束时消失）',
        'implementation': 'gi_simulator.skills.dahlia.mechanics:cast_burst',
    },
    {
        'id': 'character:dahlia.benison', 'name': BENISON_NAME, 'phase': 'battle',
        'condition': '西风之眷持续期间，当前场上角色的普通攻击命中敌人（命中计数间隔零点零五秒）',
        'effect': '每命中四次获得一层祝颂；每次西风之眷至多获得四层。获得祝颂时若没有圣眷护盾，三十一帧后消耗一层重新唤出护盾',
        'implementation': 'gi_simulator.skills.dahlia.mechanics:count_normal_hit',
    },
    {
        'id': 'character:dahlia.shield_regen', 'name': SHIELD_NAME, 'phase': 'battle',
        'condition': '西风之眷持续期间圣眷护盾因伤害破碎，且有祝颂',
        'effect': '二十六帧后消耗一层祝颂重新唤出圣眷护盾，持续到西风之眷结束（剩余时间不足延迟时不唤出）',
        'implementation': 'gi_simulator.skills.dahlia.mechanics:regenerate_shield',
    },
    {
        'id': 'character:dahlia.a1', 'name': A1_NAME, 'phase': 'battle',
        'condition': '突破一，西风之眷持续期间队伍中的角色对敌人触发冻结反应；每八秒至多一次',
        'effect': '塔利雅获得两层祝颂（计入每次西风之眷四层的上限）',
        'implementation': 'gi_simulator.skills.dahlia.battle:battle_adapter',
    },
    {
        'id': 'character:dahlia.a4', 'name': A4_NAME, 'phase': 'battle',
        'condition': '突破四，西风之眷持续期间的当前场上角色在上一段普通攻击动画内开始下一段普通攻击'
                     '（gcsim 的普通攻击状态，首段不加速）',
        'effect': '攻击速度提升：塔利雅每一千点生命值上限提升百分之零点五，至多百分之二十（只缩短普通攻击的衔接帧）',
        'implementation': 'gi_simulator.skills.dahlia.battle:battle_adapter',
    },
    {
        'id': 'character:dahlia.c1', 'name': C1_NAME, 'phase': 'battle',
        'condition': '一命，塔利雅获得祝颂',
        'effect': '每获得一层恢复二点五点元素能量',
        'implementation': 'gi_simulator.skills.dahlia.mechanics:gain_benison',
    },
    {
        'id': 'character:dahlia.c2', 'name': C2_NAME, 'phase': 'buffs',
        'condition': '二命，消耗祝颂重新唤出圣眷护盾后十二秒内，且圣眷护盾存在',
        'effect': '受圣眷护盾庇护的角色（当前场上角色）护盾强效提升百分之二十五；再次触发时刷新，延续到下一次爆发的护盾',
        'implementation': 'gi_simulator.skills.dahlia.mechanics:collect_buffs',
    },
    {
        'id': 'character:dahlia.c4', 'name': C4_NAME, 'phase': 'action',
        'condition': '四命，施放纯耀的祷咏',
        'effect': '西风之眷与圣眷护盾的持续时间延长三秒',
        'implementation': 'gi_simulator.skills.dahlia.mechanics:favor_duration',
    },
    {
        'id': 'character:dahlia.c6', 'name': C6_NAME, 'phase': 'battle',
        'condition': '六命，西风之眷持续期间的当前场上角色在上一段普通攻击动画内开始下一段普通攻击'
                     '（gcsim 的普通攻击状态，首段不加速）',
        'effect': '攻击速度额外提升百分之十；倒下复苏不模拟（战斗不计算角色倒下）',
        'implementation': 'gi_simulator.skills.dahlia.battle:battle_adapter',
    },
    {
        'id': 'character:dahlia.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.dahlia.definition:talent_level',
    },
)
