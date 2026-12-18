"""Optional time adapters, separate from the clock-free combat hooks."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Callable, Literal, TYPE_CHECKING

if TYPE_CHECKING:
    from .context import BattleContext
    from .runtime import Execution
    from gi_simulator.models.actions import HitContext, PeriodicEffect, FollowupAction
    from gi_simulator.models.battle import ActionTiming
    from gi_simulator.models.events import StateEvent, CombatEvent
    from gi_simulator.models.skill import Skill
    from pydantic import BaseModel


@dataclass
class PeriodTiming:
    first: float
    interval: float
    count: int | None


@dataclass(frozen=True)
class BattleAdapter:
    """Callbacks run only at the named scheduler phase, never as combat hooks.

    State callbacks return True when they own scheduling/expiry. A False result
    allows the next equipped adapter to handle the event. Period refresh returns
    True only when it extended an existing period instead of replacing it.
    """
    normal_count: int = 4
    # 普攻段数随状态变化时（如玛薇卡驰轮车五段、普通状态四段）：(角色状态) -> 段数，覆盖 normal_count。
    normal_count_for: Callable[[BaseModel | None], int] | None = None
    energy_max: float | None = None
    # Resource a burst checks instead of energy: (ctx, action key) -> (name, required, available), None when this
    # action has no such check. Only reported (``ignore_burst_energy``); the mechanics enforce it.
    burst_resource: Callable[[BattleContext, str], tuple[str, float, float] | None] | None = None
    # Uses available per cooldown key ('skill' covers skill and skill_hold, 'burst'); used
    # charges recover one after another. None means a single use.
    charges: Callable[[BattleContext, str], int] | None = None
    # Extra user-facing action names -> talent used for their level (e.g. Skirk's flash_* forms).
    # Generic names (normal, normal_attack_N, charged_attack, plunges, dash, jump, skill,
    # skill_hold, burst) are classified by the battle config compiler.
    talent_categories: Mapping[str, Literal['normal', 'skill', 'burst']] = field(default_factory=dict)
    # Cooldown key per action key when it differs from the default ('burst' for burst*, 'skill' for
    # skill/skill_hold, else the key itself), e.g. a burst variant that ignores the normal burst cooldown.
    cooldown_keys: Mapping[str, str] = field(default_factory=dict)
    resolve_action: Callable[[BaseModel | None, str], str] | None = None
    # Parameter names each action key accepts in the gcsim form ``key[name=value]`` (after ``resolve_action``), e.g.
    # 桑多涅 ``charged_attack`` 的 frames / beams；其他动作带参数时报错。值的校验由角色机制负责。
    action_params: Mapping[str, frozenset[str]] = field(default_factory=dict)
    # Form-dependent coordinated start delays: returns a variant name so ``coordinated_delays`` is read
    # from ``<character>.<variant>`` when present (e.g. 达达利亚近战状态 ``tartaglia.melee``).
    coordinated_variant: Callable[[BaseModel | None], str | None] | None = None
    timing_key: Callable[[BaseModel | None, str], str] | None = None
    adjust_timing: Callable[[BattleContext, str, str, ActionTiming, dict[str, str]], None] | None = None
    # Called for every adapter after the actor's own adjust_timing (foreground actions only):
    # (ctx, actor id, key, previous category, timing, origins), e.g. 闲云仙力助推让其他角色的跳跃改为可短接下落攻击.
    adjust_party_timing: Callable[[BattleContext, int, str, str, ActionTiming, dict[str, str]], None] | None = None
    prepare_inputs: Callable[[BattleContext, Execution], None] | None = None
    prepare_hit: Callable[[BattleContext, Execution, HitContext], None] | None = None
    sample_cast: Callable[[BattleContext, Execution], None] | None = None
    roll_hit: Callable[[BattleContext, Execution, Skill, HitContext], None] | None = None
    resolved: Callable[[BattleContext, Execution, Skill], None] | None = None
    observe_hit: Callable[[BattleContext, Execution, Skill], None] | None = None
    # (ctx, killer id) after an enemy with HP reaches 0. The killer's equipment already ran ``on_enemy_defeat``.
    on_enemy_defeat: Callable[[BattleContext, int], None] | None = None
    after_hit: Callable[[BattleContext, Execution], None] | None = None
    finish: Callable[[BattleContext, Execution], None] | None = None
    state_event: Callable[[BattleContext, StateEvent], bool] | None = None
    expire_state: Callable[[BattleContext, str, int | None], bool] | None = None
    configure_period: Callable[[BattleContext, Execution, PeriodicEffect, PeriodTiming], None] | None = None
    refresh_period: Callable[[BattleContext, PeriodicEffect, dict | None], bool] | None = None
    allow_tick: Callable[[BattleContext, PeriodicEffect], bool] | None = None
    # Frames from this tick to the next one, asked right after each tick starts: (ctx, effect, tick index) -> delay,
    # or None to keep the fixed interval. Once a delay is returned, later ticks count from the tick that asked
    # (e.g. 露米超厉害形态两次捶捶乱打后接加力重锤，间隔不等).
    next_tick: Callable[[BattleContext, PeriodicEffect, int], float | None] | None = None
    expire_period: Callable[[BattleContext, str], None] | None = None
    followup_delay: Callable[[BattleContext, FollowupAction, int], float | None] | None = None
    # Keeps the owner's foreground action going past its release frame: (ctx, execution, next action category) ->
    # the frame it may end, or None to end now. Asked again after each wait, so a channel can end on a condition
    # (e.g. 雅珂达的掠影追袭持续到秘藏瓶清空，再按下一动作的衔接帧结束).
    hold_action: Callable[[BattleContext, Execution, str], int | None] | None = None
    # Called once before the first command; the bool says whether the user supplied this
    # character's state (character_states), so defaults apply only when it did not.
    initialize: Callable[[BattleContext, bool], None] | None = None
    before_switch: Callable[[BattleContext], None] | None = None
    after_switch: Callable[[BattleContext], None] | None = None
    # Called for every adapter after any swap: (ctx, previous active id, new active id), e.g. 尼可突破一的观测.
    party_switch: Callable[[BattleContext, int, int], None] | None = None
    on_event: Callable[[BattleContext, CombatEvent], None] | None = None
    # Called on the shield owner's adapters when one of its shields takes damage: (ctx, shield key, damage before
    # absorption), before any break is reported (e.g. 钟离突破一的坚璧、六命治疗).
    shield_damaged: Callable[[BattleContext, str, float], None] | None = None
    # Extra attack speed (0.08 = 8%) for the owner's normal attack about to start; added to the configured
    # attack_speed and applied to recovery / cancel frames only (e.g. 金流监督 three stacks).
    attack_speed: Callable[[BattleContext], float] | None = None
    # Factor on the duration of a fresh self-applied aura of ``element`` while this owner is on field:
    # (ctx, element) -> factor, multiplied over the active character's adapters (祭火之人等一件套 0.6).
    self_aura_duration: Callable[[BattleContext, str], float] | None = None
    # Attack speed this adapter grants to any party member's normal attack: (ctx, actor id) -> bonus (e.g. 莱欧斯利四命后台).
    party_attack_speed: Callable[[BattleContext, int], float] | None = None
    # Cooldown reduction (0.15 = 15% shorter cooldown) this adapter grants to a party member's cooldown key
    # (e.g. 'skill' or 'burst'): (ctx, actor id, cooldown key) -> reduction fraction (e.g. 重云二命领域内 -15%).
    party_cooldown_reduction: Callable[[BattleContext, int, str], float] | None = None
    # The owner's own actions that keep the normal attack combo instead of resetting it (e.g. 莱欧斯利的战技与冲刺).
    combo_keys: frozenset[str] = frozenset()
    # Like ``combo_keys`` but decided from the owner's state: (state, action key before ``resolve_action``) -> True keeps the combo
    # (e.g. 兹白四命：「月转时隙」中普攻连击段数不会重置).
    keep_combo: Callable[[BaseModel | None, str], bool] | None = None
    # Actions that ``resolve_action`` substitutes for a normal attack without counting as one: the combo count stays
    # as it was before the command (gcsim neither advances nor resets it; e.g. 蓝砚腾跃时普攻抛出的翦月环).
    uncounted_keys: frozenset[str] = frozenset()
    # Called for every adapter after the party picks up particles or orbs: (ctx, count, element).
    on_particles: Callable[[BattleContext, float, str], None] | None = None
    # Called for every adapter after a party member's energy actually goes down (burst cost, drains):
    # (ctx, member id, amount lost, reason). A drain at 0 energy loses nothing and does not call it.
    on_energy_decrease: Callable[[BattleContext, int, float, str], None] | None = None
    # Called for every adapter after a party member creates a Geo construct: (ctx, creator id, construct key). Moondrifts
    # come as one call with key 'moondrift' although 3 form at once.
    on_construct: Callable[[BattleContext, int, str], None] | None = None
    report: Callable[[BattleContext, Execution, BaseModel], None] | None = None

    def __post_init__(self):
        import math
        if type(self.normal_count) is not int or self.normal_count < 1:
            raise ValueError('normal_count must be a positive integer')
        if self.energy_max is not None and (not math.isfinite(self.energy_max) or self.energy_max < 0):
            raise ValueError('Battle energy_max must be finite and nonnegative')
        invalid = {k: v for k, v in self.talent_categories.items() if v not in ('normal', 'skill', 'burst')}
        if invalid:
            raise ValueError(f'talent_categories values must be normal, skill or burst: {invalid}')


def load_adapter(registration) -> BattleAdapter:
    from gi_simulator.extensions.registry import resolve
    adapter = resolve(registration.battle_adapter_loader)() if registration.battle_adapter_loader else BattleAdapter()
    if not isinstance(adapter, BattleAdapter):
        raise ValueError('Battle adapter loader must return BattleAdapter')
    return adapter
