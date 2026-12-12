"""秘星典谕：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:starsealededict'
KEY = 'starsealededict'
IDENTITY = 14525

PASSIVE_NAME = '辰星的流迹'
WINDOW_NAME = '晶质调合'
STACK_NAME = '炬中法度'
WINDOW_DURATION = 20
MAX_STACKS = 3
# 米提亚切换侦测炉心状态（skill_recast）不算「再次施放元素战技」（用户确认，2026-12-13），不清空层数，因此不注册为 skill_casts。
# 叠层没有触发间隔（描述未写限频）；获得层数不刷新「晶质调合」的持续时间。
WINDOW_KEY = 'starsealededict.window'

# 上游 r1～r5 values 的顺序：暴击伤害% / 晶质调合元素精通 / 每层元素精通 / 每层星超导暴击伤害%
PARAMETER_SEMANTICS = ('crit_damage', 'elemental_mastery', 'elemental_mastery_per_stack',
                       'stellar_conduct_crit_damage_per_stack')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.star_sealed_edict.mechanics'
MECHANISMS = (
    {'id': f'{SOURCE}.crit_damage', 'name': f'{PASSIVE_NAME}·暴击伤害', 'phase': 'buffs',
     'condition': '装备即生效', 'effect': '暴击伤害按精炼提升',
     'implementation': f'{_MECHANICS}:collect_passive_buffs'},
    {'id': f'{SOURCE}.window', 'name': WINDOW_NAME, 'phase': 'cast',
     'condition': '装备者施放元素战技（前后台均可）',
     'effect': '20 秒内元素精通提升；再次施放时刷新持续时间并清空「炬中法度」',
     'implementation': f'{_MECHANICS}:start_window'},
    {'id': f'{SOURCE}.stack', 'name': STACK_NAME, 'phase': 'event',
     'condition': '「晶质调合」期间，队伍中任意角色触发元素反应（装备者在后台也可）',
     'effect': '获得一层，至多三层，每层提升元素精通；不刷新「晶质调合」',
     'implementation': f'{_MECHANICS}:gain_stack'},
    {'id': f'{SOURCE}.stellar_crit_damage', 'name': f'{STACK_NAME}·星超导暴伤', 'phase': 'buffs',
     'condition': '持有「炬中法度」',
     'effect': '装备者造成的星超导反应伤害（含直接星超导）的暴击伤害按层数提升',
     'implementation': f'{_MECHANICS}:collect_passive_buffs'},
    {'id': f'{SOURCE}.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '「晶质调合」20 秒结束', 'effect': '移除「晶质调合」与全部「炬中法度」',
     'implementation': f'{_MECHANICS}:expire_star_sealed_edict'},
)
