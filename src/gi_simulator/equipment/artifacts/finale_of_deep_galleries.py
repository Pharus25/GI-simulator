from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ..common import current_energy
from ..types import EquipmentEffect, EquipmentEffects, StateChange


class FinaleOfDeepGalleries(EquipmentEffect):
    def collect_buffs(self, context):
        if context.damage_type not in ('normal', 'burst'):
            return []
        if current_energy(context.character, context.state) != 0:
            return []
        state = context.state.effect('artifact:finaleofthedeepgalleries')
        return [Buff(name=f'深廊终曲4件·{label}', damage_bonus=60, damage_types=[kind])
                for kind, label, blocked in [('normal', '普攻', state.normal_blocked),
                                             ('burst', '爆发', state.burst_blocked)]
                if kind == context.damage_type and not blocked]

    def after_damage(self, context, skill, result):
        if result.non_critical <= 0 or skill.damage_type not in ('normal', 'burst'):
            return EquipmentEffects()
        field = 'burst_blocked' if skill.damage_type == 'normal' else 'normal_blocked'
        state = context.state.effect('artifact:finaleofthedeepgalleries').model_copy(deep=True)
        setattr(state, field, True)
        identity = context.character.id
        return EquipmentEffects(
            state_changes=[StateChange(identity, 'artifact:finaleofthedeepgalleries', state)],
            state_events=[StateEvent(source_id=identity, key=f'finale_{field}', operation='refresh', duration=6)],
        )


def validate_record(data):
    if data['effect2Pc'] != '获得15%冰元素伤害加成。' or data['effect4Pc'] != '装备者的元素能量为0时，普通攻击造成的伤害提升60%，元素爆发造成的伤害提升60%。装备者的普通攻击造成伤害后，上述元素爆发伤害提升效果将失效6秒；装备者的元素爆发造成伤害后，上述普通攻击伤害提升效果将失效6秒。角色处于队伍后台也能触发。':
        raise ValueError('Artifact description changed; review calculation rules')
