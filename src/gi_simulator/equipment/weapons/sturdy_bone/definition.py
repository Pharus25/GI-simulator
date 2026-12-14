"""弥坚骨：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:sturdybone'
KEY = 'sturdybone'
IDENTITY = 11430

PARAMETER_SEMANTICS = ('normal_atk_ratio',)
PASSIVE_NAME = '陷阵者的自矜'

# 本地数据（r1～r5）为 16%/20%/24%/28%/32%；
# 注：gcsim 中写成了 `0.12 + 0.4*refine`（应为 0.04），精炼 1 变成 52%，本项目按本地数据实现。
MAX_STACKS = 18
BUFF_DURATION = 7
WINDOW_KEY = f'{KEY}.window'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.sprint_activate',
        'name': PASSIVE_NAME,
        'phase': 'on_cast',
        'condition': '装备者在场施放冲刺或替代冲刺',
        'effect': f'获得 {MAX_STACKS} 次、持续 {BUFF_DURATION} 秒的普通攻击基础伤害附加窗口；再次冲刺重置次数与时间（冲刺体力消耗降低 15% 因引擎不模拟体力而未实现）',
        'implementation': 'gi_simulator.equipment.weapons.sturdy_bone.mechanics:on_sprint_cast',
    },
    {
        'id': f'{SOURCE}.normal_additive',
        'name': PASSIVE_NAME,
        'phase': 'party_hit',
        'snapshot': 'live',
        'condition': '装备者在场且窗口剩余次数大于 0 时，自身普通攻击命中',
        'effect': '按命中时实时总攻击力的对应比例附加普通攻击基础伤害，并消耗 1 次次数',
        'implementation': 'gi_simulator.equipment.weapons.sturdy_bone.mechanics:sturdy_bone_hit',
    },
)
