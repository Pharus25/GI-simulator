"""Golden Troupe: manual stats, generated rolls, and optional Enka import."""
import argparse
import asyncio

from gi_simulator import (
    ArtifactBuild, Buff, SimulationRequest, artifacts_from_enka, artifacts_from_rolls,
    artifacts_from_stats, calculate_damage, fetch_enka_characters, load_character,
)
from gi_simulator.skills import escoffier

MAINS = {'sands': 'attack_percent', 'goblet': 'cryo_damage_bonus', 'circlet': 'crit_damage'}


async def import_showcase(uid: str, character_id: int) -> ArtifactBuild:
    characters = await fetch_enka_characters(uid)
    for character in characters:
        print(character.id, character.name)
    donor = next((character for character in characters if character.id == character_id), None)
    if donor is None:
        raise ValueError(f'Character {character_id} is not publicly displayed by UID {uid}')
    # Keep actual equipment stats; explicitly select the supported sample set.
    return artifacts_from_enka(donor, sets={'goldentroupe': 4})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uid', help='Enka UID; omit for offline examples')
    parser.add_argument('--character-id', type=int, help='Donor character ID in the showcase')
    args = parser.parse_args()
    if (args.uid is None) != (args.character_id is None):
        parser.error('--uid and --character-id must be provided together')

    manual = artifacts_from_stats(
        main_stats=MAINS,
        substats={'attack_percent': 49.55, 'crit_rate': 33.05, 'crit_damage': 66.05},
        sets={'goldentroupe': 4},
    )
    automatic = artifacts_from_rolls(
        main_stats=MAINS, effective_stats=['attack_percent', 'crit_rate', 'crit_damage'],
        total_rolls=30, sets={'goldentroupe': 4},
    )
    configurations = [('手动词条', manual), ('自动30条', automatic)]
    if args.uid is not None:
        configurations.append(('Enka导入', asyncio.run(import_showcase(args.uid, args.character_id))))

    character = load_character('escoffier')
    for label, build in configurations:
        restored = ArtifactBuild.model_validate_json(build.model_dump_json())
        result = calculate_damage(SimulationRequest(
            character=character, artifacts=restored, skill=escoffier.skill_tick(),
        ))
        print(label, restored.substats)
        print(result.to_display_json())

    background = calculate_damage(SimulationRequest(
        character=character, artifacts=automatic, skill=escoffier.skill_tick(),
        buffs=[Buff(name='剧团后台额外增伤', damage_bonus=25, damage_types=['skill'])],
    ))
    print('后台条件生效时：', background.expected)
    print(automatic.to_display_json())


if __name__ == '__main__':
    main()
