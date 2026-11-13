"""Hydro/Cryo and frozen gauges, in U, following local gcsim reactable rules.

The freeze decay equation in gcsim uses 25 durability per 1U. Frozen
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
