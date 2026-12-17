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


def watch_normal_attacks(ctx, execution, key, gate_frames, active, trigger, *, interval=TICK_FRAMES, delay_key=None,
                         inclusive):
    """Normal-attack coordinated trigger, as gcsim's ``minazuki`` watcher.

    Every normal attack start triggers when ``key``'s gate is ready. Each trigger then re-checks
    every ``interval`` frames and triggers again while the active member is still in a normal
    attack animation and ``active()`` holds; a newer trigger replaces the older ticker. A swap ends the normal
    attack animation, so a ticker that lands inside the swap stops (gcsim's swap state).
    ``delay_key`` names the trigger in each character's ``timings.json`` ``coordinated_delays``: the start check
    then runs that many frames after the attack starts (gcsim's per-character start delay). A ticker that lands
    during the active member's N1 sooner than that delay after N1 started skips and stops (gcsim ``shouldDelay``:
    ``NormalCounter == 1``); the N1 start check, delayed, triggers instead.
    """
    if not normal_attack_started(ctx, execution):
        return
    delay = ctx.coordinated_delay(delay_key) if delay_key else 0
    if delay > 0:
        def check():
            if active() and ctx.ready(key):
                _fire(ctx, key, gate_frames, active, trigger, interval, delay_key, inclusive)
        ctx.schedule(ctx.frame + delay, check)
        return
    if active() and ctx.ready(key):
        _fire(ctx, key, gate_frames, active, trigger, interval, delay_key, inclusive)


def _too_early_in_n1(ctx, delay_key):
    """gcsim ticker: the active member is in N1 and fewer than its start delay frames have passed since N1 began."""
    if not delay_key or ctx.active_normal_counter != 1:
        return False
    return ctx.frame - ctx.foreground.start < ctx.coordinated_delay(delay_key)


def _fire(ctx, key, gate_frames, active, trigger, interval, delay_key, inclusive):
    ctx.gate(key, gate_frames, inclusive=inclusive)
    trigger()
    ticker = key + '.ticker'
    version = ctx.version(ticker)

    def tick():
        if (ctx.current(ticker, version) and active() and not ctx.swapping and normal_attack_ongoing(ctx)
                and not _too_early_in_n1(ctx, delay_key)):
            _fire(ctx, key, gate_frames, active, trigger, interval, delay_key, inclusive)
    ctx.schedule(ctx.frame + interval, tick)
