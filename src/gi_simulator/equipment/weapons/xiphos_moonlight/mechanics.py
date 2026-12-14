"""西福斯的月光：按装备者非 Extra 元素精通每 10 秒刷新自身与队伍充能效率。"""
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import Buff
from ...explanation import collected, explain
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import KEY, PARTY_SHARE_RATIO, PASSIVE_NAME, SOURCE

BUFF_KEY = 'xiphosmoonlight.buff'


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if state.self_er <= 0:
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', energy_recharge=state.self_er, extra=True),
            SOURCE,
            'er_conversion',
            owner_id=context.character.id,
        )
    ]


def party_er_buffs(context, request, index):
    if request.party[index].character.id == context.character.id:
        return []
    state = context.state.effect(SOURCE)
    if state.party_er <= 0:
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}·队伍', energy_recharge=state.party_er, extra=True),
            SOURCE,
            'er_conversion',
            owner_id=context.character.id,
        )
    ]


def refresh_in_place(request, source_id, state):
    index = next(i for i, m in enumerate(request.party) if m.character.id == source_id)
    member = request.party[index]
    _, _, _, (er_per_em,) = resolve_weapon_properties(member.weapon)
    em = resolve_member_stats(request, index, non_extra=True)['elemental_mastery']
    self_er = em * er_per_em
    party_er = self_er * PARTY_SHARE_RATIO
    state.self_er = self_er
    state.party_er = party_er
    return self_er, party_er


def refresh_xiphos(request, source_id, *, explanation=None):
    """显式接口：按装备者当前非 Extra 元素精通刷新自身与队伍充能效率；返回新请求。"""
    def apply(state):
        self_er, party_er = refresh_in_place(request, source_id, state)
        explain(SOURCE, 'er_conversion', owner_id=source_id, self_er=self_er, party_er=party_er)

    return update_holder_state(request, source_id, SOURCE, KEY, apply, label='Xiphos Moonlight',
                               explanation=explanation)


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Xiphos Moonlight window: {key}')
    state.self_er = 0.0
    state.party_er = 0.0


def expire_xiphos(request, source_id, *, explanation=None):
    """显式接口：12 秒持续时间结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
                               label='Xiphos Moonlight', explanation=explanation, window='buff')


class XiphosMoonlight(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return party_er_buffs(context, request, index)
