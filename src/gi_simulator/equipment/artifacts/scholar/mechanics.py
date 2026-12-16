"""学士：在场获得元素微粒或晶球时为队伍中的弓和法器角色回能；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.data.upstream import read_character_weapon_type
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import EnergyEvent
from .definition import ENERGY, WEAPON_TYPES

NAME = '学士·回能'


def energy_effects(request, source_id):
    """一次触发：队伍中每名弓、法器角色恢复 3 点元素能量。"""
    return ActionEffects(energy_events=[
        EnergyEvent(kind='direct_energy', source_id=source_id, target_id=member.character.id, amount=ENERGY, reason=NAME)
        for member in request.party
        if read_character_weapon_type(member.character.id, name=member.character.name) in WEAPON_TYPES])
