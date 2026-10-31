from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import StateEvent
from ..types import EquipmentEffect, EquipmentEffects


class Tenacity(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        effects = EquipmentEffects()
        if skill.damage_type != 'skill' or not hit_context.hit:
            return effects
        if equipment_input(hit_context, context.character.id, 'artifact:tenacityofthemillelith', hit=True).ready is None:
            raise ValueError('Tenacity skill hit requires explicit tenacity_ready (0.5s gate)')
        if not equipment_input(hit_context, context.character.id, 'artifact:tenacityofthemillelith', hit=True).ready:
            return effects
        identity = context.character.id
        effects.applied_effects = [AppliedEffect(effect_id='tenacity', source_id=identity,
            target='member', target_index=i, duration=3, exclusive_group='tenacity', strength=20,
            buff=Buff(name='千岩牢固四件套', attack_percent=20, shield_strength=30))
            for i in range(len(request.party))]
        effects.state_events.append(StateEvent(source_id=identity, key='tenacity.cooldown',
                                               operation='activate', duration=.5))
        return effects


def validate_record(data):
    if (data['effect2Pc'], data['effect4Pc']) != ('生命值提升20%。', '元素战技命中敌人后，使队伍中附近的所有角色攻击力提升20%，护盾强效提升30%，持续3秒。该效果每0.5秒至多触发一次。装备此圣遗物套装的角色处于队伍后台时，依然能触发该效果。'):
        raise ValueError('Artifact description changed; review calculation rules')
