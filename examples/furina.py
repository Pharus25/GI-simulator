"""Explicit Furina -> Salon -> Escoffier healing sequence, no automatic clock."""

from gi_simulator import (
    ActionRequest,
    PartyMember,
    load_character,
    load_weapon,
    initialize_health,
    calculate_action,
    apply_action_result,
    FurinaTriggers,
    SplendorTriggers,
    EquipmentState,
    artifacts_from_stats,
    get_character_state,
    TraceCollector,
)
from gi_simulator.skills.furina import actions as furina
from gi_simulator.skills.escoffier import actions as escoffier


def main():
    artifacts = artifacts_from_stats(
        main_stats=dict(sands="hp_percent", goblet="hydro_damage_bonus", circlet="crit_rate"),
        substats={},
        sets={"goldentroupe": 4},
    )
    request = initialize_health(
        ActionRequest(
            action=furina.cast_burst(),
            party=[
                PartyMember(
                    character=load_character("furina"),
                    constellation=6,
                    weapon=load_weapon("静水流涌之辉"),
                    artifacts=artifacts,
                ),
                PartyMember(character=load_character("escoffier")),
                PartyMember(character=load_character("skirk")),
                PartyMember(character=load_character("kaeya")),
            ],
            equipment_states={'furina': EquipmentState(energy=0)},
        )
    )
    names = TraceCollector(context=request)
    for action, caster in [
        (furina.cast_burst(), 0),
        (furina.cast_skill(), 0),
        (furina.cast_usher(), 0),
        (escoffier.cast_burst(), 1),
        (furina.cast_crabaletta(), 0),
    ]:
        # Each row explicitly represents an eligible new trigger window.
        request = request.model_copy(deep=True, update=dict(action=action, caster_index=caster, active_index=1, character_inputs={'furina': FurinaTriggers(c4_ready=True)}, equipment_inputs={'furina': {'weapon:splendoroftranquilwaters': SplendorTriggers(self_ready=True, teammate_ready=True)}}))
        result = calculate_action(request)
        request = apply_action_result(request, result)
        print(
            action.key,
            "气氛值",
            round(get_character_state(request, 'furina').fanfare, 2),
            "期望伤害",
            [round(d.expected, 2) for d in result.damages],
        )
        for event in result.health_events:
            print(
                " ",
                names.name(event.target_id),
                event.reason,
                "有效变化",
                round(event.effective, 2),
                "溢出",
                round(event.overflow, 2),
            )


if __name__ == "__main__":
    main()
