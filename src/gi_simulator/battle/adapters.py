"""Time coordination for registered adapters; no character or equipment rules."""
import math
from fractions import Fraction

from .hooks import PeriodTiming
from .timing import load_battle_timings
from gi_simulator.models.battle import ActionCommand
from gi_simulator.engine.health import sync_health
from gi_simulator.engine.effects import switch_active_member_in_place


class Timeline:
    def __init__(self, battle):
        self.battle = battle

    def resolved(self, execution, index, skill, damage, context):
        b = self.battle
        from gi_simulator.models.reactions import ReactionDamageResult
        if isinstance(damage, ReactionDamageResult):
            from gi_simulator.engine.reactions import roll_reaction_damage, expected_reaction_attribution
            rolled = roll_reaction_damage(damage, b.rng)
            damage.amount, damage.critical_hit, damage.attribution = rolled.amount, rolled.critical_hit, rolled.attribution
            context.critical = damage.critical_hit
            b.add_damage(execution.actor, skill.name, damage.amount, attribution=damage.attribution,
                expected_attribution=expected_reaction_attribution(damage),
                expected=damage.expected, critical=context.critical, hit=index, cast_frame=execution.start,
                reaction=skill.reaction_damage.value, reaction_multiplier=damage.breakdown.reaction_multiplier,
                element=skill.element.name.lower(),
                buff_usages=[u.model_dump(mode='json') for c in damage.contributions for u in c.buff_usages or ()],
                reaction_damage=damage.model_dump(mode='json'))
            # 直接月/星伤害命中同样通知施法者的适配器（gcsim 的攻击回调，如兹白灵驹飞踏第二段产球）。
            b.bindings.call(execution.actor, 'resolved', execution, skill)
            return
        context.critical = b.rng.random() < damage.effective_crit_rate
        owner = execution.actor
        b.bindings.call(owner, 'roll_hit', execution, skill, context)
        amount = damage.critical if context.critical else damage.non_critical
        b.add_damage(owner, skill.name, amount, expected=damage.expected, critical=context.critical, hit=index,
                     element=skill.element.name.lower(),
                     reaction=damage.breakdown.reaction.value if damage.breakdown.reaction else None,
                     buff_usages=[u.model_dump(mode='json') for u in damage.buff_usages or ()],
                     breakdown=damage.breakdown.model_dump(mode='json'),
                     cast_frame=execution.start, reaction_multiplier=damage.breakdown.reaction_multiplier,
                     action=execution.action.key if hasattr(execution.action, 'key') else execution.action.source.key if execution.action.source else skill.name)
        b.bindings.call(owner, 'resolved', execution, skill)
        b.bindings.party('observe_hit', execution, skill)

    def state_event(self, event):
        b = self.battle
        owner, key = event.source_id, event.key
        identity = ('state', owner, key, event.target_id)
        b.log('state', owner, **event.model_dump(exclude={'source_id'}))
        if b.bindings.handle(owner, 'state_event', event): return
        if event.operation == 'clear':
            b.version(identity)
            b.deadlines.pop(identity, None)
            return
        if event.duration is None or event.operation == 'consume': return
        if event.operation == 'extend':
            deadline = b.deadlines.get(identity)
            if deadline is None or deadline < b.frame or b.versions.get(identity) is None: return
            version = b.version(identity)
            b.deadlines[identity] = deadline + math.ceil(event.duration * 60)
        else:
            version = b.version(identity)
            b.deadlines[identity] = b.frame + math.ceil(event.duration * 60)
        def expire():
            if b.versions.get(identity) != version: return
            if not b.bindings.handle(owner, 'expire_state', key, event.target_id):
                raise ValueError(f'No expiry adapter for {owner}.{key}')
            sync_health(b.world)
            b.log('state_expire', owner, key=key, target_id=event.target_id)
        b.schedule(b.deadlines[identity], expire, priority=0)

    def periodic(self, execution, effect):
        b = self.battle
        owner, key = effect.source_id, effect.effect_id
        identity = ('periodic', owner, key)
        timing = execution.timing
        default_interval = effect.interval * 60 if effect.interval else None
        first, interval = load_battle_timings().periods.get(key, (default_interval, default_interval))
        if timing.periodic_interval_frames is not None: interval = timing.periodic_interval_frames
        if timing.periodic_first_frame is not None: first = timing.periodic_first_frame
        if interval is None or first is None: raise ValueError(f'Missing periodic timing for {key}')
        interval *= effect.interval_multiplier
        if interval <= 0: raise ValueError(f'Invalid periodic interval for {key}')
        # 自身战技 / 爆发开启的周期效果从施放起计时；其他角色在该动作中被动开启的（如芙宁娜停不了的圆舞因闲云爆发治疗溢出）
        # 从开启的这一帧起计时。
        own_cast = execution.actor == owner and getattr(execution.action, 'key', '') in ('skill', 'burst')
        anchor = execution.start if own_cast else b.frame
        params = PeriodTiming(first, interval, timing.periodic_count)
        b.bindings.call(owner, 'configure_period', execution, effect, params)
        first, interval, count = params.first, params.interval, params.count
        if not math.isfinite(first) or first < 0 or not math.isfinite(interval) or interval <= 0:
            raise ValueError(f'Invalid periodic timing for {key}')
        if count is not None and (type(count) is not int or count < 1):
            raise ValueError(f'Invalid periodic count for {key}')
        end = anchor + math.ceil(timing.periodic_duration_frames if timing.periodic_duration_frames is not None else effect.duration * 60)
        if count is not None and timing.periodic_duration_frames is None:
            end = math.ceil(anchor + first + (count - 1) * interval) + 1
        previous = b.periods.get(identity)
        if b.bindings.handle(owner, 'refresh_period', effect, previous): return
        version = b.version(identity)
        snapshot = effect.stat_snapshot
        delayed = effect.snapshot and snapshot is None and timing.periodic_snapshot_frame is not None

        def capture():
            # 锁面板：冻结来源角色的进攻属性，之后每次结算都使用这份记录。
            from gi_simulator.engine.snapshots import capture_stat_snapshot
            frozen = capture_stat_snapshot(b.world, b.ids.index(owner), dynamic_mechanisms=effect.dynamic_mechanisms)
            b.log('stat_snapshot', owner, effect=key, buffs=[entry.buff.name for entry in frozen.buffs],
                  off_field=frozen.off_field)
            return frozen
        if effect.snapshot and snapshot is None and not delayed:
            snapshot = capture()
        period = dict(end=end, version=version, anchor=anchor, first=first, interval=interval, snapshot=snapshot)
        if delayed:
            def capture_later():
                if b.versions.get(identity) == version:
                    period['snapshot'] = capture()
            # 优先于同一帧的首跳执行。
            b.schedule(execution.start + timing.periodic_snapshot_frame, capture_later, priority=0)
        b.periods[identity] = period
        b.log('summon', owner, effect=key, first_frame=math.ceil(anchor + first), interval=interval, end_frame=end)
        def tick(n):
            # 与 gcsim 的状态判定一致：到期当帧仍生效，该帧的跳照常结算。
            if b.versions.get(identity) != version or b.frame > period['end']: return
            if not b.bindings.allow_tick(owner, effect): return
            b.start_action(ActionCommand(actor=owner, action=effect.action), background=True, snapshot=period['snapshot'],
                           period_effect=effect)
            delay = b.bindings.next_tick(owner, effect, n)
            if delay is not None:
                # 不等间隔：自本跳起算，之后的固定间隔也从这一跳顺延。
                if not math.isfinite(delay) or delay <= 0: raise ValueError(f'Invalid next tick delay for {key}')
                period['anchor'] = b.frame + math.ceil(delay) - (n + 1) * interval - first
                next_frame = b.frame + math.ceil(delay)
            else:
                next_frame = math.ceil(Fraction(str(period['anchor'])) + Fraction(str(first)) + (n + 1) * Fraction(str(interval)))
            if count is None or n + 1 < count: b.schedule(next_frame, lambda: tick(n + 1))
        b.schedule(anchor + first, lambda: tick(0))
        b.schedule(end, lambda: self.expire_period(identity, period), priority=2)  # 晚于同帧的跳

    def expire_period(self, identity, period):
        b = self.battle
        if b.periods.get(identity) is not period or b.frame < period['end']: return
        b.version(identity)
        _, owner, key = identity
        b.bindings.call(owner, 'expire_period', key)
        b.log('summon_expire', owner, effect=key)

    def followup(self, execution, followup):
        b = self.battle
        key = followup.skill.source.key if followup.skill.source else followup.skill.name
        ordinal = execution.cursors.get('followup:' + key, 0)
        execution.cursors['followup:' + key] = ordinal + 1
        delay = b.bindings.followup_delay(followup.source_id, followup, ordinal)
        b.log('followup', followup.source_id, skill=key, phase=followup.phase, hit_frame=b.frame + delay)
        # 追加攻击在触发后 delay 帧才开始；帧表中它的 snapshot_frame 自触发时刻起算（gcsim 先锁面板、delay 帧后命中，
        # 如纳西妲灭净三业、白术灵气脉），早于命中时在该帧冻结施放者面板。
        source = followup.skill.source
        owner = source.character_id if source is not None and source.character_id in b.ids else followup.source_id
        from gi_simulator.extensions.registry import character_registration
        timing = load_battle_timings().actions.get(f'{character_registration(owner).key}.{key}')
        snap_frame = timing.snapshot_frame if timing is not None else None
        frozen = {}
        if snap_frame is not None and snap_frame < delay:
            def capture():
                from gi_simulator.engine.snapshots import capture_stat_snapshot
                frozen['snapshot'] = capture_stat_snapshot(b.world, b.ids.index(followup.source_id))
                b.log('stat_snapshot', followup.source_id, action=key,
                      buffs=[entry.buff.name for entry in frozen['snapshot'].buffs])
            if snap_frame <= 0: capture()
            else: b.schedule(b.frame + snap_frame, capture, priority=0)
        b.schedule(b.frame + delay, lambda: b.start_action(ActionCommand(actor=followup.source_id, action=followup.skill),
                   background=True, inputs=followup.character_inputs, snapshot=frozen.get('snapshot')))

    def swap(self, owner):
        b = self.battle
        if owner not in b.ids: raise ValueError('Swap actor does not belong to party')
        active = b.ids[b.world.active_index]
        if owner == active: return
        if b.pending and not b.pending.finished and not b.pending.timing.persist_hits:
            b.pending.cancelled = True
            b.log('action_cancel', b.pending.actor)
        b.bindings.call(active, 'before_switch')
        effects = switch_active_member_in_place(b.world, b.ids.index(owner))
        for effect in effects.applied_effects: b.apply_effect(effect)
        for event in effects.state_events: self.state_event(event)
        b.shields.sync()
        b.bindings.call(owner, 'after_switch')
        b.bindings.party('party_switch', active, owner)
        b.normal.pop(active, None)
        b.last_kind.pop(active, None)
        b.attack_energy.reset()
        b.log('swap', owner, previous=active)
