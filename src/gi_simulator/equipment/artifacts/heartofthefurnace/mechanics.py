"""炉火融炼之心：四件套的星烁触发；二件套由 ARTIFACT_RULES 收集。

装备者触发星超导/星扩散（gcsim OnStellarConduct/OnStellarSwirl 且 ActorIndex 为装备者），或造成星烁反应伤害
（gcsim OnEnemyDamage 且 AttackTag.IsStellar，含直接星烁伤害）时，给装备者 12 秒攻击力加成、给全队 12 秒星烁反应增伤。
增伤按 ``STELLAR_GROUP`` 分组，多名装备者不叠加。
"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, FORGE_NAME, FORGE_ATTACK, STELLAR_BONUS, DURATION, STELLAR_GROUP

STELLAR = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def grant_forge(context, request, trigger):
    identity = context.character.id
    holder = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    explain(SOURCE, 'forge', owner_id=identity, trigger=trigger, duration=DURATION)
    origin = effect_origin(SOURCE, 'forge', identity)
    name = f'{FORGE_NAME}·星烁反应增伤'
    effects = [AppliedEffect(effect_id='heartofthefurnace.stellar', exclusive_group=STELLAR_GROUP,
                             strength=STELLAR_BONUS, source_id=identity, target='member', target_index=index,
                             duration=DURATION, origin=origin,
                             buff=collected(Buff(name=name, reaction_modifiers=[ReactionModifier(
                                 name=name, reactions=set(STELLAR), damage_bonus=STELLAR_BONUS)]),
                                 SOURCE, 'forge', owner_id=identity))
               for index in range(len(request.party))]
    effects.append(AppliedEffect(effect_id='heartofthefurnace.attack', source_id=identity, target='member',
                                 target_index=holder, duration=DURATION, origin=origin,
                                 buff=collected(Buff(name=FORGE_NAME, attack_percent=FORGE_ATTACK), SOURCE, 'forge',
                                                owner_id=identity)))
    return EquipmentEffects(applied_effects=effects)


class HeartOfTheFurnace(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def on_event(self, context, request, event):
        if (isinstance(event, ReactionEvent) and event.reaction in STELLAR
                and event.source_id == context.character.id):
            return grant_forge(context, request, event.reaction.value)
        return EquipmentEffects()

    def on_reaction_damage(self, context, request, event):
        breakdown = event.result.breakdown
        if event.source_id == context.character.id and breakdown.reaction in STELLAR:
            return grant_forge(context, request, f'{breakdown.reaction.value}_damage')
        return EquipmentEffects()
