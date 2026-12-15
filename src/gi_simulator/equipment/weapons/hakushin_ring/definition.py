"""白辰之环：身份、参数语义与机制索引。"""
from enka.enums.gi import Element

from gi_simulator.models.enums import Reaction

SOURCE = 'weapon:hakushinring'
KEY = 'hakushinring'
IDENTITY = 14414
PASSIVE_NAME = '樱之斋宫'

# 上游 r1～r5 values（百分点）：r1 为 10% 对应元素伤害加成。
PARAMETER_SEMANTICS = ('elemental_damage_bonus',)

BUFF_SECONDS = 6
BUFF_FRAMES = BUFF_SECONDS * 60
# 本地描述未写内置冷却；gcsim 按元素各自记录 1 秒（60 帧）内置冷却，按 gcsim 实现。
ICD_SECONDS = 1
ICD_FRAMES = ICD_SECONDS * 60
ICD_KEY_PREFIX = 'hakushinring.icd.'

REACTION_OTHER_ELEMENT = {
    Reaction.QUICKEN: Element.DENDRO,
    Reaction.AGGRAVATE: Element.DENDRO,
    Reaction.HYPERBLOOM: Element.DENDRO,
    Reaction.SUPERCONDUCT: Element.CRYO,
    Reaction.STELLAR_CONDUCT: Element.CRYO,
    Reaction.OVERLOADED: Element.PYRO,
    Reaction.ELECTRO_CHARGED: Element.HYDRO,
    Reaction.LUNAR_CHARGED: Element.HYDRO,
}


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.reaction_bonus',
        'name': PASSIVE_NAME,
        'phase': 'event',
        'condition': '装备者在场时，自身触发雷元素相关反应（原激化、超激化、超导、星超导、超载、感电、月感电、'
                     '雷扩散、雷结晶、超绽放；不含蔓激化/绽放/烈绽放及燃烧持续）',
        'effect': '队伍中元素类型为雷或该反应另一元素的角色，若该元素不在 1 秒内置冷却中，'
                  '获得 10%～20% 对应元素伤害加成，持续 6 秒（同元素不叠加）；随后为本次加成过的元素进入 1 秒内置冷却',
        'implementation': 'gi_simulator.equipment.weapons.hakushin_ring.mechanics:on_reaction',
    },
)
