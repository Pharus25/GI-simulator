"""Shared trigger predicates for time adapters; no character or equipment rules."""
from .timing import category

TICK_FRAMES = 60


def normal_attack_started(ctx, execution) -> bool:
    """The active member starts a user-issued normal attack on this frame.

    Coordinated attacks such as Yelan's or Xingqiu's bursts watch this state change.
    Callers add their own gate; the predicate may be true twice on the start frame
    (cast and effect activation), which a gate absorbs.
    """
    if execution.background or execution.start != ctx.frame or execution.actor != ctx.active_id:
        return False
    return category(getattr(execution.action, 'key', '')) == 'normal'


def normal_attack_ongoing(ctx) -> bool:
    """The active member is still inside the animation of a user-issued normal attack."""
    current = ctx.foreground
    return (current is not None and current.actor == ctx.active_id and category(current.key) == 'normal'
            and ctx.frame <= current.end)


def watch_normal_attacks(ctx, execution, key, gate_frames, active, trigger, *, interval=TICK_FRAMES, delay_key=None):
    """Normal-attack coordinated trigger, as gcsim's ``minazuki`` watcher.

    Every normal attack start triggers when ``key``'s gate is ready. Each trigger then re-checks
    every ``interval`` frames and triggers again while the active member is still in a normal
    attack animation and ``active()`` holds; a newer trigger replaces the older ticker.
    ``delay_key`` names the trigger in each character's ``timings.json`` ``coordinated_delays``: the start check
    then runs that many frames after the attack starts (gcsim's per-character start delay).
    """
    if not normal_attack_started(ctx, execution):
        return
    delay = ctx.coordinated_delay(delay_key) if delay_key else 0
    if delay > 0:
        def check():
            if active() and ctx.ready(key):
                _fire(ctx, key, gate_frames, active, trigger, interval)
        ctx.schedule(ctx.frame + delay, check)
        return
    if active() and ctx.ready(key):
        _fire(ctx, key, gate_frames, active, trigger, interval)


def _fire(ctx, key, gate_frames, active, trigger, interval):
    ctx.gate(key, gate_frames)
    trigger()
    ticker = key + '.ticker'
    version = ctx.version(ticker)

    def tick():
        if ctx.current(ticker, version) and active() and normal_attack_ongoing(ctx):
            _fire(ctx, key, gate_frames, active, trigger, interval)
    ctx.schedule(ctx.frame + interval, tick)
