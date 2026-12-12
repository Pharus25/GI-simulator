"""Pure, single-target gauge transitions. No clocks, hooks or damage booking."""
import math
from dataclasses import dataclass, field
from gi_simulator.models.enums import Reaction as R
from gi_simulator.data.reaction_rules import AURA_ELEMENTS, GAUGE_RULES, PRIORITIES, variant

EPSILON = 1e-9


@dataclass
class Occurrence:
    reaction: R
    aura_element: str
    consumed: float = 0.
    contributors: set[int] = field(default_factory=set)
    # 燃烧已在进行中（命中前仍有燃烧与燃料）：gcsim 不发出 OnBurning。
    ongoing: bool = False


class Aura:
    def __init__(self):
        self.frame = 0
        self.values = {}
        self.contributors = {}
        self.source_units = {}
        self.owners = {}
        self.frozen = 0.
        self.frozen_contributors = set()
        self.frozen_source_units = {}
        self.decay = 10 / 60 / 25
        self.quicken = None
        self.burning = 0.
        self.burning_fuel = 0.

    def advance(self, frame):
        if frame < self.frame:
            raise ValueError('Cannot rewind elemental state')
        elapsed = frame - self.frame
        burning_elapsed = min(elapsed, self.burning_fuel * 150) if self.burning else 0
        for element, value in list(self.values.items()):
            rate = max(1 / 150, 2 * value['decay']) if element == 'dendro' and burning_elapsed else value['decay']
            self.consume(element, burning_elapsed * rate + (elapsed - burning_elapsed) * value['decay'])
        if self.quicken is not None:
            self.consume('quicken', burning_elapsed / 150 + (elapsed - burning_elapsed) * self.quicken['decay'])
        fuel_exhausted = self.burning and self.burning_fuel > 0 and elapsed >= self.burning_fuel * 150
        self.burning_fuel = max(0, self.burning_fuel - elapsed / 150)
        if fuel_exhausted:
            self.consume('dendro', self.amount('dendro'))
            self.consume('quicken', self.amount('quicken'))
        for _ in range(elapsed):
            if self.frozen > 0:
                self.decay += 2.5 / 3600 / 25
                self.consume('frozen', self.decay)
            else:
                self.decay = max(10 / 60 / 25, self.decay - 5 / 3600 / 25)
        if self.frozen <= EPSILON:
            self.frozen = 0.
            self.frozen_contributors.clear()
        self.frame = frame
        for value in self.values.values():
            value['expires'] = frame + math.ceil(value['units'] / value['decay'])
        if self.quicken is not None:
            self.quicken['expires'] = frame + math.ceil(self.quicken['units'] / self.quicken['decay'])
        if self.burning_fuel <= EPSILON:
            self.burning = 0.

    def amount(self, element):
        if element == 'frozen':
            return self.frozen
        if element == 'burning':
            return self.burning
        if element == 'quicken':
            return self.quicken['units'] if self.quicken else 0.
        return self.values.get(element, {}).get('units', 0.)

    def sources(self, element):
        return set(self.frozen_contributors if element == 'frozen' else self.contributors.get(element, ()))

    def consume(self, element, units):
        used = min(self.amount(element), max(0, units))
        if element == 'frozen':
            self.frozen -= used
            self.frozen_source_units = {k: v - used for k, v in self.frozen_source_units.items() if v - used > EPSILON}
            self.frozen_contributors = set(self.frozen_source_units)
            if self.frozen <= EPSILON:
                self.frozen = 0.
                self.frozen_contributors.clear()
        elif element == 'burning':
            self.burning -= used
        else:
            value = self.quicken if element == 'quicken' else self.values.get(element)
            if value is None:
                return used
            value['units'] -= used
            self.source_units[element] = {k: v - used for k, v in self.source_units.get(element, {}).items() if v - used > EPSILON}
            self.contributors[element] = set(self.source_units[element])
            if value['units'] <= EPSILON:
                if element == 'quicken':
                    self.quicken = None
                else:
                    self.values.pop(element, None)
                self.contributors.pop(element, None)
                self.owners.pop(element, None)
                self.source_units.pop(element, None)
            else:
                value['expires'] = self.frame + math.ceil(value['units'] / value['decay'])
        return used

    def attach(self, element, units, owner=0):
        if element not in AURA_ELEMENTS or units <= EPSILON:
            return
        amount = .8 * units
        previous = self.values.get(element)
        if previous is None or amount >= previous['units']:
            duration = 150 * units + 420
            decay = previous['decay'] if previous else amount / duration
            if element == 'pyro' and (previous is None or amount > previous['units']):
                decay = amount / duration
            self.values[element] = dict(units=amount, decay=decay, expires=self.frame + math.ceil(amount / decay))
        self.owners[element] = owner
        sources = self.source_units.setdefault(element, {})
        sources[owner] = max(sources.get(owner, 0), amount)
        self.contributors[element] = set(sources)

    def apply(self, element, units, immune=False):
        """Compatibility wrapper for callers requesting the first transition."""
        occurrences = self.resolve(element, units, immune)
        if not occurrences:
            return None, None, 0.
        first = occurrences[0]
        return first.reaction, first.aura_element, first.consumed

    def resolve(self, element, units, immune=False, *, owner=0, enabled=(), crystallize_ready=True, blunt=False):
        if element not in (*AURA_ELEMENTS, 'anemo', 'geo', 'none', 'physical'):
            raise ValueError(f'Unknown application element: {element}')
        events = []
        if blunt and self.frozen > EPSILON:
            sources = self.sources('frozen') | {owner}
            events.append(Occurrence(R.SHATTER, 'cryo', self.consume('frozen', 8), sources))
        if units <= EPSILON or element in ('none', 'physical'):
            return events
        remaining = units
        # Burning is a separate 2U layer; an extinguishing hit can continue into
        # the underlying aura using its remaining trigger gauge.
        if self.burning > EPSILON and element not in ('pyro', 'dendro'):
            rule = GAUGE_RULES.get((element, 'pyro'))
            if rule:
                reaction, factor = rule
                if reaction != R.CRYSTALLIZE or crystallize_ready:
                    used = self.consume('burning', remaining * factor)
                    self.consume('pyro', used)
                    events.append(Occurrence(variant(reaction, 'pyro', enabled), 'pyro', used,
                                             self.sources('dendro') | {owner}))
                    remaining -= used / factor
                if remaining <= EPSILON or self.burning > EPSILON:
                    return events
        had_quicken = self.quicken is not None
        if had_quicken and element in ('electro', 'dendro'):
            events.append(Occurrence(R.AGGRAVATE if element == 'electro' else R.SPREAD,
                                     'dendro', 0, self.sources('quicken') | {owner}))
        priorities = list(PRIORITIES[element])
        if self.frozen > EPSILON and element in ('anemo', 'geo', 'pyro', 'electro'):
            priorities.insert(priorities.index('cryo') + (element in ('anemo', 'geo')), 'frozen')
        reacted = False
        combined_dendro = False
        combined_cryo = False
        created_quicken = False
        preserve_trigger = had_quicken and element in ('electro', 'dendro')
        for aura_key in priorities:
            if remaining <= EPSILON:
                break
            if self.amount(aura_key) <= EPSILON:
                continue
            if aura_key == 'cryo' and combined_cryo:
                continue
            if aura_key == 'hydro' and self.frozen > EPSILON and element in ('pyro', 'electro'):
                continue
            aura_element = 'cryo' if aura_key == 'frozen' else aura_key
            rule = GAUGE_RULES.get((element, aura_element))
            if rule is None:
                continue
            base, factor = rule
            if base in (R.BLOOM, R.BURNING) and aura_key in ('quicken', 'dendro'):
                if combined_dendro:
                    continue
                combined_dendro = True
            reaction = variant(base, aura_element, enabled)
            if reaction == R.CRYSTALLIZE and not crystallize_ready:
                continue
            aura_sources = self.sources(aura_key)
            sources = aura_sources | {owner}
            if base == R.ELECTRO_CHARGED and self.frozen > EPSILON:
                continue
            if aura_key == 'frozen' and element == 'electro':
                sources.update(self.sources('cryo'))
                cryo_used = self.consume('cryo', remaining)
                used = cryo_used + self.consume('frozen', remaining - cryo_used)
            else:
                used = self.consume(aura_key, remaining * factor) if factor else 0.
            if aura_key == 'frozen' and element in ('pyro', 'electro'):
                combined_cryo = True
                if element == 'pyro':
                    sources.update(self.sources('cryo'))
                    used = max(used, self.consume('cryo', remaining * factor))
            if base == R.BLOOM and element == 'hydro':
                other = 'quicken' if aura_key == 'dendro' else 'dendro'
                sources.update(self.sources(other))
                used = max(used, self.consume(other, remaining * factor))
                self.burning_fuel = max(0, self.burning_fuel - remaining * factor)
            ongoing = base == R.BURNING and self.burning > EPSILON and self.burning_fuel > EPSILON
            events.append(Occurrence(reaction, 'dendro' if aura_key == 'quicken' else aura_element, used, sources,
                                     ongoing))
            reacted = True
            if aura_key == 'frozen' and element == 'electro':
                remaining = 0
                preserve_trigger = False
                break
            if reaction == R.CRYSTALLIZE:
                crystallize_ready = False
            if base == R.ELECTRO_CHARGED:
                preserve_trigger = True
                continue
            if base == R.BURNING:
                self.burning = 2.
                # gcsim TryBurning：草元素总是以 0.8 倍附着量覆盖燃料；火元素只在燃烧尚未进行时取草 / 激化量作燃料，
                # 燃烧进行中再受火元素不改变燃料。
                if element == 'dendro':
                    self.burning_fuel = .8 * remaining
                elif not ongoing:
                    self.burning_fuel = max(self.amount('dendro'), self.amount('quicken'), self.burning_fuel)
                preserve_trigger = True
                continue
            if base == R.QUICKEN:
                created_quicken = True
                duration = (5 * used + 6) * 60
                if used > EPSILON:
                    if self.quicken is None or used >= self.quicken['units']:
                        self.quicken = dict(units=used, decay=used / duration, expires=self.frame + math.ceil(duration))
                    self.contributors.setdefault('quicken', set()).update(sources)
                    ledger = self.source_units.setdefault('quicken', {})
                    for source in sources:
                        ledger[source] = max(ledger.get(source, 0), used)
                remaining -= used
                preserve_trigger = False
                continue
            if base == R.FREEZE:
                if not immune:
                    self.frozen = max(self.frozen, 2 * used)
                    cryo_sources = {owner} if element == 'cryo' else aura_sources
                    for source in cryo_sources:
                        self.frozen_source_units[source] = max(self.frozen_source_units.get(source, 0), 2 * used)
                    self.frozen_contributors = set(self.frozen_source_units)
                remaining -= used
                # KQM（Simultaneous Hydro/Frozen Application）：1U 冰附着上施加 2U 水只得到冻结；
                # 共存于冻结之下的是原附着的剩余量，触发元素的剩余量不留作附着（gcsim 同）。
                preserve_trigger = False
                continue
            remaining -= used / factor
            # Reactions consume excess trigger without leaving ordinary aura.
            preserve_trigger = False
        if not reacted or preserve_trigger:
            self.attach(element, remaining, owner)
        if created_quicken and self.quicken and self.amount('hydro') > EPSILON:
            # Newly formed Quicken itself reacts with Hydro after the original
            # application. Dendro on EC can therefore create two cores.
            sources = self.sources('quicken') | self.sources('hydro') | {owner}
            used = self.consume('hydro', self.amount('quicken') * 2)
            self.consume('quicken', used / 2)
            events.append(Occurrence(variant(R.BLOOM, 'dendro', enabled), 'dendro', used, sources))
        return events

    def frozen_end(self):
        if self.frozen <= 0:
            return self.frame
        delta = 2.5 / 3600 / 25
        b = self.decay + delta / 2
        return self.frame + math.ceil((-b + math.sqrt(b * b + 2 * delta * self.frozen)) / delta)

    def snapshot(self):
        return dict(auras={k: dict(v) for k, v in self.values.items()}, frozen_units=self.frozen,
                    quicken=dict(self.quicken) if self.quicken else None, burning_units=self.burning,
                    burning_fuel=self.burning_fuel,
                    contributors={k: sorted(v) for k, v in self.contributors.items()},
                    source_units={k: {str(s): u for s, u in ledger.items()} for k, ledger in self.source_units.items()},
                    frozen_source_units={str(s): u for s, u in self.frozen_source_units.items()})
