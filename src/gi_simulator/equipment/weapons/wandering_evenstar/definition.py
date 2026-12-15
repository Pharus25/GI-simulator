"""流浪的晚星：身份、参数语义与机制索引。"""
SOURCE = 'weapon:wanderingevenstar'
KEY = 'wanderingevenstar'
IDENTITY = 14416
PASSIVE_NAME = '林野晚星'

# 上游 r1～r5 values（百分点）：r1 为元素精通的 24%。
PARAMETER_SEMANTICS = ('em_to_atk_percent',)

PARTY_SHARE_RATIO = 0.3
INTERVAL_SECONDS = 10
INTERVAL_FRAMES = INTERVAL_SECONDS * 60
BUFF_SECONDS = 12
BUFF_FRAMES = BUFF_SECONDS * 60
BUFF_KEY = 'wanderingevenstar.buff'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.atk_buff',
        'name': PASSIVE_NAME,
        'phase': 'initialize / periodic / collect / party_buffs',
        'condition': '战斗开始第 0 帧及此后每 10 秒（后台也会触发）',
        'effect': '按刷新当时装备者非 Extra 元素精通的 24%～48% 为装备者提供 Extra 固定攻击力，'
                  '其余队员获得该数值 30% 的 Extra 固定攻击力，持续 12 秒并在下次刷新时替换；多件同名武器可叠加',
        'implementation': 'gi_simulator.equipment.weapons.wandering_evenstar.mechanics:refresh_wandering_evenstar',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '增益到期',
        'phase': 'expiry',
        'condition': '12 秒（720 帧）持续时间结束（到期帧仍生效，下一帧失效）',
        'effect': '清除装备者与队友的 Extra 固定攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.wandering_evenstar.mechanics:expire_wandering_evenstar',
    },
)
