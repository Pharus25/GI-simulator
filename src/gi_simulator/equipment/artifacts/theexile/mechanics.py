"""流放者：施放元素爆发后为其他队伍角色持续回能；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import EnergyEvent
from .definition import ENERGY

NAME = '流放者·回能'


def tick_effects(request, source_id):
    """一次回能：除装备者外每名队伍角色恢复 2 点元素能量（显式接口由调用方每 2 秒结算，共 3 次）。"""
    return ActionEffects(energy_events=[
        EnergyEvent(kind='direct_energy', source_id=source_id, target_id=member.character.id, amount=ENERGY, reason=NAME)
        for member in request.party if member.character.id != source_id])
