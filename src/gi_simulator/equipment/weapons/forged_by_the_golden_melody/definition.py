"""金律铸影：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:forgedbythegoldenmelody'
KEY = 'forgedbythegoldenmelody'
IDENTITY = 12435
PASSIVE_NAME = '交奏的昼与夜'

# 上游 r1～r5 values：攻击力提升 18%～36%（百分点），元素精通提升 120～240 点，星烁反应伤害提升 28%～56%（百分点）。
PARAMETER_SEMANTICS = ('attack_percent', 'elemental_mastery', 'stellar_damage_bonus')

# gcsim 支持武器参数 buff_type（0=攻击力，1=元素精通，2=星烁反应伤害，默认 0）；
# 本项目不将起始乐章做成可配置参数，固定从攻击力乐章（buff_type=0）开始每 10 秒轮换。
MOVEMENT_ORDER = ('attack', 'em', 'stellar')
MOVEMENT_DURATION = 10
CONTRA_DURATION = 12
CONTRA_ICD = 12
CONTRA_BUFF_KEY = 'forgedbythegoldenmelody.contra_buff'
CONTRA_ICD_KEY = 'forgedbythegoldenmelody.contra_icd'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'movement_duration': MOVEMENT_DURATION,
        'contrapuntal_duration': CONTRA_DURATION,
        'contrapuntal_icd': CONTRA_ICD,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.movement',
        'name': '谐律乐章',
        'phase': 'battle_init / periodic / collect',
        'condition': '战斗开始即奏响攻击力乐章，每 10 秒按攻击力 → 元素精通 → 星烁反应伤害顺序切换（后台生效）',
        'effect': '10 秒内攻击力提升 18%/22.5%/27%/31.5%/36% / 元素精通提升 120/150/180/210/240 点 / 星烁反应伤害（含直接星烁伤害）提升 28%/35%/42%/49%/56%',
        'implementation': 'gi_simulator.equipment.weapons.forged_by_the_golden_melody.mechanics:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.contrapuntal',
        'name': '谐律乐章·复调',
        'phase': 'on_event / collect',
        'condition': '装备者触发星超导或星扩散反应（不含直接星烁伤害），且 12 秒限频就绪（后台也可触发）',
        'effect': '获得持续 12 秒、与触发时当前乐章类型相同的「谐律乐章·复调」，可与当前乐章叠加；每 12 秒至多触发一次',
        'implementation': 'gi_simulator.equipment.weapons.forged_by_the_golden_melody.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '复调与冷却结束',
        'phase': 'expiry',
        'condition': '12 秒复调持续时间或 12 秒触发冷却结束',
        'effect': '复调增益失效或触发冷却重置',
        'implementation': 'gi_simulator.equipment.weapons.forged_by_the_golden_melody.mechanics:expire_in_place',
    },
)
