"""Pyro/Hydro/Cryo and frozen gauges, in U.

The freeze decay equation uses 25 durability per 1U. Frozen
ramps by 2.5 durability/s² and recovers by twice that rate when inactive.
No spatial, poise or partial freeze resistance is modeled.
"""
import math
from copy import deepcopy
from dataclasses import dataclass

from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from .timing import merge_timings

# (trigger, aura) -> (reaction, aura consumption per input U).
# Gauge consumption is independent of the damage multipliers in engine.reactions.
# https://library.keqingmains.com/combat-mechanics/elemental-effects/elemental-gauge-theory
REACTION_RULES = {
    ('pyro', 'hydro'): (Reaction.VAPORIZE, .5),
    ('hydro', 'pyro'): (Reaction.VAPORIZE, 2.),
    ('pyro', 'cryo'): (Reaction.MELT, 2.),
    ('cryo', 'pyro'): (Reaction.MELT, .5),
    ('hydro', 'cryo'): (Reaction.FREEZE, 1.),
    ('cryo', 'hydro'): (Reaction.FREEZE, 1.),
}

class Aura:
    def __init__(self):
        self.frame=0; self.values={}; self.frozen=0.; self.decay=10/60/25

    def advance(self,frame):
        elapsed=frame-self.frame
        for element,value in list(self.values.items()):
            value['units']=max(0,value['units']-elapsed*value['decay'])
            if value['units']<=1e-9: del self.values[element]
        for _ in range(elapsed):
            if self.frozen>0:
                self.decay+=2.5/3600/25
                self.frozen=max(0,self.frozen-self.decay)
            else:self.decay=max(10/60/25,self.decay-5/3600/25)
        self.frame=frame

    def apply(self,element,units,immune):
        """Apply to this gauge and return reaction, consumed element and amount."""
        reaction,other,consumed=None,None,0.
        for aura_element,aura in list(self.values.items()):
            rule=REACTION_RULES.get((element,aura_element))
            if rule is None or aura['units']<=1e-9:continue
            reaction,factor=rule;other=aura_element
            consumed=min(aura['units'],units*factor)
            aura['units']-=consumed
            if aura['units']<=1e-9:self.values.pop(other)
            else:aura['expires']=self.frame+math.ceil(aura['units']/aura['decay'])
            # Amplifying triggers only consume aura, never leave excess trigger aura.
            if reaction != Reaction.FREEZE:return reaction,other,consumed
            units-=consumed
            if not immune:self.frozen=max(self.frozen,2*consumed)
            break
        if units>1e-9:
            amount=.8*units
            previous=self.values.get(element)
            if previous is None or amount>=previous['units']:
                duration=150*units+420
                decay=previous['decay'] if previous else amount/duration
                if element=='pyro' and (previous is None or amount>previous['units']):
                    decay=amount/duration
                self.values[element]={'units':amount,'decay':decay,'expires':self.frame+math.ceil(amount/decay)}
        return reaction,other,consumed

    def frozen_end(self):
        if self.frozen<=0:return self.frame
        # n*decay + delta*n*(n+1)/2 reaches the current frozen gauge.
        delta=2.5/3600/25
        b=self.decay+delta/2
        n=math.ceil((-b+math.sqrt(b*b+2*delta*self.frozen))/delta)
        return self.frame+n


@dataclass
class ReactionResolution:
    """Uncommitted per-hit state; preparation never mutates the live battle."""
    hit: int
    element: str
    units: float
    gauge: Aura | None = None
    reaction: Reaction | None = None
    aura_element: str | None = None
    consumed: float = 0.
    icd_identity: tuple[int, str] | None = None
    icd_update: tuple[int, int] | None = None
    shatter: bool = False


class ElementalSystem:
    """Coordinate attachment ICD and reactions over the existing gauge model."""
    def __init__(self, battle):
        self.battle = battle
        self.gauge = Aura()
        self.icd = {}

    def advance(self, frame):
        self.gauge.advance(frame)

    @property
    def values(self): return self.gauge.values

    @property
    def frozen_until(self):
        return self.gauge.frozen_end() if self.gauge.frozen else 0

    def check_icd(self,execution,skill,config):
        """Return eligibility and the proposed counter update without committing it."""
        group=config.icd_group or ('normal' if skill.damage_type=='normal' else getattr(execution.action,'key',skill.name))
        identity=(execution.actor,group)
        last,count=self.icd.get(identity,(-10000,0))
        interval=config.icd_frames if config.icd_frames is not None else 150
        hits=config.icd_hits or 3
        if self.battle.frame-last<interval and count%hits!=0:
            return False,identity,(last,count+1)
        return True,identity,(self.battle.frame,1)

    def prepare(self,execution,index,skill):
        """Resolve the final hit element on a copy, before calculating damage."""
        config=execution.timing
        override=config.hit_applications.get(index)
        if override is not None:
            config,_=merge_timings(('action',config),('hit',override))
        element=skill.element.name.lower()
        units=1 if config.aura_units is None else config.aura_units
        result=ReactionResolution(index,element,units)
        physical=element in ('none','physical')
        if not physical:
            if not units:return result
            if element not in ('pyro','hydro','cryo'):
                raise ValueError(f'Automatic reaction adapter does not support {element}; use supported Pyro/Hydro/Cryo actions')
            allowed,result.icd_identity,result.icd_update=self.check_icd(execution,skill,config)
            if not allowed:return result
            if element=='pyro' and self.gauge.frozen>0:
                raise ValueError('Automatic Pyro application to a frozen target is not supported')
        result.shatter=bool((config.blunt or skill.damage_type=='plunge') and self.gauge.frozen>0)
        if physical and not result.shatter:return result
        result.gauge=deepcopy(self.gauge)
        result.gauge.advance(self.battle.frame)
        if result.shatter:result.gauge.frozen=0
        if not physical:
            result.reaction,result.aura_element,result.consumed=result.gauge.apply(
                element,units,self.battle.config.freeze_immune)
        return result

    def commit(self,execution,result,reaction_multiplier):
        """Publish prepared state and notifications after all atomic hit hooks."""
        b=self.battle;owner=execution.actor
        if result.icd_identity is not None:
            self.icd[result.icd_identity]=result.icd_update
        if result.gauge is None:return
        self.gauge=result.gauge
        if result.shatter:self.shatter(execution)
        details=dict(hit=result.hit,element=result.element,aura_units=result.units,
                     consumed=result.consumed,aura_element=result.aura_element,
                     reaction_multiplier=reaction_multiplier)
        if result.reaction is not None:
            b.external(ReactionEvent(source_id=owner,reaction=result.reaction,
                elements=[result.element,result.aura_element]),assumed=False)
            extra={}
            if result.reaction==Reaction.FREEZE:
                extra=dict(immune=b.config.freeze_immune,frozen_until=self.frozen_until)
                b.assume('Hydro/Cryo attachment and frozen decay: single aura aggregate, no poise damage.')
            b.log('reaction',owner,reaction=result.reaction.value,**details,**extra)
        if result.element not in ('none','physical'):
            b.log('aura',owner,**details,auras={k:dict(v) for k,v in self.gauge.values.items()},frozen_units=self.gauge.frozen)

    def shatter(self,execution):
        """Deal shatter damage after commit has removed the prepared frozen gauge."""
        b = self.battle
        if not b.ready(0,'shatter'):return
        b.gate(0,'shatter',12)
        from gi_simulator.engine.reactions import shatter_base_damage
        from gi_simulator.engine.member_stats import resolve_member_stats
        from gi_simulator.engine.effects import active_buffs
        from gi_simulator.engine.damage import _resistance_multiplier
        from enka.enums.gi import Element
        member=b.world.party[b.ids.index(execution.actor)]
        mastery=resolve_member_stats(b.world,b.ids.index(execution.actor))['elemental_mastery']
        shred=sum(b.resistance_shred+b.elemental_resistance_shred.get(Element.NONE,0) for b in active_buffs(b.world.enemy_buffs))
        amount=shatter_base_damage(member.character.level,mastery)*_resistance_multiplier(b.world.enemy.resistance-shred)
        b.add_damage(execution.actor,'shatter',amount,critical=False,expected=amount,cast_frame=execution.start)
        b.log('reaction',execution.actor,reaction='shatter')
