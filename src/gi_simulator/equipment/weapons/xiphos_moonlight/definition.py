"""西福斯的月光：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:xiphosmoonlight'
KEY = 'xiphosmoonlight'
IDENTITY = 11418

PARAMETER_SEMANTICS = ('er_per_em_percent',)
PASSIVE_NAME = '镇灵的低语'
INTERVAL = 10
BUFF_DURATION = 12
PARTY_SHARE_RATIO = 0.3


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.er_conversion',
        'name': PASSIVE_NAME,
        'phase': 'initialize / periodic / collect / party_buffs',
        'condition': '战斗开场及每 10 秒触发一次（后台也生效）；显式接口调用 refresh_xiphos 刷新',
        'effect': '按装备者当时的非 Extra 元素精通为自身提供元素充能效率，并为其他队员提供 30%（均标为 extra=True），持续 12 秒，刷新覆盖旧值，不同装备者可叠加',
        'implementation': 'gi_simulator.equipment.weapons.xiphos_moonlight.mechanics:refresh_xiphos',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '12 秒持续时间结束',
        'effect': '清除自身与队伍的元素充能效率加成',
        'implementation': 'gi_simulator.equipment.weapons.xiphos_moonlight.mechanics:expire_in_place',
    },
)
