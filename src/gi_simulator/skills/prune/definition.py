"""布伦妮：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import PRUNE

CHARACTER_ID = PRUNE.character_id
ENERGY_MAX = 70

SKILL_NAME = '叮铃铃·猎魔之音'
RECAST_NAME = '咚锵锵·裁魔之惩'
BURST_NAME = '铃鸣·狩魔之刻'
A1_NAME = '裁断追惩'
A4_NAME = '振铃同心'
TALENT_NAMES = {'combat1': '隆咚咚·破魔之锤', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '立下寻救的誓言，旅途由此开端'
C2_NAME = '整理杂乱的包袱，元素妙力果然'
C4_NAME = '循风同行回头看，影子还缺一半'
C6_NAME = '故事结尾在这儿，念给伙伴听完'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
HAMMER_NAME = '狩灾誓锤'
BELL_NAME = '诱巫饵铃'
HUNT_NAME = '寻猎'
RALLY_NAME = '振铃鼓舞'
WITCH_HUNT_NAME = '寻猎魔女'
TERMS = {HAMMER_NAME: ('talents', 'combat2'), BELL_NAME: ('talents', 'combat3'), HUNT_NAME: ('talents', 'combat3'),
         RALLY_NAME: ('talents', 'passive2'), WITCH_HUNT_NAME: ('constellations', 'c2')}
# 魔导·秘仪（队伍至少两名魔女会成员，见 catalog.affiliations）：本地数据未收录，按 gcsim。
RITE_NAME = '魔导·秘仪'

# 被扩散的元素（星扩散按冰元素，gcsim）。
CONVERT_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')

# 天赋与命座描述中的数值（百分点、点数或秒）；validation.py 核对描述。
RECAST_WINDOW = 6               # 战技触发扩散后 6 秒内可施放咚锵锵·裁魔之惩
A1_HAMMER_ATTACK = 150          # 突破一：狩灾誓锤造成攻击力 150% 的对应元素伤害（元素爆发伤害，不附着元素）
A4_ATTACK_FLOOR = 2000          # 突破四：攻击力超过 2000 的部分，每点提升 0.025% 伤害，至多 50%，持续 5 秒
A4_PER_ATTACK = .025
A4_MAX = 50
A4_DURATION = 5
C1_ENERGY = 2
C1_INTERVAL = 1.8
C2_BASE = 10                    # 二命：寻猎期间攻击力 +10%，饵铃与转化后的誓锤命中时再 +5%，至多 40%
C2_STEP = 5
C2_MAX = 40
C4_RICOCHET_ATTACK = 80         # 四命：誓锤弹起再落下，造成攻击力 80% 的对应元素伤害（不附着元素）
C6_DURATION = 4                 # 六命：寻猎持续时间延长 4 秒
C6_ATTACK = 350                 # 六命：处于振铃鼓舞的角色触发反应后布伦妮与场上处于振铃鼓舞的角色攻击力 +350，5 秒
C6_BUFF_DURATION = 5
RITE_SELF_ATTACK = 60           # 魔导·秘仪（gcsim）：处于振铃鼓舞的魔女会角色触发反应，布伦妮攻击力 +60%，5 秒；
RITE_SWIRL_ATTACK = 30          # 触发的是扩散时，该角色攻击力 +30%，5 秒
RITE_DURATION = 5

DEFINITION = CharacterDefinition.for_character(PRUNE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'anemo', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'anemo', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'anemo', 'attack', 'normal'),
    'charged_attack': DamageComponent('combat1', 'param4', 'anemo', 'attack', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param6', 'anemo', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param7', 'anemo', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param8', 'anemo', 'attack', 'plunge'),
    'skill_press': DamageComponent('combat2', 'param1', 'anemo', 'attack', 'skill'),
    **{f'skill_recast_{e}': DamageComponent('combat2', 'param2', e, 'attack', 'skill') for e in CONVERT_ELEMENTS},
    'burst': DamageComponent('combat3', 'param1', 'anemo', 'attack', 'burst'),
    'bell': DamageComponent('combat3', 'param2', 'anemo', 'attack', 'burst'),
    **{f'hammer_{e}': DamageComponent(None, None, e, 'attack', 'burst', fixed_multiplier=A1_HAMMER_ATTACK,
                                      name=f'{A1_NAME} · {HAMMER_NAME}伤害') for e in CONVERT_ELEMENTS},
    **{f'ricochet_{kind}_{e}': DamageComponent(None, None, e, 'attack', kind, fixed_multiplier=C4_RICOCHET_ATTACK,
                                                name=f'{C4_NAME} · {HAMMER_NAME}弹跳伤害')
       for kind in ('skill', 'burst') for e in CONVERT_ELEMENTS},
}, talent_upgrades={'combat3': 3, 'combat2': 5}, extra_parameters={
    'skill_cooldown': ('combat2', 'param3'),
    'burst_duration': ('combat3', 'param3'),
    'burst_cooldown': ('combat3', 'param4'),
    'burst_energy': ('combat3', 'param5'),
})

talent_level = DEFINITION.talent_level

# 按帧战斗（gcsim）：
# 战技第 26 帧命中（1U 风），命中产生 5 个风元素微粒；该次命中触发扩散 / 星扩散时（0.2 秒共享冷却）开启重新施放窗口，记下
# 被扩散的元素（星扩散为冰元素）。重新施放（咚锵锵·裁魔之惩）第 30 帧命中（1U 对应元素），不进入冷却、不产球。
# 爆发第 34 帧命中；寻猎模式在第 57 帧开始，饵铃自第 137 帧起每 117 帧（寻猎期间）攻击一次（1U 风，无附着冷却）。
# 饵铃的伤害触发扩散时（1.2 秒共享冷却），45 帧后狩灾誓锤砸下；四命弹跳在誓锤命中后 63 帧落下（0.1 秒冷却），沿用誓锤
# 命中时的攻击属性。六命的场上角色加成每 30 帧检查一次（窗口 5.5 秒）。gcsim 各冷却用 AddStatus / StatusIsActive 判断。
SKILL_PARTICLES = 5
PARTICLE_GATE_FRAMES = 18
SKILL_SWIRL_GATE_FRAMES = 12
HUNT_DELAY_FRAMES = 57
BELL_FIRST_FRAMES = 137
BELL_INTERVAL_FRAMES = 117
A1_DELAY_FRAMES = 45
A1_GATE_FRAMES = 72
C1_GATE_FRAMES = 108
C4_DELAY_FRAMES = 63
C4_GATE_FRAMES = 6
C6_WINDOW_FRAMES = 330
C6_TICK_FRAMES = 30

MECHANISMS = (
    {
        'id': 'character:prune.skill', 'name': SKILL_NAME, 'phase': 'action / battle adapter',
        'condition': '施放元素战技',
        'effect': '造成风元素伤害，命中产生 5 个风元素微粒；该次攻击触发扩散或星扩散时，6 秒内可重新施放咚锵锵·裁魔之惩'
                  '（记下被扩散的元素，星扩散为冰元素；显式接口由 PruneInputs.element 声明）',
        'implementation': 'gi_simulator.skills.prune.mechanics:build_effects',
    },
    {
        'id': 'character:prune.recast', 'name': RECAST_NAME, 'phase': 'action',
        'condition': '重新施放窗口内再次施放元素战技',
        'effect': '造成先前被扩散元素的元素战技伤害；视为元素转化后的狩灾誓锤（触发振铃同心、一命、二命与四命）',
        'implementation': 'gi_simulator.skills.prune.mechanics:build_effects',
    },
    {
        'id': 'character:prune.burst', 'name': BURST_NAME, 'phase': 'action / battle adapter',
        'condition': '施放元素爆发',
        'effect': '造成风元素伤害，随后诱巫饵铃进入寻猎模式（12 秒）：每隔一段时间造成风元素范围伤害（元素爆发伤害）',
        'implementation': 'gi_simulator.skills.prune.battle:battle_adapter',
    },
    {
        'id': 'character:prune.a1', 'name': A1_NAME, 'phase': 'battle adapter',
        'condition': '突破一；寻猎模式的诱巫饵铃伤害触发扩散或星扩散（1.2 秒一次）',
        'effect': '狩灾誓锤砸下，造成布伦妮攻击力 150% 的对应元素伤害（元素爆发伤害，不附着元素）',
        'implementation': 'gi_simulator.skills.prune.battle:battle_adapter',
    },
    {
        'id': 'character:prune.a4', 'name': A4_NAME, 'phase': 'after_hit / buffs', 'snapshot': 'live',
        'condition': '突破四；元素转化后的狩灾誓锤命中敌人',
        'effect': '其他角色获得振铃鼓舞 5 秒：普攻、重击、下落攻击、战技与爆发伤害提升，按命中时布伦妮攻击力超过 2000 的部分'
                  '每点 0.025%，至多 50%（gcsim 的攻击修正，锁面板的攻击命中时仍实时生效）',
        'implementation': 'gi_simulator.skills.prune.mechanics:after_hit',
    },
    {
        'id': 'character:prune.rite', 'name': RITE_NAME, 'phase': 'on_event',
        'condition': '队伍至少两名魔女会成员（gcsim）；处于振铃鼓舞的魔女会角色触发元素反应',
        'effect': '布伦妮攻击力 +60%，5 秒；触发的是扩散时，该角色攻击力 +30%，5 秒',
        'implementation': 'gi_simulator.skills.prune.mechanics:on_event',
    },
    {
        'id': 'character:prune.c1', 'name': C1_NAME, 'phase': 'battle adapter',
        'condition': '一命；元素转化后的狩灾誓锤命中敌人',
        'effect': '为布伦妮恢复 2 点元素能量，1.8 秒一次',
        'implementation': 'gi_simulator.skills.prune.battle:battle_adapter',
    },
    {
        'id': 'character:prune.c2', 'name': C2_NAME, 'phase': 'after_hit / buffs',
        'condition': '二命；寻猎模式期间',
        'effect': '布伦妮攻击力 +10%；诱巫饵铃与元素转化后的狩灾誓锤命中时再 +5%，至多 40%；重新施放爆发时重置',
        'implementation': 'gi_simulator.skills.prune.mechanics:collect_buffs',
    },
    {
        'id': 'character:prune.c4', 'name': C4_NAME, 'phase': 'battle adapter',
        'condition': '四命；咚锵锵·裁魔之惩或突破一的狩灾誓锤命中敌人（0.1 秒一次）',
        'effect': '誓锤弹起落下，造成攻击力 80% 的对应元素伤害（伤害类型同原攻击，不附着元素，沿用命中时的攻击属性）',
        'implementation': 'gi_simulator.skills.prune.battle:battle_adapter',
    },
    {
        'id': 'character:prune.c6', 'name': C6_NAME, 'phase': 'action / on_event / battle adapter',
        'condition': '六命',
        'effect': '寻猎持续时间延长 4 秒；处于振铃鼓舞的角色触发元素反应后，布伦妮攻击力 +350 点 5.5 秒，当前场上处于振铃鼓舞'
                  '的其他角色攻击力 +350 点（gcsim 每 0.5 秒检查一次）',
        'implementation': 'gi_simulator.skills.prune.mechanics:on_event',
    },
    {
        'id': 'character:prune.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
        'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
        'effect': '爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级',
        'implementation': 'gi_simulator.skills.prune.definition:talent_level',
    },
)
