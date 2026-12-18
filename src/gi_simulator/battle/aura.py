"""Attachment ICD and atomic gauge preparation over the shared scheduler."""
from copy import deepcopy
from dataclasses import dataclass, field
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.data.reaction_rules import AURA_ELEMENTS, GAUGE_RULES, HIT_REACTIONS, event_elements, RULES_VERSION
from .timing import merge_timings
from .gauges import Aura, Occurrence, EPSILON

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
    damage_type: str | None = None
    skill_key: str | None = None
    committed: bool = False
    deferred: bool = False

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


class SelfAuras:
    """Auras on the active character (gcsim ApplySelfInfusion), in U with a linear decay; e.g. 鼓舞领域的火元素."""
    ELEMENTS = ('electro', 'pyro', 'hydro', 'cryo')   # gcsim 风元素攻击的扩散顺序

    def __init__(self, battle):
        self.battle = battle
        self.auras = {}   # element -> [units, decay per frame, frame of the last change]

    def units(self, element):
        aura = self.auras.get(element)
        if aura is None:
            return 0.0
        units, decay, frame = aura
        return max(0.0, units - decay * (self.battle.frame - frame))

    def elements(self):
        return [e for e in self.ELEMENTS if self.units(e) > EPSILON]

    def apply(self, element, units, frames, frame):
        """Returns the frame the aura runs out."""
        current = self.units(element)
        if current > EPSILON:
            decay = self.auras[element][1]
            # 已有附着时只补足到本次的量，衰减速度不变（gcsim 同）。
            self.auras[element] = [max(current, units), decay, frame]
        else:
            self.auras[element] = [units, units / frames, frame]
        units, decay, _ = self.auras[element]
        return frame + units / decay

    def reduce(self, element, amount):
        current = self.units(element)
        used = min(amount, current)
        self.auras[element] = [current - used, self.auras[element][1], self.battle.frame]
        return used


SELF_SWIRL_AOE_DELAY = 5    # gcsim queueSwirl：自身一次（1 帧）之后 4 帧的范围攻击
SELF_SWIRL_GCD = 6          # 同元素的扩散攻击 0.1 秒一次
# 晚于同帧的命中（默认优先级 1）和周期到期（优先级 2）。只在 gcsim_frame_order 下使用。
DEFERRED_AURA_PRIORITY = 3


def swirl_attack_units(consumed, source):
    """扩散范围攻击的附着量：``consumed`` 为扩散消耗的风元素量，``source`` 为风元素攻击的量（gcsim
    calcSwirlAtkDurability，以 U 计：25 点耐久为 1U）。"""
    consumed, source = consumed * 25, source * 25
    return (1.25 * (.5 * consumed - 1) + 25 if consumed < source else 1.25 * (source - 1) + 25) / 25


class ElementalSystem:
    def __init__(self, battle):
        self.battle = battle
        self.gauge = Aura()
        self.extra_gauges = [Aura() for _ in battle.config.extra_enemies]
        self.self_auras = SelfAuras(battle)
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
        result = ReactionResolution(index, element, units, resource_cost=skill.verdant_dew_cost,
                                    damage_type=skill.damage_type,
                                    skill_key=skill.source.key if skill.source is not None else None)
        if skill.reaction_damage and skill.reaction_damage not in self.effects.context.enabled_variants:
            raise ValueError(f'{skill.reaction_damage.value} requires a registered or explicit reaction capability')
        if result.resource_cost > self.effects.context.dew:
            raise ValueError('Insufficient Verdant Dew')
        physical = element in ('none', 'physical')
        blunt = bool(config.blunt or skill.damage_type == 'plunge' or element == 'geo')
        allowed = False
        if physical and units:
            # 物理攻击同样推进附着冷却的计数（gcsim WillApplyEle 对所有带元素量的攻击计数），如附魔前的普攻段。
            _, result.icd_identity, result.icd_update = self.check_icd(execution, skill, config)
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

    def defers_attachment(self, result):
        """gcsim ``AttachOrRefill``：没有发生反应的附着不在命中当时写入，改到同帧其余事件之后。"""
        return (self.battle.config.gcsim_frame_order and result.gauge is not None and not result.reactions
                and not result.core_hits and result.units > EPSILON and result.element in AURA_ELEMENTS)

    def commit(self, execution, result):
        """命中在伤害计算之前的一半（gcsim ``enemy.attack`` 先 ``React`` 再 ``calc``）：提交附着冷却、资源与附着，
        转化草原核，并发布本次命中触发的反应事件，使订阅者施加的减抗、减防作用于这一击本身。重复调用无效。"""
        if result.committed:
            return
        result.committed = True
        if result.icd_identity is not None:
            self.icd[result.icd_identity] = result.icd_update
        self.icd.update(result.core_updates)
        if result.resource_cost:
            self.effects.consume_resource(result.resource_cost, owner=execution.actor)
        if result.gauge is not None and self.defers_attachment(result):
            result.deferred = True
            element, units, owner, hit = result.element, result.units, execution.actor, result.hit
            frame = self.battle.frame

            def apply():
                before = self.gauge.snapshot()
                self.gauge.attach(element, units, owner)
                self.effects.record_application(element, units, owner)
                self.effects.reconcile()
                self.battle.log('aura', owner, hit=hit, element=element, aura_units=units, consumed=0,
                                aura_element=None, reaction_multiplier=1, before=before, deferred=True,
                                **self.gauge.snapshot(), rules_version=RULES_VERSION)

            self.battle.schedule(frame, apply, priority=DEFERRED_AURA_PRIORITY)
        elif result.gauge is not None:
            self.gauge = result.gauge
            self.effects.record_application(result.element, result.units, execution.actor)
        self.effects.transform_cores(result.core_hits, result.element, execution.actor, execution.start,
                                     result.damage_type)
        for occurrence in result.reactions:
            self.announce(occurrence, execution.actor, damage_type=result.damage_type, skill_key=result.skill_key)

    def settle(self, execution, result, reaction_multiplier):
        """命中伤害之后的一半：记录反应并结算其后果（剧变伤害、结晶晶片、感电/燃烧状态等，gcsim 同样排在触发命中之后），
        再记录附着。``reaction_multiplier`` 为本命中的增幅倍率，仅用于日志。"""
        b = self.battle
        self.commit(execution, result)
        for occurrence in result.reactions:
            self.record(occurrence, execution.actor, execution.start, result.hit, reaction_multiplier, result.element)
        if result.gauge is not None and not result.deferred:
            self.effects.reconcile()
            if result.element not in ('none', 'physical'):
                b.log('aura', execution.actor, hit=result.hit, element=result.element,
                      aura_units=result.units, consumed=result.consumed, aura_element=result.aura_element,
                      reaction_multiplier=reaction_multiplier, before=result.before,
                      **self.gauge.snapshot(), rules_version=RULES_VERSION)

    def publish(self, occurrence, owner, cast_frame, hit=None, reaction_multiplier=1, element=None, *,
                damage_type=None):
        self.announce(occurrence, owner, damage_type=damage_type)
        self.record(occurrence, owner, cast_frame, hit, reaction_multiplier, element)

    def announce(self, occurrence, owner, *, damage_type=None, skill_key=None):
        """发布反应事件（队伍与装备的 on_event 在此生效）。"""
        b = self.battle
        from gi_simulator.skills.runtime import collect_party_values
        # Characters report Nightsoul's Blessing through the generic `statuses` hook.
        blessing = any(s.key == 'nightsoul_blessing' and s.active and s.target_id == owner
                       for s in collect_party_values(b.world, 'statuses'))
        b.external(ReactionEvent(source_id=owner, reaction=occurrence.reaction,
            elements=event_elements(occurrence.reaction, occurrence.aura_element),
            nightsoul_blessing=blessing, ongoing=occurrence.ongoing, damage_type=damage_type, skill_key=skill_key),
            assumed=False)

    def record(self, occurrence, owner, cast_frame, hit=None, reaction_multiplier=1, element=None):
        b = self.battle
        b.log('reaction', owner, reaction=occurrence.reaction.value, hit=hit, element=element,
              aura_element=occurrence.aura_element, consumed=occurrence.consumed,
              reaction_multiplier=reaction_multiplier, contributors=sorted(occurrence.contributors),
              frozen_until=self.frozen_until, immune=b.config.freeze_immune, rules_version=RULES_VERSION)
        self.effects.react(occurrence, owner, cast_frame)

    def self_swirl(self, owner, units):
        """gcsim Player.ReactWithSelf：风元素攻击扩散当前场上角色身上的元素，每个元素的附着至多减少攻击量的一半；
        扩散的范围攻击 5 帧后命中敌人，附着该元素（附着量按消耗量换算），并造成扩散伤害（水元素没有伤害）。
        范围攻击的附着可与敌人身上的元素反应（如增幅扩散伤害）；自身扩散不触发翠绿之影等针对敌人的扩散效果。"""
        b = self.battle
        swirled = []
        for element in self.self_auras.elements():
            if units <= EPSILON:
                break
            # 附着至多减少攻击量的一半；按减少量换算消耗的风元素（gcsim reduce 返回减少量 / 0.5）。
            consumed = self.self_auras.reduce(element, units * .5) / .5
            attack_units = swirl_attack_units(consumed, units)
            units -= consumed
            swirled.append(element)
            b.log('self_swirl', owner, element=element, consumed=consumed, aura_units=attack_units)
            if not b.ready(0, ('self_swirl', element)):
                continue
            b.gate(0, ('self_swirl', element), SELF_SWIRL_GCD, inclusive=False)
            cast = b.frame

            def aoe(element=element, attack_units=attack_units, cast=cast):
                def damage(occurrences):
                    if element == 'hydro':
                        return
                    amp = next((o.reaction for o in occurrences if o.reaction in (Reaction.VAPORIZE, Reaction.MELT)), None)
                    self.effects.damage(Reaction.SWIRL, element, owner, cast, amplifying=amp)
                self.apply_secondary(element, attack_units, owner, cast, deal_damage=damage)
            b.schedule(b.frame + SELF_SWIRL_AOE_DELAY, aoe)
        return swirled

    def spread(self, element, consumed, owner, cast_frame):
        """Swirl on the primary enemy also hits each extra enemy and applies the absorbed element there."""
        if not self.extra_gauges:
            return
        if element == 'frozen':
            element = 'cryo'
        units = swirl_attack_units(max(consumed, 0), 1)
        if units <= EPSILON or element not in ('pyro', 'hydro', 'electro', 'cryo'):
            return
        battle = self.battle
        for index in range(len(self.extra_gauges)):
            battle.hit_target = index + 1
            try:
                self.effects.damage(Reaction.SWIRL, element, owner, cast_frame)
                gauge = deepcopy(self.extra_gauges[index])
                gauge.advance(battle.frame)
                occurrences = gauge.resolve(element, units, battle.config.freeze_immune, owner=owner,
                    enabled=self.effects.context.enabled_variants,
                    crystallize_ready=battle.ready(0, 'crystallize'))
                self.extra_gauges[index] = gauge
                for occurrence in occurrences:
                    self.publish(occurrence, owner, cast_frame)
                battle.log('aura', owner, element=element, aura_units=units, secondary=True,
                           target=index + 1, **gauge.snapshot())
            finally:
                battle.hit_target = 0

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
