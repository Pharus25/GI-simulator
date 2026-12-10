"""山王长牙：身份、参数语义与机制索引。"""
SOURCE = 'weapon:fangofthemountainking'
KEY = 'fangofthemountainking'
IDENTITY = 12513

# 上游 r1～r5 values 的顺序：r1 为 10%（每层悬木祝赐的元素战技 / 元素爆发增伤，百分点）。
PARAMETER_SEMANTICS = ('bonus_per_stack',)

STACK_NAME = '悬木祝赐'
MAX_STACKS = 6
STACK_DURATION = 6
SKILL_INTERVAL = 0.5     # 元素战技命中获得 1 层的间隔
REACTION_INTERVAL = 2    # 燃烧 / 烈绽放获得 3 层的间隔
REACTION_STACKS = 3
DAMAGE_TYPES = ('skill', 'burst')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_IMPL = 'gi_simulator.equipment.weapons.fangofthemountainking.mechanics'
MECHANISMS = (
    {'id': 'weapon:fangofthemountainking.skill_stack', 'name': f'{STACK_NAME}·元素战技', 'phase': 'on_hit',
     'condition': '装备者在场时自己的元素战技命中敌人，每 0.5 秒至多一次', 'effect': '获得 1 层悬木祝赐（每层 6 秒，独立计时）',
     'implementation': f'{_IMPL}:skill_stack'},
    {'id': 'weapon:fangofthemountainking.reaction_stack', 'name': f'{STACK_NAME}·燃烧 / 烈绽放', 'phase': 'event',
     'condition': '队伍中任意角色（含后台）触发燃烧（仅燃烧开始时，gcsim OnBurning 同）或烈绽放，每 2 秒至多一次',
     'effect': '获得 3 层悬木祝赐；已满 6 层时替换最早获得的层', 'implementation': f'{_IMPL}:reaction_stack'},
    {'id': 'weapon:fangofthemountainking.bonus', 'name': STACK_NAME, 'phase': 'hit_buffs',
     'condition': '持有悬木祝赐，装备者的元素战技或元素爆发伤害命中', 'effect': '每层按精炼提升伤害（命中时读取层数，gcsim 同）',
     'snapshot': 'live', 'implementation': f'{_IMPL}:stack_bonus'},
)
