"""Load user-authored action sequences and independent party/run configuration."""
import math
import re
from pathlib import Path

from gi_simulator.extensions.registry import character_registration
from gi_simulator.models.actions import PartyMember
from gi_simulator.models.battle import ActionCommand, BattleRequest, BattleResult, PickUpCrystallize, Rotation, Swap, Wait
from gi_simulator.models.battle_config import (
    RunConfig, TeamConfig, SequenceConfig, SequencePickUp, SequenceRepeat, SequenceWait,
)
from .hooks import load_adapter
from .runtime import simulate_battle
from .timing import load_battle_timings, PLAIN_WALK, split_action


def _read_config(path, model):
    try:
        return model.model_validate_json(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise ValueError(f'{path}: {error}') from error


def _read_run(path):
    path = Path(path).resolve()
    settings = _read_config(path, RunConfig)
    for field in ('team', 'sequence', 'output', 'text'):
        value = getattr(settings, field)
        if value is not None:
            setattr(settings, field, (path.parent / value).resolve())
    outputs = [value for value in (settings.output, settings.text) if value is not None]
    if len(set(outputs)) != len(outputs) or set(outputs) & {path, settings.team, settings.sequence}:
        raise ValueError(f'{path}: output paths must be distinct from each other and input files')
    return settings


_NORMAL_ACTIONS = frozenset({'normal', 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge',
                             'dash', 'jump'})
_NORMAL_ATTACK = re.compile(r'normal_attack_[1-9]\d*')


def _talent_category(action, adapter=None):
    """Talent whose level applies to a user-facing action; adapters declare character-specific names."""
    action, _ = split_action(action)
    if adapter is not None and action in adapter.talent_categories:
        return adapter.talent_categories[action]
    if action in ('skill', 'skill_hold'):
        return 'skill'
    if action == 'burst':
        return 'burst'
    if action in _NORMAL_ACTIONS or _NORMAL_ATTACK.fullmatch(action) or PLAIN_WALK.fullmatch(action):
        return 'normal'
    raise ValueError(f'Unsupported action: {action}')


def _compile(settings):
    team = _read_config(settings.team, TeamConfig)
    sequence = _read_config(settings.sequence, SequenceConfig)
    return compile_battle(team, sequence, settings, source=settings.sequence)


def compile_battle(team: TeamConfig, sequence: SequenceConfig, settings: RunConfig, *, source='sequence') -> BattleRequest:
    """Compile validated team/sequence models; ``source`` prefixes error paths (a file path or a label)."""
    fps = load_battle_timings().fps
    # Pass model instances through so percentage inputs are converted only once.
    team_values = {name: getattr(team, name) for name in TeamConfig.model_fields if name != 'party'}
    party = [PartyMember(**{name: getattr(member, name) for name in PartyMember.model_fields})
             for member in team.party]
    request = BattleRequest(party=party, rotations=[Rotation(steps=[Wait(frames=0)])],
                            seed=settings.seed, damage_mode=settings.damage_mode,
                            ignore_burst_energy=settings.ignore_burst_energy, detailed_log=settings.detailed_log, log_mode=settings.log_mode,
                            max_frames=settings.max_frames, max_events=settings.max_events,
                            gcsim_frame_order=settings.gcsim_frame_order, gcsim_wait=settings.gcsim_wait,
                            **team_values)
    talents = {member.character.id: member.talents for member in team.party}
    active = party[request.active_index].character.id
    rotations = []
    paths = {}
    instruction_count = 0
    adapters = {}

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
                frames = step.wait_seconds * fps
                if not math.isfinite(frames) or frames > settings.max_frames:
                    raise ValueError(f'{location}: wait exceeds max_frames')
                append(Wait(frames=math.ceil(frames)), location, commands)
            elif isinstance(step, SequencePickUp):
                append(PickUpCrystallize(element=step.pick_up_crystallize), location, commands)
            else:
                if step.actor not in talents:
                    raise ValueError(f'{location}: actor {step.actor} does not belong to party')
                for action_index, action in enumerate(step.actions):
                    action_path = f'{location}/actions/{action_index}'
                    try:
                        if step.actor not in adapters:
                            adapters[step.actor] = load_adapter(character_registration(step.actor))
                        category = _talent_category(action, adapters[step.actor])
                    except ValueError as error:
                        raise ValueError(f'{action_path}: {error}') from error
                    if step.actor != active:
                        append(Swap(actor=step.actor), action_path, commands)
                        active = step.actor
                    append(ActionCommand(actor=step.actor, action=action,
                                         level=getattr(talents[step.actor], category)), action_path, commands)

    for index, rotation in enumerate(sequence.rotations):
        for repetition in range(rotation.repeat):
            location = f'{source}#/rotations/{index}/repeat[{repetition}]'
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
                   (settings.text, result.format_attacks() + '\n' if settings.text is not None else '', 'utf-8'))
        for destination, content, encoding in outputs:
            if destination is not None:
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_text(content, encoding=encoding)
        print(result.format_panels())
        mode = ' (expected)' if result.damage_mode == 'expected' else ''
        print(f'completed={result.completed} damage={result.total_damage:.2f}{mode} DPS={result.dps:.2f}')
    if not result.completed:
        print(f'{result.error_path}: {result.error}')
    return result
