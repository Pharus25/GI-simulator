"""旅行者：七种元素形态各是一个独立的角色键（``traveleranemo`` …），空 / 荧是同一角色的两个版本。

上游按元素给出天赋与命座记录（``talents/traveler<元素>.json``，记录 ID 702～708），属性与体型在 ``characters/aether.json`` /
``lumine.json``。游戏内的角色 ID（10000005 / 10000007）不区分元素，因此每种形态用自己的天赋记录 ID 作为角色 ID。
空与荧的天赋相同，只有普攻动作、重击第二段倍率和各动作帧不同，用队员的 ``variant``（``'lumine'`` 默认，同 gcsim 的
``traveler<元素>`` 别名；或 ``'aether'``）区分；两者的基础属性与成长曲线相同。
"""
from types import MappingProxyType

from .characters import (TRAVELERANEMO, TRAVELERCRYO, TRAVELERDENDRO, TRAVELERELECTRO, TRAVELERGEO, TRAVELERHYDRO,
                         TRAVELERPYRO)

# 版本名即上游角色记录键；第一个为默认。
LUMINE, AETHER = 'lumine', 'aether'
VARIANTS = (LUMINE, AETHER)
PROTAGONIST_IDS = MappingProxyType({AETHER: 10000005, LUMINE: 10000007})

TRAVELERS = (TRAVELERANEMO, TRAVELERGEO, TRAVELERELECTRO, TRAVELERDENDRO, TRAVELERHYDRO, TRAVELERPYRO, TRAVELERCRYO)

# 形态 -> (元素, 中文元素名)
FORMS = MappingProxyType({
    TRAVELERANEMO.key: ('anemo', '风'), TRAVELERGEO.key: ('geo', '岩'), TRAVELERELECTRO.key: ('electro', '雷'),
    TRAVELERDENDRO.key: ('dendro', '草'), TRAVELERHYDRO.key: ('hydro', '水'), TRAVELERPYRO.key: ('pyro', '火'),
    TRAVELERCRYO.key: ('cryo', '冰'),
})
FORM_IDS = MappingProxyType({form.character_id: form.key for form in TRAVELERS})
TRAVELER_IDS = frozenset({*PROTAGONIST_IDS.values(), *FORM_IDS})

# 剧情任务给旅行者的永久属性，本地数据没有，按 gcsim（storybuffs.go，默认全部完成）计入角色面板；比例属性 0.2 表示 20%。
# 须弥魔神任务 +3 基础攻击力；丝柯克传说任务 +7 基础攻击力、+15 元素精通、+50 基础生命值；其余来自挪德卡莱「真月」。
STORY_STATS = MappingProxyType({
    'FIGHT_PROP_BASE_ATTACK': 3 + 7, 'FIGHT_PROP_BASE_HP': 50, 'FIGHT_PROP_ELEMENT_MASTERY': 15 + 60,
    'FIGHT_PROP_CRITICAL': .1, 'FIGHT_PROP_CRITICAL_HURT': .2, 'FIGHT_PROP_CHARGE_EFFICIENCY': .2,
    'FIGHT_PROP_ATTACK_PERCENT': .2, 'FIGHT_PROP_HP_PERCENT': .2, 'FIGHT_PROP_DEFENSE_PERCENT': .2,
})


def is_traveler(character) -> bool:
    """``character`` 为已加载的角色或角色 ID；不论元素与空 / 荧。"""
    return getattr(character, 'id', character) in TRAVELER_IDS


def check_single_traveler(ids) -> None:
    if sum(identity in TRAVELER_IDS for identity in ids) > 1:
        raise ValueError('Party cannot contain more than one Traveler, whatever the elements')


def record_key(key: str) -> str:
    """角色键对应的上游 ``characters/`` 记录键；旅行者各元素形态没有自己的记录，读荧的。"""
    return LUMINE if key in FORMS else key
