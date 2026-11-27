"""Attachment ICD and atomic gauge preparation over the shared scheduler."""
from copy import deepcopy
from dataclasses import dataclass, field
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.data.reaction_rules import GAUGE_RULES, HIT_REACTIONS, event_elements, RULES_VERSION
from .timing import merge_timings
from .gauges import Aura, Occurrence

REACTION_RULES = GAUGE_RULES


@dataclass
class ReactionResolution:
    hit: int
    element: str
    units: float
    gauge: Aura | None = None
    reactions: list[Occurrence] = field(default_factory=list)
    icd_identity: tuple | None = None
    icd_update: tuple[int, int] | None = None
    core_updates: dict = field(default_factory=dict)
    core_hits: list[int] = field(default_factory=list)
    resource_cost: int = 0
    before: dict = field(default_factory=dict)

    @property
    def reaction(self):
        return next((r.reaction for r in self.reactions if r.reaction in HIT_REACTIONS),
                    self.reactions[0].reaction if self.reactions else None)

    @property
    def aura_element(self):
        return self.reactions[0].aura_element if self.reactions else None

    @property
    def consumed(self):
        return sum(r.consumed for r in self.reactions)

    @property
    def shatter(self):
        return any(r.reaction == Reaction.SHATTER for r in self.reactions)


class ElementalSystem:
    def __init__(self, battle):
        self.battle = battle
        self.gauge = Aura()
        self.icd = {}
        from .reaction_effects import ReactionEffects
        self.effects = ReactionEffects(self)

    def initialize(self):
        self.effects.initialize()

    def advance(self, frame):
        self.gauge.advance(frame)

    @property
    def values(self):
        return self.gauge.values

    @property
    def frozen_until(self):
        return self.gauge.frozen_end() if self.gauge.frozen else 0

    def check_icd(self, execution, skill, config, *, target=None):
        group = config.icd_group or ('normal' if skill.damage_type == 'normal' else getattr(execution.action, 'key', skill.name))
        identity = (execution.actor, group) if target is None else (execution.actor, group, target)
        last, count = self.icd.get(identity, (-10000, 0))
        interval = config.icd_frames if config.icd_frames is not None else 150
        if self.battle.frame - last >= interval:
            last, count = self.battle.frame, 0
        sequence = config.icd_sequence
        if sequence is not None:
            allowed = count < len(sequence) and sequence[count] > 0
        else:
            allowed = count % (config.icd_hits or 3) == 0
            if config.icd_hits is None and count >= 24:
                allowed = False
        return allowed, identity, (last, count + 1)

    def prepare(self, execution, index, skill):
        config = execution.timing
        override = config.hit_applications.get(index)
        if override is not None:
            config, _ = merge_timings(('action', config), ('hit', override))
        element = skill.element.name.lower()
        if skill.reaction_damage:
            # 直接月/星伤害默认不附着（gcsim 元素量为 0），不继承动作级 aura_units；个别例外用逐段配置声明。
            units = override.aura_units if override is not None and override.aura_units is not None else 0
        else:
            units = 1 if config.aura_units is None else config.aura_units
        result = ReactionResolution(index, element, units, resource_cost=skill.verdant_dew_cost)
        if skill.reaction_damage and skill.reaction_damage not in self.effects.context.enabled_variants:
            raise ValueError(f'{skill.reaction_damage.value} requires a registered or explicit reaction capability')
        if result.resource_cost > self.effects.context.dew:
            raise ValueError('Insufficient Verdant Dew')
        physical = element in ('none', 'physical')
        blunt = bool(config.blunt or skill.damage_type == 'plunge' or element == 'geo')
        allowed = False
        if not physical and units:
            allowed, result.icd_identity, result.icd_update = self.check_icd(execution, skill, config)
            if element in ('pyro', 'electro') and config.hits_cores is not False:
                for core in self.effects.cores.values():
                    hit, key, update = self.check_icd(execution, skill, config, target=('core', core.identity))
                    result.core_updates[key] = update
                    if hit:
                        result.core_hits.append(core.identity)
        if not allowed and not (blunt and self.gauge.frozen):
            return result
        result.gauge = deepcopy(self.gauge)
        result.gauge.advance(self.battle.frame)
        result.before = self.gauge.snapshot()
        effective = units if allowed else 0
        if allowed and config.icd_sequence is not None:
            effective *= config.icd_sequence[result.icd_update[1] - 1]
        result.units = effective
        result.reactions = result.gauge.resolve(element, effective, self.battle.config.freeze_immune,
            owner=execution.actor, enabled=self.effects.context.enabled_variants,
            crystallize_ready=self.battle.ready(0, 'crystallize'), blunt=blunt)
        return result

    def aura_names(self, gauge=None):
        """Element names on the enemy for hit conditions; frozen/quicken/burning listed separately."""
        gauge = self.gauge if gauge is None else gauge
        names = [k for k, v in gauge.values.items() if v.get('units', 0) > 0]
        if gauge.frozen > 0: names.append('frozen')
        if gauge.quicken: names.append('quicken')
        if gauge.burning: names.append('burning')
        return names

    def commit(self, execution, result, reaction_multiplier):
        b = self.battle
        if result.icd_identity is not None:
            self.icd[result.icd_identity] = result.icd_update
        self.icd.update(result.core_updates)
        if result.resource_cost:
            self.effects.consume_resource(result.resource_cost, owner=execution.actor)
        if result.gauge is not None:
            self.gauge = result.gauge
            self.effects.record_application(result.element, result.units, execution.actor)
        self.effects.transform_cores(result.core_hits, result.element, execution.actor, execution.start)
        for occurrence in result.reactions:
            self.publish(occurrence, execution.actor, execution.start, result.hit, reaction_multiplier, result.element)
        if result.gauge is not None:
            self.effects.reconcile()
            if result.element not in ('none', 'physical'):
                b.log('aura', execution.actor, hit=result.hit, element=result.element,
                      aura_units=result.units, consumed=result.consumed, aura_element=result.aura_element,
                      reaction_multiplier=reaction_multiplier, before=result.before,
                      **self.gauge.snapshot(), rules_version=RULES_VERSION)

    def publish(self, occurrence, owner, cast_frame, hit=None, reaction_multiplier=1, element=None):
        b = self.battle
        from gi_simulator.skills.runtime import collect_party_values
        # Characters report Nightsoul's Blessing through the generic `statuses` hook.
        blessing = any(s.key == 'nightsoul_blessing' and s.active and s.target_id == owner
                       for s in collect_party_values(b.world, 'statuses'))
        b.external(ReactionEvent(source_id=owner, reaction=occurrence.reaction,
            elements=event_elements(occurrence.reaction, occurrence.aura_element),
            nightsoul_blessing=blessing, ongoing=occurrence.ongoing), assumed=False)
        b.log('reaction', owner, reaction=occurrence.reaction.value, hit=hit, element=element,
              aura_element=occurrence.aura_element, consumed=occurrence.consumed,
              reaction_multiplier=reaction_multiplier, contributors=sorted(occurrence.contributors),
              frozen_until=self.frozen_until, immune=b.config.freeze_immune, rules_version=RULES_VERSION)
        self.effects.react(occurrence, owner, cast_frame)

    def apply_secondary(self, element, units, owner, cast_frame, *, deal_damage=None):
        """Reaction-generated applications use the same resolver and commit order."""
        gauge = deepcopy(self.gauge)
        occurrences = gauge.resolve(element, units, self.battle.config.freeze_immune, owner=owner,
            enabled=self.effects.context.enabled_variants, crystallize_ready=self.battle.ready(0, 'crystallize'))
        if deal_damage:
            deal_damage(occurrences)
        self.gauge = gauge
        self.effects.record_application(element, units, owner)
        for occurrence in occurrences:
            self.publish(occurrence, owner, cast_frame)
        self.effects.reconcile()
        self.battle.log('aura', owner, element=element, aura_units=units, secondary=True, **gauge.snapshot())
