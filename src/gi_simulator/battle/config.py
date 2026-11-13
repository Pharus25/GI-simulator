"""Load user-authored action sequences and independent party/run configuration."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Annotated

from pydantic import Field, model_validator

from gi_simulator.catalog.references import CharacterId
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import character_registration
from gi_simulator.models.actions import PartyMember
from gi_simulator.models.base import StrictModel
from gi_simulator.models.enemy import Enemy
from gi_simulator.models.health import HealthState
from gi_simulator.models.registered import CharacterStates
from .models import ActionCommand, BattleRequest, BattleResult, Rotation, Swap, Wait
from .runtime import simulate_battle
from .timing import FPS


TalentLevel = Annotated[int, Field(ge=1, le=15, strict=True)]


class Talents(StrictModel):
    normal: TalentLevel = 10
    skill: TalentLevel = 10
    burst: TalentLevel = 10


class TeamMember(PartyMember):
    talents: Talents = Field(default_factory=Talents)

    @model_validator(mode='before')
    @classmethod
    def load_member(cls, data):
        return BattleRequest.load_named_members({'party': [data]})['party'][0]


class TeamConfig(StrictModel):
    party: list[TeamMember] = Field(min_length=1, max_length=4)
    active_index: int = Field(default=0, ge=0, strict=True)
    enemy: Enemy = Field(default_factory=Enemy)
    freeze_immune: bool = False
    attack_speed: dict[CharacterId, Annotated[float, Field(ge=0, le=.6, allow_inf_nan=False)]] = Field(default_factory=dict)
    health_states: dict[CharacterId, HealthState] = Field(default_factory=dict)
    character_states: CharacterStates = Field(default_factory=dict)
    equipment_states: dict[CharacterId, EquipmentState] = Field(default_factory=dict)


class ActionGroup(StrictModel):
    actor: CharacterId
    actions: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)


class SequenceWait(StrictModel):
    wait_seconds: float = Field(ge=0, allow_inf_nan=False)


class SequenceRepeat(StrictModel):
    repeat: int = Field(ge=1, le=10000, strict=True)
    steps: list[SequenceStep] = Field(min_length=1)


SequenceStep = ActionGroup | SequenceWait | SequenceRepeat
SequenceRepeat.model_rebuild()


class SequenceRotation(StrictModel):
    name: str = ''
    repeat: int = Field(default=1, ge=1, le=10000, strict=True)
    steps: list[SequenceStep] = Field(min_length=1)


class SequenceConfig(StrictModel):
    rotations: list[SequenceRotation] = Field(min_length=1)


class RunConfig(StrictModel):
    team: Path
    sequence: Path
    output: Path | None = None
    csv: Path | None = None
    seed: int = Field(default=0, strict=True)
    detailed_log: bool = True
    validate_only: bool = False
    max_frames: int = Field(default=216000, gt=0, strict=True)
    max_events: int = Field(default=200000, gt=0, strict=True)


def _read_config(path, model):
    try:
        return model.model_validate_json(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ValueError(f'{path}: {error}') from error


def _read_run(path):
    path = Path(path).resolve()
    settings = _read_config(path, RunConfig)
    for field in ('team', 'sequence', 'output', 'csv'):
        value = getattr(settings, field)
        if value is not None:
            setattr(settings, field, (path.parent / value).resolve())
    outputs = [value for value in (settings.output, settings.csv) if value is not None]
    if len(set(outputs)) != len(outputs) or set(outputs) & {path, settings.team, settings.sequence}:
        raise ValueError(f'{path}: output paths must be distinct from each other and input files')
    return settings


def _talent_category(action):
    if action in ('skill', 'skill_hold'):
        return 'skill'
    if action in ('burst', 'burst_ruin', 'burst_extinction'):
        return 'burst'
    normal_actions = {'normal', 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge',
                      'flash_charged_attack', 'flash_plunge_collision', 'flash_low_plunge', 'flash_high_plunge',
                      'dash', 'jump'}
    normal_actions.update(f'{prefix}normal_attack_{index}' for prefix in ('', 'flash_') for index in range(1, 7))
    if action in normal_actions:
        return 'normal'
    raise ValueError(f'Unsupported action: {action}')


def _compile(settings):
    team = _read_config(settings.team, TeamConfig)
    sequence = _read_config(settings.sequence, SequenceConfig)
    # Pass model instances through so percentage inputs are converted only once.
    team_values = {name: getattr(team, name) for name in TeamConfig.model_fields if name != 'party'}
    party = [PartyMember(**{name: getattr(member, name) for name in PartyMember.model_fields})
             for member in team.party]
    request = BattleRequest(party=party, rotations=[Rotation(steps=[Wait(frames=0)])],
                            seed=settings.seed, detailed_log=settings.detailed_log,
                            max_frames=settings.max_frames, max_events=settings.max_events, **team_values)
    talents = {member.character.id: member.talents for member in team.party}
    active = party[request.active_index].character.id
    rotations = []
    paths = {}
    instruction_count = 0

    def append(command, source, commands):
        nonlocal instruction_count
        instruction_count += 1
        if instruction_count > settings.max_events:
            raise ValueError(f'{source}: expanded sequence exceeds max_events')
        paths[f'rotations/{len(rotations)}[0]/{len(commands)}'] = source
        commands.append(command)

    def walk(steps, source, commands):
        nonlocal active
        for index, step in enumerate(steps):
            location = f'{source}/steps/{index}'
            if isinstance(step, SequenceRepeat):
                for repetition in range(step.repeat):
                    walk(step.steps, f'{location}/repeat[{repetition}]', commands)
            elif isinstance(step, SequenceWait):
                frames = step.wait_seconds * FPS
                if not math.isfinite(frames) or frames > settings.max_frames:
                    raise ValueError(f'{location}: wait exceeds max_frames')
                append(Wait(frames=math.ceil(frames)), location, commands)
            else:
                if step.actor not in talents:
                    raise ValueError(f'{location}: actor {step.actor} does not belong to party')
                for action_index, action in enumerate(step.actions):
                    action_path = f'{location}/actions/{action_index}'
                    try:
                        character_registration(step.actor)
                        category = _talent_category(action)
                    except ValueError as error:
                        raise ValueError(f'{action_path}: {error}') from error
                    if step.actor != active:
                        append(Swap(actor=step.actor), action_path, commands)
                        active = step.actor
                    append(ActionCommand(actor=step.actor, action=action,
                                         level=getattr(talents[step.actor], category)), action_path, commands)

    for index, rotation in enumerate(sequence.rotations):
        for repetition in range(rotation.repeat):
            location = f'{settings.sequence}#/rotations/{index}/repeat[{repetition}]'
            instruction_count += 2  # Round begin/end markers also count toward the expansion limit.
            paths[f'rotations/{len(rotations)}[0]'] = location
            commands = []
            walk(rotation.steps, location, commands)
            rotations.append(Rotation(name=rotation.name, steps=commands))
    request.rotations = rotations
    request.source_paths = paths
    return request


def load_battle_config(path: str | Path) -> BattleRequest:
    """Resolve run/team/sequence files and compile actions with automatic swaps."""
    return _compile(_read_run(path))


def run_battle_config(path: str | Path) -> BattleResult:
    """Run once; validation mode returns the dry-run result without writing outputs."""
    settings = _read_run(path)
    result = simulate_battle(_compile(settings))
    if settings.validate_only:
        print(f'valid={result.completed}')
    else:
        outputs = ((settings.output, result.model_dump_json(indent=2) + '\n', 'utf-8'),
                   (settings.csv, result.to_csv(), 'utf-8-sig'))
        for destination, content, encoding in outputs:
            if destination is not None:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(content, encoding=encoding)
        print(f'completed={result.completed} damage={result.total_damage:.2f} DPS={result.dps:.2f}')
    if not result.completed:
        print(f'{result.error_path}: {result.error}')
    return result
