"""流浪的晚星：每 10 秒按非 Extra 元素精通为自身与队友提供 Extra 固定攻击力。"""
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import Buff
from ...explanation import collected, explain
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_KEY, KEY, PARTY_SHARE_RATIO, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if state.self_attack <= 0:
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', flat_attack=state.self_attack, extra=True),
            SOURCE,
            'atk_buff',
            owner_id=context.character.id,
        )
    ]


def party_attack_buffs(context, request, index):
    if request.party[index].character.id == context.character.id:
        return []
    state = context.state.effect(SOURCE)
    if state.party_attack <= 0:
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}·队友', flat_attack=state.party_attack, extra=True),
            SOURCE,
            'atk_buff',
            owner_id=context.character.id,
        )
    ]


def refresh_in_place(request, source_id, state):
    index = next(i for i, m in enumerate(request.party) if m.character.id == source_id)
    member = request.party[index]
    _, _, _, (em_to_atk_percent,) = resolve_weapon_properties(member.weapon)
    em = resolve_member_stats(request, index, non_extra=True)['elemental_mastery']
    self_atk = em * em_to_atk_percent / 100
    party_atk = self_atk * PARTY_SHARE_RATIO
    state.self_attack = self_atk
    state.party_attack = party_atk
    return self_atk, party_atk


def refresh_wandering_evenstar(request, source_id, *, explanation=None):
    """显式接口：按装备者当前非 Extra 元素精通刷新自身与队友固定攻击力；返回新请求。"""
    def apply(state):
        self_atk, party_atk = refresh_in_place(request, source_id, state)
        explain(SOURCE, 'atk_buff', owner_id=source_id, self_attack=self_atk, party_attack=party_atk)

    return update_holder_state(
        request, source_id, SOURCE, KEY, apply,
        label='Wandering Evenstar', explanation=explanation,
    )


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Wandering Evenstar window: {key}')
    state.self_attack = 0.0
    state.party_attack = 0.0


def expire_wandering_evenstar(request, source_id, *, explanation=None):
    """显式接口：12 秒持续时间结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Wandering Evenstar', explanation=explanation, window='buff',
    )


class WanderingEvenstar(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return party_attack_buffs(context, request, index)
