"""玛海菈的水色：每 10 秒按非额外元素精通为自身与队友提供 Extra 攻击力加成。"""
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.actions import ActionEffects
from ...explanation import collected, effect_origin, explain
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import DURATION_SECONDS, PARTY_SHARE_RATIO, PASSIVE_NAME, SOURCE


def apply_aquamarine_effects(request, source_id):
    """按装备者当前非额外元素精通计算固定攻击力加成，构造自身与队友的持续 12 秒效果。"""
    index, member = next((i, m) for i, m in enumerate(request.party) if m.character.id == source_id)
    meta, _, _, (em_to_atk_percent,) = resolve_weapon_properties(member.weapon)
    em = resolve_member_stats(request, index, non_extra=True)['elemental_mastery']
    self_atk = em * em_to_atk_percent / 100
    party_atk = self_atk * PARTY_SHARE_RATIO

    applied = [
        AppliedEffect(
            origin=effect_origin(SOURCE, 'atk_buff', source_id),
            effect_id='makhairaaquamarine.self',
            source_id=source_id,
            target='member',
            target_index=index,
            duration=DURATION_SECONDS,
            buff=collected(
                Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', flat_attack=self_atk, extra=True),
                SOURCE,
                'atk_buff',
                owner_id=source_id,
            ),
        )
    ]
    for i, m in enumerate(request.party):
        if i == index:
            continue
        applied.append(
            AppliedEffect(
                origin=effect_origin(SOURCE, 'atk_buff', source_id),
                effect_id='makhairaaquamarine.party',
                source_id=source_id,
                target='member',
                target_index=i,
                duration=DURATION_SECONDS,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{PASSIVE_NAME}·队友', flat_attack=party_atk, extra=True),
                    SOURCE,
                    'atk_buff',
                    owner_id=source_id,
                ),
            )
        )
    explain(
        SOURCE,
        'atk_buff',
        owner_id=source_id,
        elemental_mastery=em,
        self_attack=self_atk,
        party_attack=party_atk,
        duration=DURATION_SECONDS,
    )
    return ActionEffects(applied_effects=applied)


class MakhairaAquamarine(EquipmentEffect):
    """每 10 秒周期效果由 battle_adapter 调度；显式单段接口不自动触发。"""
