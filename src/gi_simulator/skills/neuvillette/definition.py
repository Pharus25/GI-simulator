"""那维莱特：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import NEUVILLETTE

CHARACTER_ID = NEUVILLETTE.character_id
ENERGY_MAX = 70

DEFINITION = CharacterDefinition.for_character(NEUVILLETTE, {
    'normal_attack_1': DamageComponent('combat1', 'param1', 'hydro', 'attack', 'normal'),
    'normal_attack_2': DamageComponent('combat1', 'param2', 'hydro', 'attack', 'normal'),
    'normal_attack_3': DamageComponent('combat1', 'param3', 'hydro', 'attack', 'normal'),
    'charged_attack_short': DamageComponent('combat1', 'param4', 'hydro', 'attack', 'charged'),
    'judgment': DamageComponent('combat1', 'param5', 'hydro', 'hp', 'charged'),
    'plunge_collision': DamageComponent('combat1', 'param11', 'hydro', 'attack', 'plunge'),
    'low_plunge': DamageComponent('combat1', 'param12', 'hydro', 'attack', 'plunge'),
    'high_plunge': DamageComponent('combat1', 'param13', 'hydro', 'attack', 'plunge'),
    'skill': DamageComponent('combat2', 'param1', 'hydro', 'hp', 'skill'),
    'thorn': DamageComponent('combat2', 'param2', 'hydro', 'attack', 'skill'),
    'burst': DamageComponent('combat3', 'param1', 'hydro', 'hp', 'burst'),
    # 两道水瀑使用同一倍率，分开命名以区分各自生成的源水之滴数。
    'waterfall_1': DamageComponent('combat3', 'param2', 'hydro', 'hp', 'burst'),
    'waterfall_2': DamageComponent('combat3', 'param2', 'hydro', 'hp', 'burst'),
    # 六命：额外的洪流，视为衡平推裁造成的伤害（本地描述：生命值上限的 10%）。
    'judgment_current': DamageComponent(None, None, 'hydro', 'hp', 'charged', fixed_multiplier=10,
                                        name='忿怒的报偿·洪流'),
}, talent_upgrades={'combat1': 3, 'combat3': 5}, extra_parameters={
    'droplet_heal': ('combat1', 'param7'),
    'judgment_drain': ('combat1', 'param8'),
    'drain_interval': ('combat1', 'param9'),
    'droplet_duration': ('combat2', 'param3'),
    'skill_cooldown': ('combat2', 'param4'),
    'thorn_interval': ('combat2', 'param5'),
    'burst_cooldown': ('combat3', 'param3'),
    'burst_energy': ('combat3', 'param4'),
})

talent_level = DEFINITION.talent_level

SKILL_NAME = '泪水啊，我必偿还'
BURST_NAME = '潮水啊，我已归来'
A1_NAME = '古海孑遗的权柄'
A4_NAME = '至高仲裁的纪律'
TALENT_NAMES = {'combat1': '如水从平', 'combat2': SKILL_NAME, 'combat3': BURST_NAME, 'passive1': A1_NAME,
                'passive2': A4_NAME}
C1_NAME = '尊荣的创定'
C2_NAME = '律法的命诫'
C4_NAME = '悲悯的冠冕'
C6_NAME = '忿怒的报偿'
CONSTELLATION_NAMES = {'c1': C1_NAME, 'c2': C2_NAME, 'c4': C4_NAME, 'c6': C6_NAME}
JUDGMENT_NAME = '衡平推裁'
DROPLET_NAME = '源水之滴'
GLORY_NAME = '遗龙之荣'
TERMS = {JUDGMENT_NAME: ('talents', 'combat1'), DROPLET_NAME: ('talents', 'combat1'), GLORY_NAME: ('talents', 'passive1'),
         '灵息之刺': ('talents', 'combat2')}

LOW_HP = 50
A1_MULTIPLIERS = (1, 1.1, 1.25, 1.6)
A1_DURATION = 30
A4_THRESHOLD = 30
A4_PER_PERCENT = .6
A4_CAP = 30
C2_CRIT_DAMAGE = 14
C4_INTERVAL = 4          # 四命：在场受到治疗时生成 1 枚源水之滴，4 秒一次
C6_EXTEND = 1            # 六命：衡平推裁每吸收 1 枚源水之滴延长 1 秒
C6_CURRENT_HP = 10       # 六命：每 2 秒额外两道洪流，各为生命值上限的 10%
C6_INTERVAL = 2
C6_CURRENTS = 2

# 按帧战斗（gcsim）：重击从待机、冲刺、跳跃、切人起手多 14 帧前摇；第 3 帧吸收至多 3 枚源水之滴（每枚 5 帧后治疗
# 16% 生命值上限），蓄力时间按吸收数为 209/152/98/0 帧；衡平推裁持续 173 帧，在第 6、28 帧及之后每 25 帧、最后在
# 第 173 帧各结算一次（共 8 次），自第 40 帧起每 30 帧在生命值高于 50% 时消耗 8% 生命值上限。
# 战技第 23 帧命中（生成 3 枚源水之滴，产 4 个微粒），灵息之刺第 60 帧（10 秒一次）；爆发第 95、135、154 帧命中，
# 分别生成 3、2、1 枚源水之滴。源水之滴存在 15 秒（本模拟按最近一次生成整体计时）。
WINDUP = 14
PICKUP_FRAME = 3
EVAL_FRAMES = (209, 152, 98, 0)
JUDGMENT_FRAMES = 173
JUDGMENT_TICKS = (6, 28, 53, 78, 103, 128, 153, 173)
# gcsim charge[ticks=N]：只结算前 N 次（至少 1 次）后提前结束；不足 8 次时只能接战技、爆发、冲刺或跳跃。
JUDGMENT_PARAMS = frozenset({'ticks'})


def judgment_ticks(params):
    """衡平推裁各次伤害相对开始的帧；``ticks`` 参数截取前 N 次。"""
    ticks = params.get('ticks')
    return JUDGMENT_TICKS if ticks is None else JUDGMENT_TICKS[:max(1, ticks)]
DRAIN_START = 40
MAX_PICKUP = 3
# 六命（gcsim）：衡平推裁开始后每 18 帧检查一次，剩余不足 60 帧时吸收 1 枚源水之滴并延长 60 帧；洪流在触发它的那次
# 衡平推裁命中后第 29 帧命中，2 秒一次（gcsim internal/characters/neuvillette/cons.go:114,117 AddStatus 2 秒，StatusIsActive 判断）。
C6_CHECK_INTERVAL = 18
C6_CHECK_WINDOW = 60
C6_CURRENT_DELAY = 29
C6_GATE_FRAMES = 120
DROPLETS = {'skill': 3, 'burst': 3, 'waterfall_1': 2, 'waterfall_2': 1}
PARTICLE_GATE_FRAMES = 18
PARTICLES = 4


MECHANISMS = (
    {'id': 'character:neuvillette.judgment', 'name': JUDGMENT_NAME, 'phase': 'action',
     'condition': '重击（蓄力完满）', 'effect': '吸收至多 3 枚源水之滴并治疗，按生命值上限持续造成水元素伤害（8 次）',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:judgment'},
    {'id': 'character:neuvillette.drain', 'name': '衡平推裁·消耗生命值', 'phase': 'action',
     'condition': '衡平推裁期间、生命值高于 50%', 'effect': '每 0.5 秒消耗 8% 生命值上限',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:judgment_drain'},
    {'id': 'character:neuvillette.droplets', 'name': DROPLET_NAME, 'phase': 'after_hit',
     'condition': '战技命中、爆发与水瀑命中', 'effect': '生成 3 / 3 / 2 / 1 枚源水之滴',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:after_hit'},
    {'id': 'character:neuvillette.thorn', 'name': '灵息之刺', 'phase': 'action',
     'condition': '施放元素战技，10 秒一次', 'effect': '追加一次水元素伤害（芒性）',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:build_effects'},
    {'id': 'character:neuvillette.a1', 'name': A1_NAME, 'phase': 'on_event / before_hit',
     'condition': '突破一，队伍触发蒸发、冻结、感电、月感电、绽放、月绽放、水扩散、水结晶或月结晶（各自 30 秒）',
     'effect': '衡平推裁伤害为原本的 110% / 125% / 160%', 'implementation': 'gi_simulator.skills.neuvillette.mechanics:apply_hit_modifiers'},
    {'id': 'character:neuvillette.a4', 'name': A4_NAME, 'phase': 'buffs',
     'condition': '突破四，当前生命值超过 30%', 'effect': '每超出 1% 获得 0.6% 水元素伤害加成，至多 30%',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:collect_buffs'},
    {'id': 'character:neuvillette.c1', 'name': C1_NAME, 'phase': 'before_hit',
     'condition': '一命', 'effect': '视为常驻一层遗龙之荣（登场即获得；抗打断不模拟）',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:glory_stacks'},
    {'id': 'character:neuvillette.c2', 'name': C2_NAME, 'phase': 'before_hit',
     'condition': '二命', 'effect': '每层遗龙之荣使衡平推裁暴击伤害提升 14%',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:apply_hit_modifiers'},
    {'id': 'character:neuvillette.c4', 'name': C4_NAME, 'phase': 'on_party_healing',
     'condition': '四命，那维莱特在场上受到治疗（4 秒一次）', 'effect': f'生成 1 枚{DROPLET_NAME}',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:on_party_healing'},
    {'id': 'character:neuvillette.c6', 'name': C6_NAME, 'phase': 'battle',
     'condition': '六命，衡平推裁期间；衡平推裁命中（2 秒一次）',
     'effect': f'剩余不足 1 秒时逐枚吸收{DROPLET_NAME}，每枚延长 1 秒；额外两道各为生命值上限 10% 的洪流（视为衡平推裁伤害）',
     'implementation': 'gi_simulator.skills.neuvillette.battle:battle_adapter'},
    {'id': 'character:neuvillette.expire', 'name': '那维莱特状态到期', 'phase': 'expiry',
     'condition': '源水之滴、遗龙之荣、灵息之刺或四命限频结束', 'effect': '清除对应状态',
     'implementation': 'gi_simulator.skills.neuvillette.mechanics:expire_neuvillette'},
    {'id': 'character:neuvillette.talent_levels', 'name': '命座与队伍天赋等级', 'phase': 'talent_bonus',
     'condition': '输入为基础等级；达到对应命座，或元素战技受队伍天赋加成',
     'effect': '普通攻击在3命提升三级；爆发在5命提升三级；总等级封顶十五，最终等级不重复升级',
     'implementation': 'gi_simulator.skills.neuvillette.definition:talent_level'},
)
