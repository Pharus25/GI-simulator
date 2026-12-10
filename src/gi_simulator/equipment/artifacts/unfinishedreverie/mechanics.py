"""未竟的遐思：四件套按层数增伤；二件套由 ARTIFACT_RULES 收集。层数的按帧变化见 battle.py。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, STACK_BONUS


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        observe(SOURCE, 'bonus', owner_id=context.character.id, reason='no_stacks')
        return []
    return [collected(Buff(name=f'未竟的遐思·{stacks}层', damage_bonus=STACK_BONUS * stacks), SOURCE, 'bonus',
                      owner_id=context.character.id)]


class Unfinishedreverie(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套增伤。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)
