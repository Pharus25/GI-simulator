"""镇山之钉：常驻战技增伤；其他角色施放战技后额外提升 8 秒，不叠层、重复刷新。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (base_bonus, other_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=base_bonus,
                damage_types=['skill'],
            ),
            SOURCE,
            'skill_bonus',
            owner_id=identity,
        )
    ]
    if context.state.effect(SOURCE).active:
        buffs.append(
            collected(
                Buff(
                    name=f'{meta["name"]}·{PASSIVE_NAME}·队友战技',
                    damage_bonus=other_bonus,
                    damage_types=['skill'],
                ),
                SOURCE,
                'other_skill',
                owner_id=identity,
            )
        )
    return buffs


def on_other_skill_cast(context, request):
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    caster_id = request.party[request.caster_index].character.id
    if not context.off_field or caster_id == identity:
        observe(SOURCE, 'other_skill', owner_id=identity, reason='holder_is_caster')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True})
    explain(SOURCE, 'other_skill', owner_id=identity, caster=caster_id, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Mountain Bracing Bolt window: {key}')
    state.active = False


def expire_mountain_bracing_bolt(request, source_id, *, explanation=None):
    """显式接口：8 秒额外元素战技伤害加成结束；返回新请求。"""
    return update_holder_state(
        request,
        source_id,
        SOURCE,
        KEY,
        lambda s: expire_in_place(s, BUFF_KEY),
        label='Mountain Bracing Bolt',
        explanation=explanation,
        window='other_skill',
    )


class MountainBracingBolt(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_party_cast(self, context, request):
        return on_other_skill_cast(context, request)
