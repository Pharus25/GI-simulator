"""A bounded view of an existing battle, and per-battle adapter bindings."""
from __future__ import annotations

from typing import NamedTuple

from .hooks import load_adapter
from gi_simulator.extensions.registry import character_registration


class ForegroundAction(NamedTuple):
    actor: int
    key: str
    start: int
    end: float


class BattleContext:
    def __init__(self, battle, owner, extension):
        self.__battle = battle
        self.owner = owner
        self.extension = extension

    @property
    def world(self): return self.__battle.world
    @property
    def frame(self): return self.__battle.frame
    @property
    def index(self): return self.__battle.ids.index(self.owner)
    @property
    def member(self): return self.world.party[self.index]
    @property
    def state(self): return self.world.character_states.get(self.owner)
    @property
    def active_id(self): return self.__battle.ids[self.world.active_index]
    @property
    def foreground(self):
        """The latest user-issued action as (actor, action key, start frame, animation end frame); read-only."""
        pending = self.__battle.pending
        if pending is None:
            return None
        return ForegroundAction(pending.actor, getattr(pending.action, 'key', ''), pending.start,
                                pending.start + pending.timing.duration_frames)
    def attack_speed(self):
        """Attack speed the owner's action starting now reads (gcsim ``Stat(AtkSpd)`` at action start): configured value
        plus adapter bonuses, capped at 60%. The engine applies it to normal attacks; adapters whose charged attacks also
        scale with attack speed (e.g. 流浪者、荒泷一斗) read it in ``adjust_timing``."""
        return self.__battle.attack_speed(self.owner)
    @property
    def action_params(self):
        """Parameters (``key[name=value]``) of the action whose timing is being resolved (``adjust_timing``); a copy."""
        return dict(self.__battle.starting_params)
    @property
    def swapping(self):
        """True from a swap's start until the next user-issued action starts: the player is then in gcsim's swap
        (then idle) state, so the previous action's animation no longer counts as ongoing."""
        return self.__battle.last_command == 'swap'
    @property
    def active_normal_counter(self):
        """Normal-attack combo count of the active member (gcsim ``NormalCounter``): 1 during N1, 0 outside a combo."""
        return self.__battle.normal.get(self.active_id, (0,))[0]
    @property
    def previous_category(self):
        """Category of this character's previous foreground action (``'normal'``, ``'charged'``, ``'dash'``…), or ``''``
        before its first action and after it swapped out; read during timing resolution it is still the earlier action."""
        return self.__battle.last_kind.get(self.owner, '')
    @property
    def next_category(self):
        """Category of the next foreground command during ``adjust_timing`` (``'dash'``, ``'burst'``, etc.), or ``''``."""
        return self.__battle.starting_next
    @property
    def reaction_context(self): return self.__battle.elements.effects.context.model_copy(deep=True)
    @property
    def aura_elements(self):
        """Elements currently attached to the enemy (e.g. for absorption checks); read-only."""
        from copy import deepcopy
        return deepcopy(self.__battle.elements.values)
    @property
    def enemy_auras(self):
        """Current enemy aura names including ``frozen``, ``quicken`` and ``burning``; read-only."""
        return tuple(self.__battle.elements.aura_names())
    @property
    def frozen_until(self):
        """Frame the enemy's current Frozen aura expires, or 0 when not Frozen."""
        return self.__battle.elements.frozen_until
    def coordinated_delay(self, trigger):
        """Frames the active member's normal attack delays ``trigger``'s coordinated attack (gcsim start delay)."""
        from gi_simulator.extensions.registry import character_registration
        from .timing import load_battle_timings
        active = character_registration(self.active_id).key
        delays = load_battle_timings().coordinated_delays
        variant_of = self.__battle.bindings.adapter(self.active_id).coordinated_variant
        variant = variant_of(self.world.character_states.get(self.active_id)) if variant_of else None
        if variant is not None and f'{active}.{variant}' in delays:
            return delays[f'{active}.{variant}'].get(trigger, 0)
        version = self.__battle.member_variant(self.active_id)
        if version is not None and f'{active}@{version}' in delays:
            return delays[f'{active}@{version}'].get(trigger, 0)
        return delays.get(active, {}).get(trigger, 0)
    @property
    def absorbable_elements(self):
        """Elements an Elemental-absorption check can pick up from the enemy; Frozen counts as Cryo (gcsim)."""
        present = set(self.__battle.elements.aura_names())
        if 'frozen' in present:
            present.add('cryo')
        return present
    @property
    def absorbable_elements_around_player(self):
        """Like ``absorbable_elements`` for a check area that also covers the active character, so its
        self-applied aura (e.g. Inspiration Field's Pyro) counts too (gcsim AbsorbCheck; Kazuha's checks)."""
        return self.absorbable_elements | set(self.__battle.elements.self_auras.elements())
    @property
    def self_aura_elements(self):
        """Elements currently self-applied to the active character (gcsim Player.AuraCount)."""
        return tuple(self.__battle.elements.self_auras.elements())
    def grant_energy(self, amount, reason):
        self.__battle.energy(self.owner, amount, reason)

    def add_effect(self, effect):
        self.__battle.apply_effect(effect)

    def apply_self_aura(self, element, frames, units=1):
        """Apply ``units`` of ``element`` to the active character (gcsim ApplySelfInfusion: a fresh aura decays
        over ``frames``; refilling an existing one keeps its decay rate). Only absorption checks centred on the
        player (``absorbable_elements_around_player``) and self-swirls (``self_swirl``) read it."""
        b = self.__battle
        frames *= b.bindings.self_aura_duration(self.active_id, element)
        end = b.elements.self_auras.apply(element, units, frames, b.frame)
        b.log('self_aura', self.owner, element=element, end_frame=end)
        # 「承受元素附着」的装备（聊聊棒）在 on_event 收到 SelfAuraEvent。
        from gi_simulator.models.events import SelfAuraEvent
        b.external(SelfAuraEvent(source_id=self.owner, target_id=self.active_id, element=element), assumed=False)
    def self_swirl(self, units=1):
        """An Anemo attack of ``units`` on the active character swirls its self-applied auras (gcsim
        Player.ReactWithSelf, e.g. 琴的蒲公英领域): the swirl's AoE part hits the enemy 5 frames later, applying the
        element (and dealing swirl damage except for Hydro). Returns the swirled elements."""
        b = self.__battle
        return b.elements.self_swirl(self.owner, units)
    @property
    def thundercloud(self):
        """True while a Lunar-Charged Thundercloud exists (single target: always in range)."""
        cloud = self.__battle.elements.effects.cloud
        return cloud is not None and self.frame < cloud['expires']
    @property
    def moondrift(self):
        """Frame the Lunar-Crystallize Moondrift expires, or None when there is none (single target: always nearby)."""
        drift = self.__battle.elements.effects.moondrift
        return drift['expires'] if drift is not None and self.frame < drift['expires'] else None
    def moondrift_harmony(self, contributors):
        """Trigger a Moondrift Harmony now without spending reaction count (e.g. 莉奈娅二命), its Lunar-Crystallize
        hits counting ``contributors`` (character ids) as having applied elements. Needs an existing Moondrift and
        shares the 37-frame Harmony gate; returns whether it triggered."""
        b = self.__battle
        return b.elements.effects.moondrift_harmony(self.owner, b.frame, set(contributors))
    @property
    def radiance(self):
        from copy import deepcopy
        return deepcopy(self.__battle.elements.effects.radiance.get(self.owner))

    def crystallize_shards(self):
        """Existing Crystallize shards in spawn order, as copies (identity, owner, element, shield, created,
        pickup = earliest pickup frame, expires); single target: all are within pull range."""
        from dataclasses import replace
        return [replace(s) for s in sorted(self.__battle.elements.effects.shards.values(), key=lambda s: s.identity)]
    def pick_up_crystallize(self, identity=None):
        """The active character picks up shard ``identity`` (default: the oldest available one) now, gaining its
        Crystallize shield (a ``ShieldEvent`` with ``shield_type='crystallize'``); returns whether it succeeded."""
        return self.__battle.elements.effects.pick_up_shard(identity)

    def shield(self, key):
        """The registered shield with ``key`` as a copy (key, source_id, element, hp = remaining absorption,
        expires = expiry frame, ...), or None (gcsim Shields.Get); read-only."""
        from dataclasses import replace
        shield = self.__battle.shields.get(key)
        return None if shield is None else replace(shield)

    def start_polestar_field(self):
        """Create or refresh the Polestar Field now with this character as its owner, as a Stellar-Conduct trigger
        would (e.g. 米提亚创造递变信标时把附近区域变换为极星辉域)."""
        self.__battle.elements.effects.start_field(self.owner)
    def dendro_cores(self):
        """Existing Dendro Cores in spawn order, as copies (identity, owner, created, expires = burst frame,
        bountiful, deceit = 诳言之核); single target: all are within range."""
        from dataclasses import replace
        return [replace(c) for c in sorted(self.__battle.elements.effects.cores.values(), key=lambda c: c.identity)]
    def rupture_dendro_cores(self):
        """Make every existing Dendro Core burst now (卡维: 草原核立即迸发); Bountiful Cores and Seeds of Deceit are
        unaffected. Returns how many cores will burst."""
        return self.__battle.elements.effects.rupture_cores(self.owner)
    def deceive_dendro_cores(self, duration):
        """Turn every existing Dendro Core into a Seed of Deceit (诳言之核: no Hyperbloom / Burgeon, never bursts)
        and make Lunar-Bloom triggered in the next ``duration`` frames spawn Seeds of Deceit instead (奈芙尔突破一)."""
        self.__battle.elements.effects.deceive_cores(self.owner, duration)
    def absorb_seeds_of_deceit(self, limit=None):
        """Absorb existing Seeds of Deceit (oldest first, at most ``limit``) now; returns how many were absorbed."""
        return self.__battle.elements.effects.absorb_cores(self.owner, limit)
    def consume_verdant_dew(self, amount):
        self.__battle.elements.effects.consume_resource(amount, owner=self.owner)
    def add_verdant_dew(self):
        """立即获得一枚草露（至多 3 枚，不经过月绽放的生成队列）；返回是否获得。"""
        return self.__battle.elements.effects.add_verdant_dew(self.owner)
    def add_moonridge_dew(self):
        """获得一枚山月草露（至多 3 枚，消耗时排在草露之后）；返回是否获得。"""
        return self.__battle.elements.effects.add_moonridge_dew(self.owner)

    def equipment_state(self):
        return self.world.equipment_states[self.owner].effect(self.extension)

    def ready(self, key): return self.__battle.ready(self.owner, (self.extension, key))
    def gate(self, key, frames, *, inclusive):
        self.__battle.gate(self.owner, (self.extension, key), frames, inclusive=inclusive)
    # Like ready/gate but shared by every holder of this extension (e.g. 流放者「无法叠加」).
    def party_ready(self, key): return self.__battle.ready(None, (self.extension, key))
    def party_gate(self, key, frames, *, inclusive):
        self.__battle.gate(None, (self.extension, key), frames, inclusive=inclusive)
    def random(self): return self.__battle.rng.random()
    def schedule(self, frame, callback, *, priority=1):
        self.__battle.schedule(frame, callback, priority=priority)
    def log(self, kind, **details): self.__battle.log(kind, self.owner, **details)
    def assume(self, message): self.__battle.assume(message)

    def particles(self, count, element, delay=None):
        from .timing import DEFAULT_PARTICLE_DELAY_FRAMES
        self.__battle.particles(self.owner, count, element, DEFAULT_PARTICLE_DELAY_FRAMES if delay is None else delay)
    def cooldown(self, key, frame): self.__battle.cooldowns[self.owner, key] = frame
    def start_cooldown(self, key, frames):
        """Start ``key``'s cooldown of ``frames`` now (cooldown reduction applies), as an action's built-in cooldown does;
        for cooldowns that begin when an effect ends (e.g. 雅珂达的战技在秘藏瓶清空时进入冷却)."""
        from gi_simulator.models.battle import ActionTiming
        b = self.__battle
        b.start_cooldown(self.owner, key, ActionTiming(cooldown_frames=frames))
        b.log('cooldown', self.owner, action=key, ready_frame=b.cooldowns[self.owner, key])
    def on_cooldown(self, key):
        """True while any use of ``key`` ('skill' / 'burst') is still recovering."""
        b = self.__battle
        return b.frame < b.cooldowns.get((self.owner, key), 0) or any(
            f > b.frame for f in b.recharges.get((self.owner, key), ()))
    def reset_cooldown(self, key):
        """Make ``key`` usable now and clear recovering charges."""
        b = self.__battle
        b.cooldowns[self.owner, key] = b.frame
        b.recharges.pop((self.owner, key), None)
        b.log('cooldown', self.owner, action=key, ready_frame=b.frame, reset=True)

    def reduce_cooldown(self, key, frames, *, member=None):
        """Shorten the recovering use of ``key`` by ``frames``; uses queued behind it shift with it.

        A reduction longer than the remaining time only finishes the current use (no carry-over).
        ``member`` (a party member's id) targets another member's cooldown, e.g. 雷电将军六命.
        """
        b = self.__battle
        owner = self.owner if member is None else member
        frames = max(0, round(frames))
        pending = [f for f in b.recharges.get((owner, key), ()) if f > b.frame]
        if pending:
            shift = min(frames, pending[0] - b.frame)
            pending = [f - shift for f in pending if f - shift > b.frame]
            b.recharges[owner, key] = pending
            charges = b.bindings.charges(owner, key)
            b.cooldowns[owner, key] = pending[0] if len(pending) >= charges else b.frame
        else:
            ready = b.cooldowns.get((owner, key), 0)
            if ready <= b.frame:
                return
            b.cooldowns[owner, key] = max(b.frame, ready - frames)
        b.log('cooldown', owner, action=key, ready_frame=b.cooldowns[owner, key], reduced=frames)

    def version(self, key):
        return self.__battle.version((self.extension, self.owner, key))
    def current(self, key, version):
        return self.__battle.versions.get((self.extension, self.owner, key)) == version
    def invalidate_state(self, key):
        self.__battle.version(('state', self.owner, key, None))
    def stacks(self, key):
        return self.__battle.stack_windows.setdefault((self.owner, self.extension, key), [])

    def start_action(self, action, *, inputs=None, snapshot=None):
        """Start a background action; ``snapshot`` (a StatSnapshot, e.g. a period's) freezes the caster's stats."""
        from gi_simulator.models.battle import ActionCommand
        return self.__battle.start_action(ActionCommand(actor=self.owner, action=action), background=True, inputs=inputs,
                                          snapshot=snapshot)

    def freeze_stats(self, execution):
        """Freeze the caster's stats now for ``execution``'s remaining hits (gcsim attacks whose snapshot precedes
        the hit, e.g. a projectile snapshotted when fired). Enemy-side shred and hit-level buffs stay live."""
        from gi_simulator.engine.snapshots import capture_stat_snapshot
        b = self.__battle
        execution.snapshot = capture_stat_snapshot(b.world, b.ids.index(execution.actor))
        b.log('stat_snapshot', execution.actor, action=getattr(execution.action, 'key', ''),
              buffs=[entry.buff.name for entry in execution.snapshot.buffs])
        return execution.snapshot

    def state_event(self, event): self.__battle.timeline.state_event(event)
    @property
    def normal_step(self):
        """The owner's last counted normal attack step (1-based), or 0 when the combo is reset."""
        entry = self.__battle.normal.get(self.owner)
        return 0 if entry is None else entry[0]
    def set_normal_step(self, step):
        """Set the owner's combo so the next ``normal`` is step ``step + 1`` (0 resets it; the combo window is kept)."""
        normal = self.__battle.normal
        if step <= 0 or self.owner not in normal:
            normal.pop(self.owner, None)
        else:
            normal[self.owner] = (step, normal[self.owner][1])
    def clear_swap_cooldown(self):
        """Let the next swap start without waiting for the swap cooldown (a forced swap, e.g. 千织织锦切到下一名队友;
        gcsim executes it directly, bypassing the cooldown). The swap itself still starts a new cooldown."""
        self.__battle.swap_ready_frame = min(self.__battle.swap_ready_frame, self.frame)
    def run_effects(self, effects, name, *, snapshot=None):
        """Resolve ``effects`` (an ActionEffects without damage) now, with the owner as caster (optionally snapshotted)."""
        self.__battle.side_effects(self.owner, effects, name, snapshot=snapshot)

    def spawn_construct(self, key, frames, destroy=None, *, limited=True):
        """Register a Geo construct created now by the owner, lasting ``frames``. At most 3 ``limited`` constructs
        exist at once for the whole party: the oldest is removed and its ``destroy`` called (gcsim). A construct
        with the same owner and key is replaced without calling ``destroy``."""
        self.__battle.constructs.spawn(self.owner, key, frames, destroy, limited)
    def remove_construct(self, key): self.__battle.constructs.remove(self.owner, key)
    @property
    def construct_owners(self):
        """(owner, key) of each Geo construct on the field, oldest first, Moondrifts excluded."""
        return [(c.owner, c.key) for c in self.__battle.constructs.active]
    @property
    def geo_constructs(self):
        """Number of Geo constructs on the field, Moondrifts excluded (see ``moondrift``)."""
        return len(self.__battle.constructs.active)

    def get_period(self, key): return self.__battle.periods.get(('periodic', self.owner, key))
    def cancel_period(self, key): self.__battle.version(('periodic', self.owner, key))
    def expire_period(self, key, period):
        self.__battle.timeline.expire_period(('periodic', self.owner, key), period)
    def start_period(self, effect):
        from .runtime import Execution
        from gi_simulator.models.battle import ActionCommand, ActionTiming
        b = self.__battle
        execution = Execution(ActionCommand(actor=self.owner, action='period'), b.world.action,
                              self.owner, ActionTiming(), b.frame, b.path)
        b.timeline.periodic(execution, effect)


class BattleBindings:
    """Stable party order; character first, then weapon and artifact declaration order.

    Actor-only phases and party observations are dispatched separately so random
    rolls remain at their original phase. No combat hook is executed here.
    """
    def __init__(self, battle):
        from gi_simulator.equipment.runtime import equipped_registrations
        self.characters = {}
        self.members = {}
        for member in battle.world.party:
            owner = member.character.id
            registration = character_registration(owner)
            entry = (load_adapter(registration), BattleContext(battle, owner, 'character:' + registration.key))
            self.characters[owner] = entry
            self.members[owner] = [entry, *(
                (load_adapter(r), BattleContext(battle, owner, r.qualified_key))
                for r in equipped_registrations(member))]

    def adapter(self, owner): return self.characters[owner][0]

    def call(self, owner, hook, *args):
        for adapter, context in self.members[owner]:
            callback = getattr(adapter, hook)
            if callback is not None:
                callback(context, *args)

    def party(self, hook, *args):
        for owner in self.members:
            self.call(owner, hook, *args)

    def handle(self, owner, hook, *args):
        for adapter, context in self.members[owner]:
            callback = getattr(adapter, hook)
            if callback is not None and callback(context, *args):
                return True
        return False

    def attack_speed(self, owner):
        """Extra attack speed for ``owner``'s next normal attack, summed over its adapters."""
        own = sum(adapter.attack_speed(context) for adapter, context in self.members[owner]
                  if adapter.attack_speed is not None)
        return own + sum(adapter.party_attack_speed(context, owner) for members in self.members.values()
                         for adapter, context in members if adapter.party_attack_speed is not None)

    def self_aura_duration(self, owner, element):
        """Duration factor for a fresh ``element`` aura applied to ``owner``, multiplied over its adapters."""
        factor = 1.0
        for adapter, context in self.members[owner]:
            if adapter.self_aura_duration is not None:
                factor *= adapter.self_aura_duration(context, element)
        return factor

    def cooldown_reduction(self, owner, key):
        """Extra cooldown reduction fraction for ``owner``'s cooldown ``key``, summed over party adapters."""
        return sum(adapter.party_cooldown_reduction(context, owner, key) for members in self.members.values()
                   for adapter, context in members if adapter.party_cooldown_reduction is not None)

    def charges(self, owner, key):
        adapter, context = self.characters[owner]
        count = 1 if adapter.charges is None else adapter.charges(context, key)
        if type(count) is not int or count < 1:
            raise ValueError(f'Cooldown charges must be a positive integer: {owner}.{key}')
        return count

    def burst_resource(self, owner, key):
        """(name, required, available) when ``owner``'s action ``key`` spends a resource other than energy."""
        adapter, context = self.characters[owner]
        return None if adapter.burst_resource is None else adapter.burst_resource(context, key)

    def hold_action(self, owner, execution, next_category):
        """Latest frame any of ``owner``'s adapters keeps ``execution`` going until, or None."""
        frames = [adapter.hold_action(context, execution, next_category) for adapter, context in self.members[owner]
                  if adapter.hold_action is not None]
        frames = [frame for frame in frames if frame is not None]
        return max(frames) if frames else None

    def allow_tick(self, owner, effect):
        return all(adapter.allow_tick is None or adapter.allow_tick(context, effect)
                   for adapter, context in self.members[owner])

    def next_tick(self, owner, effect, index):
        """Delay in frames from the current tick of ``effect`` to the next, or None for the fixed interval."""
        for adapter, context in self.members[owner]:
            if adapter.next_tick is not None:
                delay = adapter.next_tick(context, effect, index)
                if delay is not None:
                    return delay
        return None

    def followup_delay(self, owner, followup, ordinal):
        """The source's adapters answer first; a follow-up credited to another member (e.g. 尼可的奥迹造影
        视为场上角色造成) is timed by whichever party adapter declares it."""
        ordered = [owner, *(member for member in self.members if member != owner)]
        for adapter, context in (entry for member in ordered for entry in self.members[member]):
            if adapter.followup_delay is not None:
                delay = adapter.followup_delay(context, followup, ordinal)
                if delay is not None:
                    import math
                    if not math.isfinite(delay) or delay < 0:
                        raise ValueError('Follow-up delay must be finite and nonnegative')
                    return delay
        raise ValueError(f'No timed follow-up adapter for {owner}: {followup.skill.name}')
