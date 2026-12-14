"""谧音吹哨：身份、参数语义与机制索引。"""
SOURCE = 'weapon:serenityscall'
KEY = 'serenityscall'
IDENTITY = 11433
PASSIVE_NAME = '沉声止语'

DURATION = 12
MOONSIGN_THRESHOLD = 2
WINDOW_KEY = 'serenityscall.window'

# 上游 r1～r5 values 的顺序：触发反应后生命值上限提升% / 月兆·满辉额外提高%
PARAMETER_SEMANTICS = ('hp_percent', 'ascendant_hp_percent')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction',
        'name': PASSIVE_NAME,
        'phase': 'event / party_buffs',
        'condition': '装备者触发元素反应（含后台，跳过持续中燃烧）',
        'effect': '12 秒内生命值上限提升（可刷新）；队伍月兆等级 ≥ 2（满辉）时额外提高同样一份',
        'implementation': 'gi_simulator.equipment.weapons.serenitys_call.mechanics:on_reaction',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '生命值上限提升失效',
        'implementation': 'gi_simulator.equipment.weapons.serenitys_call.mechanics:expire_serenitys_call',
    },
)
