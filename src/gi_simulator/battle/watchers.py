"""Shared trigger predicates for time adapters; no character or equipment rules."""
from .timing import category


def normal_attack_started(ctx, execution) -> bool:
    """The active member starts a user-issued normal attack on this frame.

    Coordinated attacks such as Yelan's or Xingqiu's bursts watch this state change.
    Callers add their own gate; the predicate may be true twice on the start frame
    (cast and effect activation), which a gate absorbs.
    """
    if execution.background or execution.start != ctx.frame or execution.actor != ctx.active_id:
        return False
    return category(getattr(execution.action, 'key', '')) == 'normal'
