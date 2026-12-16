"""守护之心：按队伍中的元素类型提高装备者的元素抗性；二件套由 ARTIFACT_RULES 收集。gcsim 未实现四件套。"""
from ...types import EquipmentEffect
from ...explanation import observe
from .definition import SOURCE, RESISTANCE


def party_resistance(context, request):
    elements = {member.character.element.name.lower() for member in request.party}
    element = request.incoming_element
    if element not in elements:
        observe(SOURCE, 'party_resistance', owner_id=context.character.id, reason='element_not_in_party')
    return {element: RESISTANCE for element in elements}


class DefendersWill(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套抗性。"""

    def resistance_bonus(self, context, request):
        return party_resistance(context, request)
