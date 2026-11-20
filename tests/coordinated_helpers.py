"""Reference model of gcsim's normal-attack coordinated trigger (minazuki), for battle tests."""
import math


def foreground_spans(out):
    """(start, animation end, is normal attack) for each user-issued action, in order."""
    return [(e.frame, e.frame + e.details['timing']['duration_frames'], e.details['action'].startswith(('normal_attack', 'flash_normal')))
            for e in out.logs if e.kind == 'action_start' and not e.details['background']]


def expected_triggers(spans, *, active_from, gate=60, interval=60, delay=0):
    """Trigger ``delay`` frames after each normal attack start after ``active_from`` when the gate is ready
    (gcsim's per-character start delay); every trigger re-checks after ``interval`` frames while the latest
    action is still a normal attack animation."""
    def ongoing(frame):
        latest = [span for span in spans if span[0] <= frame]
        return bool(latest) and latest[-1][2] and frame < latest[-1][1]

    starts = [s + delay for s, _, normal in spans if normal and s >= active_from]
    triggers, ready, tick, i = [], -math.inf, None, 0
    while i < len(starts) or tick is not None:
        start = starts[i] if i < len(starts) else math.inf
        if tick is not None and tick <= start:
            frame, tick = tick, None
            if ongoing(frame):
                triggers.append(frame); ready = frame + gate; tick = frame + interval
            continue
        i += 1
        if start >= ready:
            triggers.append(start); ready = start + gate; tick = start + interval
    return triggers


def start_delay(active, trigger):
    """gcsim start delay of ``active``'s normal attacks for ``trigger`` (battle_timings coordinated_delays)."""
    from gi_simulator.battle.timing import load_battle_timings
    return load_battle_timings().coordinated_delays.get(active, {}).get(trigger, 0)
