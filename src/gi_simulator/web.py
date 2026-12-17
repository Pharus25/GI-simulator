"""Entry points for the browser frontend (web/), called through Pyodide.

Every function takes and returns JSON strings, so the JavaScript side never handles Python objects.
Configuration errors come back as ``{"ok": false, "error": ...}`` instead of exceptions.
"""
import json
from functools import lru_cache

from pydantic import ValidationError

from gi_simulator.battle.config import compile_battle
from gi_simulator.battle.hooks import load_adapter
from gi_simulator.battle.runtime import Battle, simulate_battle
from gi_simulator.battle.timing import load_battle_timings
from gi_simulator.catalog.travelers import PROTAGONIST_IDS
from gi_simulator.data.artifacts import SUBSTAT_AVERAGES
from gi_simulator.data.paths import genshindb_directory
from gi_simulator.data.upstream import read_character_data
from gi_simulator.engine.action_log import ELEMENT_LABELS, REACTION_LABELS, format_buff_usage
from gi_simulator.extensions.registry import characters, equipment
from gi_simulator.models.artifacts import MAIN_STATS, SUBSTATS, TOTAL_STATS
from gi_simulator.models.battle_config import RunConfig, SequenceConfig, TeamConfig
from gi_simulator.skills.plunge import PARAM as COLLISION_PARAM, collision_key
from gi_simulator.web_actions import AUTO, MANUAL, action_names

ELEMENTS = {'Fire': 'pyro', 'Water': 'hydro', 'Wind': 'anemo', 'Electric': 'electro',
            'Grass': 'dendro', 'Ice': 'cryo', 'Rock': 'geo'}
WEAPON_TYPES = {'WEAPON_SWORD_ONE_HAND': 'sword', 'WEAPON_CLAYMORE': 'claymore', 'WEAPON_POLE': 'polearm',
                'WEAPON_BOW': 'bow', 'WEAPON_CATALYST': 'catalyst'}
# Actions every character accepts; the block editor offers these first.
COMMON_ACTIONS = ('skill', 'burst', 'normal', 'charged_attack', 'dash', 'jump')
# Accepted only when the character's timings.json defines them. The plunge collision is not an action of its own:
# plunges whose character has a ``plunge_collision`` timing accept ``collision`` (``low_plunge[collision=1]``).
OPTIONAL_ACTIONS = ('skill_hold', 'low_plunge', 'high_plunge')
RUN_OPTIONS = ('seed', 'damage_mode', 'ignore_burst_energy', 'max_frames', 'max_events')
# Engine reasons for energy changes that are codes rather than in-game names.
ENERGY_REASONS = {'particle_pickup': '拾取元素微粒', 'burst_cost': '施放元素爆发',
                  'normal_attack_energy': '普攻回能', 'a1': '固有天赋', 'kachina.c1': '1 命'}


def _ok(**payload):
    return json.dumps({'ok': True, **payload}, ensure_ascii=False)


def _fail(error):
    if isinstance(error, ValidationError):
        message = '；'.join(f"{'/'.join(map(str, item['loc']))}: {item['msg']}" for item in error.errors())
    else:
        message = str(error)
    return json.dumps({'ok': False, 'error': message}, ensure_ascii=False)


def _set_name(key):
    path = genshindb_directory() / 'ChineseSimplified' / 'artifacts' / f'{key}.json'
    try:
        return json.loads(path.read_text(encoding='utf-8'))['name']
    except (OSError, KeyError, ValueError):
        return key


@lru_cache(maxsize=1)
def _catalog():
    data = read_character_data()['characters']
    timings = load_battle_timings().actions
    roster = []
    for registration in characters().values():
        record = data.get(str(registration.character_id))
        if record is None:
            continue
        defined = {key.split('.', 1)[1] for key in timings if key.startswith(f'{registration.key}.')}
        extra = [action for action in OPTIONAL_ACTIONS if action in defined]
        try:
            adapter = load_adapter(registration)
        except (ValueError, ImportError):
            adapter = None
        # Adapters also declare actions the engine switches to by itself (stance forms, follow-ups);
        # web_actions marks which ones a rotation writes by hand. Hand-written skill forms such as
        # Bennett's skill_hold_2 are offered as blocks, the other hand-written ones as more_actions for
        # the free-text field; text mode accepts every action. Single normal-attack hits
        # (normal_attack_N) are left out: they jump the combo, and ``normal`` already continues it.
        names = action_names(registration.key)
        declared = list(adapter.talent_categories) if adapter else []
        manual = [action for action in declared if names.get(action, ('', AUTO))[1] == MANUAL]
        extra += [action for action in manual if action.startswith('skill_') and action not in extra]
        actions = list(COMMON_ACTIONS) + extra
        more = [action for action in manual if action not in actions]
        params = {key: sorted(names) for key, names in (adapter.action_params.items() if adapter else ()) if names}
        for plunge in ('low_plunge', 'high_plunge'):
            if plunge in extra and collision_key(plunge) in defined:
                params[plunge] = sorted({*params.get(plunge, ()), COLLISION_PARAM})
        # ``normal`` resolves to the current hit before its parameters are checked, so it accepts the
        # parameters every hit declares (e.g. Klee's ``normal[travel=20]``).
        hits = [set(params.get(f'normal_attack_{n}', ())) for n in range(1, (adapter.normal_count if adapter else 0) + 1)]
        shared = set.intersection(*hits) if hits else set()
        if shared and 'normal' not in params:
            params['normal'] = sorted(shared)
        roster.append({
            'key': registration.key, 'id': registration.character_id, 'name': record['name'],
            'element': ELEMENTS.get(record['element'], record['element']),
            'weapon': WEAPON_TYPES.get(record['weapon_type'], record['weapon_type']),
            'actions': actions, 'more_actions': more, 'action_params': params,
            'action_labels': {action: label for action, (label, _) in names.items()},
            **({'variants': [{'key': key, 'name': data[str(PROTAGONIST_IDS[key])]['name']} for key in registration.variants]}
               if registration.variants else {}),
        })
    weapons, sets = [], []
    for registration in equipment().values():
        if registration.kind == 'weapon':
            meta = registration.metadata
            weapons.append({'key': registration.key, 'name': f'{meta.name}（{meta.label}）' if meta.label else meta.name, 'rarity': meta.rarity,
                            'weapon': WEAPON_TYPES.get(meta.weapon_type, meta.weapon_type), 'main_stat': meta.main_stat,
                            **({'always_proc': True} if registration.always_proc else {})})
        else:
            rules = registration.rules()
            pieces = sorted({rule['pieces'] for group in ('automatic', 'manual') for rule in rules.get(group, ())}
                            or {registration.min_pieces})
            sets.append({'key': registration.key, 'name': _set_name(registration.key), 'pieces': pieces})
    order = lambda item: item['name']
    return {
        'characters': sorted(roster, key=order), 'weapons': sorted(weapons, key=order),
        'artifact_sets': sorted(sets, key=order),
        'stats': {'substats': list(SUBSTATS), 'totals': sorted(TOTAL_STATS),
                  # 五星单条副词条平均档，网页「按词条数填」用它换算数值。
                  'substat_averages': {stat: SUBSTAT_AVERAGES[stat] for stat in SUBSTATS},
                  'main': {slot: sorted(values) for slot, values in MAIN_STATS.items() if slot in ('sands', 'goblet', 'circlet')}},
    }


def catalog() -> str:
    """Implemented characters (with the actions the editor may offer), weapons, artifact sets and stat keys."""
    try:
        return _ok(**_catalog())
    except Exception as error:  # noqa: BLE001 - surfaced to the page as a message
        return _fail(error)


def _request(team_json, sequence_json, options, log_mode='attacks'):
    team = TeamConfig.model_validate_json(team_json)
    sequence = SequenceConfig.model_validate_json(sequence_json)
    settings = RunConfig(team='team', sequence='sequence', log_mode=log_mode,
                         **{key: options[key] for key in RUN_OPTIONS if key in options})
    return compile_battle(team, sequence, settings, source='sequence')


def _contributors(details, usages, names):
    """Lunar/stellar reactions settle each contributor on their own panel, then merge by rank (gcsim weights).

    Per contributor, highest first: ``amount`` is the damage booked to them (their attribution), ``own`` what they
    settled on their own panel before the rank weight (expected over crits in expected mode; the realized hit in
    sampled mode), ``rank`` their 1-based place (sampled mode only: in expected mode it varies with the crit
    outcome), and ``buffs`` the usages they received, grouped by recipient as the attacks log does.
    """
    shares = {int(owner): amount for owner, amount in details['attribution'].items()}
    reaction = details.get('reaction_damage') or {}
    weights = (reaction.get('breakdown') or {}).get('weights') or []
    settled = {c['source_id']: c for c in reaction.get('contributions') or ()}
    order = sorted(shares, key=lambda owner: (-shares[owner], owner))
    expected = details.get('damage_mode') == 'expected'
    if expected:
        # The rank changes with each crit outcome, so there is no single rank to show.
        own = {owner: c['non_critical'] * (1 - c['crit_rate']) + c['critical'] * c['crit_rate']
               for owner, c in settled.items() if owner in shares}
    else:
        own = {owner: shares[owner] / weights[rank] for rank, owner in enumerate(order)
               if rank < len(weights) and weights[rank]}
    return [{'id': owner, 'amount': shares[owner], 'own': own.get(owner), 'rank': None if expected else rank + 1,
             'buffs': [format_buff_usage(u, names) for u in usages if u['recipient_id'] == owner]}
            for rank, owner in enumerate(order)]


def _summary(result):
    names = {int(key): value for key, value in result.character_names.items()}
    total = result.total_damage or 0
    logs, skill_actor = [], {}
    for entry in result.logs:
        if entry.kind != 'damage':
            continue
        details = entry.details
        skill = details.get('skill', '未知攻击')
        skill_actor.setdefault(skill, entry.actor)
        reaction = details.get('reaction')
        usages = details.get('buff_usages') or ()
        shares = details.get('attribution') or {}
        contributors = _contributors(details, usages, names) if len(shares) > 1 else None
        logs.append({
            'frame': entry.frame, 'actor': entry.actor, 'skill': REACTION_LABELS.get(skill, skill),
            'hit': details.get('hit'), 'amount': details.get('amount', 0),
            'element': ELEMENT_LABELS.get(details.get('element'), details.get('element')),
            'reaction': REACTION_LABELS.get(reaction, reaction) if reaction and reaction != skill else None,
            'critical': details.get('critical'),
            'buffs': [format_buff_usage(usage, names) for usage in usages],
            **({'contributors': contributors} if contributors else {}),
        })
    share = lambda amount: amount / total if total else 0
    return {
        'completed': result.completed, 'error': result.error, 'error_path': result.error_path,
        'damage_mode': result.damage_mode, 'duration_frames': result.duration_frames,
        'total_damage': total, 'dps': result.dps, 'names': {str(k): v for k, v in names.items()},
        'characters': [{'id': int(key), 'name': names.get(int(key), key), 'damage': amount, 'share': share(amount)}
                       for key, amount in sorted(result.damage_by_character.items(), key=lambda item: -item[1])],
        'skills': [{'name': REACTION_LABELS.get(name, name), 'actor': skill_actor.get(name), 'damage': amount,
                    'share': share(amount)}
                   for name, amount in sorted(result.damage_by_skill.items(), key=lambda item: -item[1])],
        'rotations': [rotation if isinstance(rotation, dict) else rotation.model_dump(mode='json')
                      for rotation in result.rotations],
        'panels': {str(key): value for key, value in result.panels.items()},
        'assumptions': list(result.assumptions), 'logs': logs,
        # 「爆发无视能量」时每次爆发需要、当时有和差了多少；没开时为空。
        'burst_energy': [entry.model_dump(mode='json') for entry in result.burst_energy],
    }


def _run_with_energy(request):
    """Run a battle and also return each member's energy over time and the timeline of on-field actions.

    The ``attacks`` log mode keeps damage only, so energy changes are caught by wrapping the battle's ``log``
    instead of switching to the much larger ``full`` log. Particle pickups log one energy change per member
    and then a ``particles_pickup`` naming the source; that source is copied back onto those changes.
    ``battle.energy`` is wrapped too, to see how much of a gain was lost to the energy cap (``wasted``).

    The timeline comes from the same wrapper: each foreground action from its ``action_start`` to its
    ``action_end`` (an action still running when the battle stops ends at the last frame), every swap (logged
    when the incoming member takes the field), and every wait, including waits for the swap cooldown.
    """
    battle = Battle(request)
    ids = [member.character.id for member in request.party]
    timeline = {'party': ids, 'initial_active': ids[battle.world.active_index], 'actions': [], 'swaps': [], 'waits': []}
    running = [None]
    tracks = {owner: {'id': owner, 'max': battle.energy_max(owner),
                      'initial': battle.world.equipment_states[owner].energy or 0, 'events': []} for owner in ids}
    pickups, requested = [], [None]
    log, gain = battle.log, battle.energy

    def energy(owner, amount, reason):
        requested[0] = amount
        try:
            return gain(owner, amount, reason)
        finally:
            requested[0] = None

    def record(kind, actor=None, **details):
        if kind == 'action_start' and not details.get('background'):
            running[0] = {'actor': actor, 'action': details.get('action', ''), 'start': battle.frame, 'end': None}
            timeline['actions'].append(running[0])
        elif kind == 'action_end' and running[0] is not None:
            running[0]['end'] = battle.frame
            running[0] = None
        elif kind == 'swap':
            timeline['swaps'].append({'frame': battle.frame, 'from': details.get('previous'), 'to': actor})
        elif kind in ('wait', 'swap_wait') and details.get('frames'):
            timeline['waits'].append({'start': battle.frame, 'frames': details['frames'],
                                      'reason': 'swap_cooldown' if kind == 'swap_wait' else 'wait'})
        if kind == 'energy' and actor in tracks:
            reason = details.get('reason')
            after = details.get('after', 0)
            change = round(after - details['before'], 3) if 'before' in details else None
            wasted = round(requested[0] - change, 3) if requested[0] is not None and requested[0] > 0 else 0
            # A burst that ignores its energy requirement may spend nothing; it still counts as a burst.
            if change != 0 or wasted > 0 or reason == 'burst_cost':
                event = {'frame': battle.frame, 'after': round(after, 3), 'change': change,
                         'reason': ENERGY_REASONS.get(reason, reason)}
                if wasted > 0:
                    event['wasted'] = wasted
                tracks[actor]['events'].append(event)
                if reason == 'particle_pickup':
                    pickups.append(event)
        elif kind == 'particles_pickup':
            for event in pickups:
                event.update(source=actor, count=details.get('count'), element=ELEMENT_LABELS.get(
                    details.get('element'), '无属性' if details.get('element') == 'neutral' else details.get('element')))
            pickups.clear()
        log(kind, actor, **details)

    battle.log, battle.energy = record, energy
    result = battle.run()
    for action in timeline['actions']:
        if action['end'] is None:
            action['end'] = result.duration_frames
    return result, [tracks[owner] for owner in ids], timeline


def simulate(team_json: str, sequence_json: str, options_json: str = '{}') -> str:
    """Run one battle from team/sequence configs (the same JSON as configs/battle)."""
    try:
        request = _request(team_json, sequence_json, json.loads(options_json))
    except (ValidationError, ValueError, KeyError, TypeError) as error:
        return _fail(error)
    result, energy, timeline = _run_with_energy(request)
    return _ok(result={**_summary(result), 'energy': energy, 'timeline': timeline})


def brief(team_json: str, sequence_json: str, options_json: str = '{}') -> str:
    """Run one battle and return only the totals (weapon comparison runs many of these).

    Skips the per-hit log, the skill breakdown and the panels, so the result stays small.
    """
    try:
        request = _request(team_json, sequence_json, json.loads(options_json), log_mode='none')
    except (ValidationError, ValueError, KeyError, TypeError) as error:
        return _fail(error)
    result = simulate_battle(request)
    return _ok(result={
        'completed': result.completed, 'error': result.error,
        'duration_frames': result.duration_frames, 'total_damage': result.total_damage or 0, 'dps': result.dps,
        'characters': {str(key): amount for key, amount in result.damage_by_character.items()},
    })


def panels(team_json: str) -> str:
    """Opening panels for a team without running a rotation (live preview while editing gear)."""
    try:
        team = TeamConfig.model_validate_json(team_json)
        sequence = SequenceConfig.model_validate({'rotations': [{'steps': [{'wait_seconds': 0}]}]})
        settings = RunConfig(team='team', sequence='sequence', log_mode='none')
        result = simulate_battle(compile_battle(team, sequence, settings))
    except (ValidationError, ValueError, KeyError, TypeError, IndexError) as error:
        return _fail(error)
    return _ok(panels={str(key): value for key, value in result.panels.items()},
               names={str(key): value for key, value in result.character_names.items()})
