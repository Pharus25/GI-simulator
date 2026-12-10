"""柔灯挽歌：身份、参数语义与机制索引。"""
SOURCE = 'weapon:lumidouceelegy'
KEY = 'lumidouceelegy'
IDENTITY = 13513

# 上游 r1～r5 values 的顺序：r1 为 15%（攻击力，百分点）/ 18%（每层增伤，百分点）/ 12（恢复的元素能量）。
PARAMETER_SEMANTICS = ('attack_percent', 'damage_bonus_per_stack', 'energy')

MAX_STACKS = 2
DURATION = 8
ENERGY_INTERVAL = 12


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_IMPL = 'gi_simulator.equipment.weapons.lumidouceelegy.mechanics'
MECHANISMS = (
    {'id': 'weapon:lumidouceelegy.attack', 'name': '攻击力提升', 'phase': 'collect', 'condition': '常驻',
     'effect': '按精炼提高装备者攻击力', 'implementation': f'{_IMPL}:collect_passive_buffs'},
    {'id': 'weapon:lumidouceelegy.burning_stack', 'name': '触发燃烧', 'phase': 'event',
     'condition': '装备者触发燃烧（仅燃烧开始时，gcsim OnBurning 同；后台也可触发）',
     'effect': '获得 1 层（至多 2 层），8 秒持续时间刷新；无触发间隔', 'implementation': f'{_IMPL}:burning_stack'},
    {'id': 'weapon:lumidouceelegy.dendro_stack', 'name': '对燃烧敌人造成草元素伤害', 'phase': 'on_hit',
     'condition': '装备者的草元素伤害命中后敌人处于燃烧状态（后台也可触发）',
     'effect': '获得 1 层（至多 2 层），8 秒持续时间刷新；无触发间隔', 'implementation': f'{_IMPL}:dendro_stack'},
    {'id': 'weapon:lumidouceelegy.bonus', 'name': '增伤', 'phase': 'hit_buffs', 'condition': '持有层数',
     'effect': '每层按精炼提高造成的伤害（命中时读取，gcsim 同；获得层数的这次命中本身不享受）',
     'snapshot': 'live', 'implementation': f'{_IMPL}:stack_bonus'},
    {'id': 'weapon:lumidouceelegy.energy', 'name': '恢复元素能量', 'phase': 'event / on_hit',
     'condition': '获得层数后为 2 层（叠至 2 层或刷新 2 层），每 12 秒至多一次', 'effect': '恢复按精炼的元素能量',
     'implementation': f'{_IMPL}:gain_stack'},
)
