"""Hydro/Cryo and frozen gauges, in U.

The freeze decay equation uses 25 durability per 1U. Frozen
ramps by 2.5 durability/s² and recovers by twice that rate when inactive.
No spatial, poise or partial freeze resistance is modeled.
"""
import math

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
        other='cryo' if element=='hydro' else 'hydro'
        aura=self.values.get(other)
        reacted=False
        if aura and aura['units']>0:
            consumed=min(aura['units'],units)
            aura['units']-=consumed;units-=consumed;reacted=True
            if not immune:self.frozen=max(self.frozen,2*consumed)
            if aura['units']<=1e-9:self.values.pop(other)
        if units>1e-9:
            amount=.8*units
            previous=self.values.get(element)
            if previous is None or amount>=previous['units']:
                duration=150*units+420
                decay=previous['decay'] if previous else amount/duration
                self.values[element]={'units':amount,'decay':decay,'expires':self.frame+math.ceil(amount/decay)}
        return reacted

    def frozen_end(self):
        if self.frozen<=0:return self.frame
        # n*decay + delta*n*(n+1)/2 reaches the current frozen gauge.
        delta=2.5/3600/25
        b=self.decay+delta/2
        n=math.ceil((-b+math.sqrt(b*b+2*delta*self.frozen))/delta)
        return self.frame+n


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

    def hit(self,execution,skill):
        b = self.battle
        element=skill.element.name.lower()
        if element in ('none','physical'):
            if execution.timing.blunt or skill.damage_type=='plunge':self.shatter(execution)
            return
        if element not in ('hydro','cryo'):
            raise ValueError(f'Automatic reaction adapter does not support {element}; use supported Hydro/Cryo actions')
        owner=execution.actor; timing=execution.timing
        group=timing.icd_group or ('normal' if skill.damage_type=='normal' else getattr(execution.action,'key',skill.name))
        identity=(owner,group)
        last,count=self.icd.get(identity,(-10000,0))
        interval=timing.icd_frames if timing.icd_frames is not None else 150
        hits=timing.icd_hits or 3
        if b.frame-last<interval and count%hits!=0:
            self.icd[identity]=(last,count+1);return
        self.icd[identity]=(b.frame,1)
        units=1 if timing.aura_units is None else timing.aura_units
        if not units:return
        if execution.timing.blunt or skill.damage_type=='plunge': self.shatter(execution)
        self.gauge.advance(b.frame)
        if self.gauge.apply(element,units,b.config.freeze_immune):
            from gi_simulator.models.events import ReactionEvent
            from gi_simulator.models.enums import Reaction
            b.external(ReactionEvent(source_id=owner,reaction=Reaction.FREEZE,elements=['hydro','cryo']),assumed=False)
            b.log('reaction',owner,reaction='freeze',immune=b.config.freeze_immune,frozen_until=self.frozen_until)
            b.assume('Hydro/Cryo attachment and frozen decay: single aura aggregate, no poise damage.')
        b.log('aura',owner,element=element,auras={k:dict(v) for k,v in self.gauge.values.items()},frozen_units=self.gauge.frozen)

    def shatter(self,execution):
        b = self.battle
        if self.gauge.frozen<=0:return
        self.gauge.frozen=0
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
