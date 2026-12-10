"""Battle JSON is in constructor input units, unlike legacy numeric result dumps."""
from pydantic import BaseModel
from gi_simulator.models.skill import Skill
from gi_simulator.models.enemy import Enemy
from gi_simulator.models.buffs import Buff

PERCENT_BUFFS = {'attack_percent','energy_recharge','shield_strength','hp_percent','defense_percent',
    'crit_rate','crit_damage','damage_bonus','all_elemental_damage_bonus','resistance_shred',
    'defense_shred','defense_ignore','reaction_bonus','healing_bonus','incoming_healing_bonus'}
ELEMENT_BUFFS = {'elemental_damage_bonus','elemental_resistance_shred','elemental_crit_damage'}

def input_units(original, serialized, root=False):
    if isinstance(original,BaseModel):
        from gi_simulator.models.reactions import ReactionModifier
        from enka.models.gi import Character
        if isinstance(original,Character):
            return dict(id=original.id,level=original.level,ascension=original.ascension,
                        stats={str(int(k)):v.value for k,v in original.stats.items()})
        output=dict(serialized)
        for key in type(original).model_fields:
            if key in output: output[key]=input_units(getattr(original,key),output[key])
        from gi_simulator.models.actions import PartyMember
        if isinstance(original,PartyMember) and original.constellation is None:
            from gi_simulator.models.constellations import constellation_level
            output['constellation']=constellation_level(original.character,None)
        if isinstance(original,Skill): output['multiplier']=original.multiplier*100
        elif isinstance(original,Enemy):
            output['resistance']=original.resistance*100
            output['element_resistance']={e.value:v*100 for e,v in original.element_resistance.items()}
        elif isinstance(original,Buff):
            for key in PERCENT_BUFFS: output[key]=getattr(original,key)*100
            for key in ELEMENT_BUFFS:
                output[key]={e.value:v*100 for e,v in getattr(original,key).items()}
        elif isinstance(original, ReactionModifier):
            for key in ('damage_bonus', 'base_damage_bonus', 'crit_rate', 'crit_damage', 'elevation'):
                output[key] = getattr(original, key) * 100
            for key in ('fixed_crit_rate', 'fixed_crit_damage'):
                if getattr(original, key) is not None:
                    output[key] = getattr(original, key) * 100
        return output
    if isinstance(original,list):return [input_units(a,b) for a,b in zip(original,serialized)]
    if isinstance(original,dict):
        return {str(k) if str(k) in serialized else k:input_units(v,serialized.get(str(k),serialized.get(k))) for k,v in original.items()}
    return serialized
