"""Run real character/equipment rules and inspect their ordered explanations."""
from gi_simulator import (
    ActionRequest, PartyMember, TraceCollector, apply_action_result,
    calculate_action, list_mechanisms, load_character, load_weapon,
)
from gi_simulator.skills.escoffier import actions as escoffier


def main():
    collector = TraceCollector('full')
    request = ActionRequest(
        action=escoffier.cast_burst(),
        party=[PartyMember(character=load_character('escoffier'),
                           weapon=load_weapon('香韵奏者', level=90, ascension=6)),
               PartyMember(character=load_character('kaeya'))],
    )
    result = calculate_action(request, explanation=collector)
    carried = apply_action_result(request, result, explanation=collector)
    carried.action = escoffier.cast_skill_tick()
    calculate_action(carried, explanation=collector)
    print(collector.format())
    print('\n爱可菲机制目录：')
    for rule in list_mechanisms('character:escoffier'):
        print(f'{rule.id}: {rule.condition} → {rule.effect}')
    print('\n实际参与数值结算的增益：', len(collector.select(kind='buff_used')))
    print('未执行的待续动作：', len(collector.select(kind='followup_pending')))


if __name__ == '__main__':
    main()
