"""Reaction lifecycles on Battle's queue, independent of character actions."""
from contextlib import contextmanager
from dataclasses import dataclass

from gi_simulator.data.reaction_rules import (
    REACTIONS, RULES_VERSION, CORE_SPAWN_DELAY, CORE_LIFETIME, CORE_BURST_DELAY, BURGEON_DELAY, HYPERBLOOM_DELAY,
    CORE_LIMIT, LUNAR_CLOUD_LIFETIME,
    LUNAR_CLOUD_FIRST_TICK, LUNAR_CLOUD_STRIKE_GATE, LUNAR_CLOUD_EXTRA_DELAY, MOONDRIFT_LIFETIME, MOONDRIFT_HIT_FRAMES,
    GLEAM_DURATION_FRAMES, GLEAM_REFRESH_FRAMES,
    VORTEX_LIFETIME, POLESTAR_LIFETIME, POLESTAR_INTERVAL, VERDANT_DEW_INTERVAL,
    SHARD_SPAWN_DELAY, SHARD_PICKUP_DELAY, SHARD_LIFETIME, SHARD_LIMIT, SHARD_SHIELD_FRAMES,
    EC_FIRST_TICK_DELAY, EC_TICK_INTERVAL, EC_WANE_DELAY,
)
from gi_simulator.models.enums import Reaction as R
from gi_simulator.models.reactions import ReactionContext, ReactionModifier, ReactionStateEvent
from gi_simulator.models.actions import ActionEffects, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.engine.reaction_runtime import (
    build_reaction_request, prepare_reaction_damage, observe_reaction_damage,
)
from gi_simulator.engine.reactions import (roll_reaction_damage, expected_reaction_attribution,
    amplifying_multiplier, crystallize_shield_parts)
from .gauges import Occurrence


@contextmanager
def live_stats(world):
    """剧变类反应按触发者当时的实时属性结算（gcsim ``char.Stat``）：暂时移除动作锁定的面板。"""
    frozen = getattr(world, 'stat_snapshot', None)
    if frozen is None:
        yield
        return
    object.__setattr__(world, 'stat_snapshot', None)
    try:
        yield
    finally:
        object.__setattr__(world, 'stat_snapshot', frozen)


@dataclass
class DendroCore:
    identity: int
    owner: int
    created: int
    expires: int
    # 丰穰之核（如妮露突破一）：更快迸发，不能触发超绽放与烈绽放，伤害带 variant='bountiful'。
    bountiful: bool = False
    # 诳言之核（奈芙尔突破一）：不能触发超绽放与烈绽放，也不会迸发；只能被角色吸收，或到期 / 被挤掉时无伤害消失。
    deceit: bool = False


@dataclass
class CrystallizeShard:
    identity: int
    owner: int
    element: str
    shield: float  # 不计其他护盾强效的吸收量（基础 × 元素精通加成）
    created: int
    pickup: int
    expires: int
    base: float = 0  # 基础吸收量
    mastery_bonus: float = 0  # 元素精通带来的护盾强效（百分数）


class ReactionEffects:
    def __init__(self, system):
        self.system = system
        self.battle = system.battle
        self.context = ReactionContext()
        self.cores = {}
        self.next_core = 0
        self.deceit_until = -1  # 此帧之前触发的月绽放生成诳言之核（奈芙尔突破一）
        self.shards = {}
        self.next_shard = 0
        self.damage_windows = {}
        self.ec = self.burning = self.cloud = self.vortex = self.field = self.moondrift = None
        self.radiance = {}
        self.dew_pending = 0
        self.dew_end = 0
        self.conduct_multiplier = 1
        self.conduct_until = 0

    @property
    def gauge(self):
        return self.system.gauge

    def initialize(self):
        from gi_simulator.skills.runtime import collect_party_values
        b = self.battle
        self.context = b.config.reaction_context.model_copy(deep=True)
        if self.context != ReactionContext():
            b.assume('Explicit reaction_context supplies capabilities/resources for roles not fully implemented.')
        from gi_simulator.skills.lunar import party_capabilities
        for provider in party_capabilities(b.world):
            self.context.enabled_variants.update(provider.enabled_variants)
            self.context.moonsign_members.update(provider.moonsign_members)
            self.context.moonsign_level = max(self.context.moonsign_level, provider.moonsign_level)
            for owner, types in provider.radiance.items():
                self.context.radiance.setdefault(owner, set()).update(types)
        self.context.moonsign_level = max(self.context.moonsign_level, min(2, len(self.context.moonsign_members)))
        if self.context.moonsign_members and b.world.auto_moonsign:
            b.assume(f'Moonsign level {self.context.moonsign_level} from 月兆祝赐 passives of '
                     f'{len(self.context.moonsign_members)} member(s); enabled: '
                     f'{", ".join(sorted(v.value for v in self.context.enabled_variants)) or "none"}.')
        if (self.context.moonsign_members | self.context.radiance.keys()) - set(b.ids):
            raise ValueError('Reaction provider refers to a character outside the party')
        b.assume(f'Elemental rules: {RULES_VERSION}; single-target reaction products are in effective range.')

    def drain(self, effects, owner):
        from .runtime import Execution
        from gi_simulator.models.battle import ActionCommand, ActionTiming
        b = self.battle
        b.drain(Execution(ActionCommand(action='reaction'), b.world.action, owner,
                          ActionTiming(), b.frame, b.path, effects=effects))

    def output(self, kind, owner, **details):
        b = self.battle
        entry = dict(frame=b.frame, kind=kind, source_id=owner, rules_version=RULES_VERSION, **details)
        b.result.reaction_outputs.append(entry)
        b.log('reaction_output', owner, output_kind=kind,
              **{k: v for k, v in entry.items() if k not in ('frame', 'source_id', 'kind')})

    def lifecycle(self, kind, owner, reaction, duration=0):
        from gi_simulator.skills.runtime import dispatch_party_hook
        event = ReactionStateEvent(kind=kind, source_id=owner, reaction=reaction, duration_frames=duration)
        effects = ActionEffects()
        dispatch_party_hook(self.battle.world, 'on_reaction_state', event, effects)
        self.drain(effects, owner)
        return event.duration_frames

    def allowed_damage(self, reaction, element, owner):
        b, rule = self.battle, REACTIONS[reaction]
        if not rule.limit:
            return True
        # Bloom-family attacks have separate damage tags, but share their
        # two-per-half-second limit within each tag and owner.
        identity = (reaction, owner, element)
        recent = [f for f in self.damage_windows.get(identity, ()) if f > b.frame - rule.window]
        self.damage_windows[identity] = recent
        if len(recent) >= rule.limit:
            b.log('reaction_damage_blocked', owner, reaction=reaction.value)
            return False
        if rule.generation_interval:
            key = ('reaction_generation', reaction, element)
            if not b.ready(0, key):
                return False
            b.gate(0, key, rule.generation_interval, inclusive=False)
        recent.append(b.frame)
        return True

    def damage(self, reaction, element, owner, cast_frame, *, owners=None, coefficient=None,
               snapshot=None, amplifying=None, variant=None):
        with live_stats(self.battle.world):
            return self._damage(reaction, element, owner, cast_frame, owners=owners, coefficient=coefficient,
                                snapshot=snapshot, amplifying=amplifying, variant=variant)

    def _damage(self, reaction, element, owner, cast_frame, *, owners=None, coefficient=None,
                snapshot=None, amplifying=None, variant=None):
        b = self.battle
        if not self.allowed_damage(reaction, element, owner):
            return None
        from gi_simulator.engine.resonance import cryo_buffs
        request = build_reaction_request(b.world, reaction, element, owners or {owner}, coefficient=coefficient,
                                         extra_buffs=cryo_buffs(b.world, b.elements.aura_names()))
        request.variant = variant
        if snapshot is not None:
            # Character offensive stats snapshot; target resistance is dynamic.
            from gi_simulator.engine.buff_usage import RESISTANCE_FIELDS, select_usages
            live = {c.source_id: c for c in request.contributors}
            request.contributors = [c.model_copy(deep=True) for c in snapshot.contributors]
            for c in request.contributors:
                current = live.get(c.source_id)
                if current is not None:
                    c.resistance = current.resistance
                    offensive = {key for u in c.buff_usages or () for key in u.values} - RESISTANCE_FIELDS
                    c.buff_usages = [*select_usages(c.buff_usages, offensive, timing='snapshot'),
                                    *select_usages(current.buff_usages, RESISTANCE_FIELDS)]
                for modifier in c.modifiers:
                    modifier.timing = 'snapshot'
        if amplifying:
            for c in request.contributors:
                c.amplifying_multiplier = amplifying_multiplier(amplifying, request.element, c.mastery, 0)
        prepared = prepare_reaction_damage(b.world, request)
        result = roll_reaction_damage(prepared.result, b.rng)
        effects = ActionEffects()
        prepared.commit(b.world, effects)
        b.add_damage(owner, reaction.value, result.amount, attribution=result.attribution,
                     expected_attribution=expected_reaction_attribution(result),
                     expected=result.expected, critical=result.critical_hit, cast_frame=cast_frame,
                     reaction=reaction.value, reaction_multiplier=result.breakdown.reaction_multiplier,
                     element=request.element.name.lower(),
                     buff_usages=[u.model_dump(mode='json') for c in result.contributions for u in c.buff_usages or ()],
                     reaction_damage=result.model_dump(mode='json'))
        observe_reaction_damage(b.world, owner, result, effects)
        self.drain(effects, owner)
        if reaction in (R.BLOOM, R.BURGEON, R.BURNING):
            # Output potential self-damage before recipient resistance/shields;
            # the single-enemy model has no player position or self aura.
            pre_res = sum(c.non_critical / c.resistance_multiplier for c in result.contributions)
            self.output('self_damage', owner, reaction=reaction.value,
                        base_damage=pre_res * (.05 if reaction != R.BURNING else 1), applied=False)
        return result

    def react(self, occurrence, owner, cast_frame):
        reaction = occurrence.reaction
        if reaction in (R.VAPORIZE, R.MELT, R.FREEZE, R.QUICKEN, R.AGGRAVATE, R.SPREAD):
            return
        if reaction == R.CRYSTALLIZE:
            self.battle.gate(0, 'crystallize', 60, inclusive=False)
            element = 'cryo' if occurrence.aura_element == 'frozen' else occurrence.aura_element
            self.battle.schedule(self.battle.frame + SHARD_SPAWN_DELAY, lambda: self.crystal(owner, element))
        elif reaction in (R.BLOOM, R.LUNAR_BLOOM):
            b = self.battle
            # 触发时决定核心种类：诳言之核窗口内的月绽放取代草原核与丰穰之核。
            deceit = reaction == R.LUNAR_BLOOM and b.frame < self.deceit_until
            b.schedule(b.frame + CORE_SPAWN_DELAY, lambda: self.create_core(owner, deceit=deceit))
            if reaction == R.LUNAR_BLOOM:
                self.generate_dew(owner)
        elif reaction in (R.HYPERBLOOM, R.BURGEON):
            # 核心在命中时已转化；伤害延后结算并按结算时的面板（gcsim）。
            b = self.battle
            delay = HYPERBLOOM_DELAY if reaction == R.HYPERBLOOM else BURGEON_DELAY
            b.schedule(b.frame + delay, lambda: self.damage(reaction, 'dendro', owner, cast_frame))
        elif reaction == R.ELECTRO_CHARGED:
            with live_stats(self.battle.world):
                snapshot = build_reaction_request(self.battle.world, reaction, 'electro', {owner})
            if self.ec is None:
                # 新感电：首跳在触发后 10 帧，之后从触发起第 70 帧开始每 60 帧一跳（gcsim TryAddEC）。
                # 首跳用触发时的所有权与面板；之后的跳伤用最后一次刷新的。
                b = self.battle
                self.ec = state = dict(owner=owner, snapshot=snapshot, cast=cast_frame)
                first = dict(state)
                b.schedule(b.frame + EC_FIRST_TICK_DELAY, lambda: self.ec_hit(first))
                b.schedule(b.frame + EC_FIRST_TICK_DELAY + EC_TICK_INTERVAL, lambda: self.ec_tick(state))
            else:
                # 进行中的感电被刷新时只更新所有权与面板，不额外跳伤。
                self.ec.update(owner=owner, snapshot=snapshot, cast=cast_frame)
        elif reaction == R.BURNING:
            with live_stats(self.battle.world):
                snapshot = build_reaction_request(self.battle.world, reaction, 'pyro', {owner})
            # 燃料耗尽后同帧重新触发的燃烧（未在进行中）重新计时，跳伤节奏与第 9 跳的跳过从新起点算（gcsim burningTickSrc）。
            if self.burning is None or not occurrence.ongoing:
                self.burning = dict(owner=owner, cast=cast_frame, snapshot=snapshot, ticks=0, application=-1000)
                state = self.burning
                self.battle.schedule(self.battle.frame + 15, lambda: self.burning_tick(state))
            else:
                self.burning.update(owner=owner, cast=cast_frame, snapshot=snapshot)
        elif reaction == R.LUNAR_CHARGED:
            self.start_cloud(owner, cast_frame)
        elif reaction == R.LUNAR_CRYSTALLIZE:
            self.crystallize_lunar(occurrence, owner, cast_frame)
        elif reaction == R.STELLAR_CONDUCT:
            self.start_field(owner)
        elif reaction == R.STELLAR_SWIRL:
            self.swirl_stellar(occurrence, owner, cast_frame)
        else:
            element = occurrence.aura_element if reaction == R.SWIRL else REACTIONS[reaction].element
            self.damage(reaction, element, owner, cast_frame)
            if reaction == R.SWIRL:
                self.battle.elements.spread(element, occurrence.consumed, owner, cast_frame)
            if reaction == R.SUPERCONDUCT:
                self.physical_shred(owner, 12)

    def physical_shred(self, owner, duration):
        self.battle.apply_effect(AppliedEffect(effect_id='reaction.superconduct',
            exclusive_group='reaction.physical_shred', strength=40, source_id=owner,
            target='enemy', duration=duration, origin=BuffOrigin(source='reaction', mechanism_id='reaction.superconduct'),
            buff=Buff(name='超导', elemental_resistance_shred={'none': 40})))

    def crystal(self, owner, element):
        """生成结晶晶片：护盾量按生成时的等级与元素精通锁定（gcsim）；超过上限时最早的晶片消失。"""
        b = self.battle
        i = b.ids.index(owner)
        snap = resolve_member_snapshot(b.world, i)
        base, bonus = crystallize_shield_parts(b.world.party[i].character.level, snap.stats['elemental_mastery'])
        shield = base * (1 + bonus / 100)
        if len(self.shards) == SHARD_LIMIT:
            self.remove_shard(min(self.shards), 'overflow')
        self.next_shard += 1
        shard = CrystallizeShard(self.next_shard, owner, element, shield, b.frame, b.frame + SHARD_PICKUP_DELAY,
                                 b.frame + SHARD_LIFETIME, base=base, mastery_bonus=bonus)
        self.shards[shard.identity] = shard
        self.output('crystallize_shard', owner, element=element, shield=shield,
                    matching_element_absorption=shield * 2.5, shield_duration_frames=SHARD_SHIELD_FRAMES,
                    expires=shard.expires, pickup_frame=shard.pickup, identity=shard.identity)
        b.schedule(shard.expires, lambda: self.remove_shard(shard.identity, 'expiry'))
        if b.config.auto_crystallize_pickup:
            b.schedule(shard.pickup, lambda: self.pick_up_shard(shard.identity))

    def remove_shard(self, identity, reason):
        shard = self.shards.pop(identity, None)
        if shard is not None:
            self.battle.log('reaction_construct', shard.owner, construct='crystallize_shard', operation=reason,
                            identity=identity, element=shard.element)

    def available_shards(self, element=None):
        """可拾取的晶片（按生成先后）；``element`` 为 None 或 'any' 时不限元素。"""
        frame = self.battle.frame
        return [s for s in sorted(self.shards.values(), key=lambda s: s.identity)
                if s.pickup <= frame < s.expires and element in (None, 'any', s.element)]

    def pick_up_shard(self, identity=None, element=None):
        """由当前场上角色拾取晶片（指定 ``identity``，否则取最早可拾取的一枚）：发出结晶护盾事件。

        护盾持续 15.1 秒（gcsim AddShieldKillShard），保护当前场上角色；元素精通加成作为这面护盾自身的护盾强效。
        返回是否拾取成功。
        """
        from gi_simulator.models.events import ShieldEvent
        b = self.battle
        candidates = self.available_shards(element)
        shard = next((s for s in candidates if identity is None or s.identity == identity), None)
        if shard is None:
            b.log('crystallize_pickup', None, picked_up=False, identity=identity, element=element)
            return False
        del self.shards[shard.identity]
        active = b.ids[b.world.active_index]
        self.output('crystallize_pickup', shard.owner, identity=shard.identity, element=shard.element,
                    shield=shard.shield, target_id=active, shield_duration_frames=SHARD_SHIELD_FRAMES)
        b.external(ShieldEvent(source_id=shard.owner, target_id=active, absorption=shard.base,
                               strength_bonus=shard.mastery_bonus, duration=SHARD_SHIELD_FRAMES / 60,
                               shield_type='crystallize', element=shard.element),
                   assumed=False)
        return True

    def create_core(self, owner, *, deceit=False):
        """生成草原核（绽放后 CORE_SPAWN_DELAY 帧）；丰穰之核按生成时的全队声明决定，诳言之核由触发时决定。"""
        b = self.battle
        if len(self.cores) == CORE_LIMIT:
            self.explode_core(min(self.cores), 'overflow')
        self.next_core += 1
        lifetime = None if deceit else self.bountiful_lifetime(owner)
        # expires 为爆炸伤害帧；核心在此之前 CORE_BURST_DELAY 帧消失（丰穰之核的寿命同样计到迸发）。
        core = DendroCore(self.next_core, owner, b.frame, b.frame + (lifetime or CORE_LIFETIME + CORE_BURST_DELAY),
                          bountiful=lifetime is not None, deceit=deceit)
        self.cores[core.identity] = core
        b.log('reaction_construct', owner, construct='dendro_core', operation='create', **core.__dict__)
        b.schedule(core.expires - CORE_BURST_DELAY, lambda: self.explode_core(core.identity, 'expiry'))

    def remove_core(self, identity):
        core = self.cores.pop(identity, None)
        # Per-target ICD belongs to the construct and must not leak indefinitely.
        if core is not None:
            for key in list(self.system.icd):
                if len(key) == 3 and key[2] == ('core', identity):
                    del self.system.icd[key]
        return core

    def explode_core(self, identity, reason):
        """核心消失（到期或被挤掉），CORE_BURST_DELAY 帧后造成绽放伤害（gcsim）。"""
        core = self.remove_core(identity)
        if core is None:
            return
        b = self.battle
        b.log('reaction_construct', core.owner, construct='dendro_core', operation=reason, identity=identity)
        if core.deceit:
            return  # 诳言之核无法迸发
        b.schedule(b.frame + CORE_BURST_DELAY, lambda: self.damage(
            R.BLOOM, 'dendro', core.owner, core.created, variant='bountiful' if core.bountiful else None))

    def rupture_cores(self, owner):
        """令现有草原核立即迸发（卡维），返回数量；丰穰之核与诳言之核不受影响。
        gcsim 把核心的剩余寿命改为 1 帧：下一帧消失，再过 CORE_BURST_DELAY 帧造成伤害。"""
        b = self.battle
        cores = [c for c in self.cores.values() if not c.bountiful and not c.deceit]
        for core in cores:
            b.schedule(b.frame + 1, lambda identity=core.identity: self.explode_core(identity, 'rupture'), priority=0)
        return len(cores)

    def bountiful_lifetime(self, owner):
        """全队声明的丰穰之核寿命（帧）；None 表示生成普通草原核。"""
        from gi_simulator.skills.runtime import party_handlers
        world = self.battle.world
        values = [h.bloom_core_lifetime(world, owner) for h in party_handlers(world, 'bloom_core_lifetime')
                  if h.bloom_core_lifetime is not None]
        values = [v for v in values if v is not None]
        return min(values) if values else None

    def deceive_cores(self, owner, duration):
        """把现有草原核（含丰穰之核）转为诳言之核，并在 ``duration`` 帧内让月绽放改为生成诳言之核（奈芙尔突破一）。"""
        b = self.battle
        self.deceit_until = max(self.deceit_until, b.frame + duration)
        for core in self.cores.values():
            if not core.deceit:
                core.deceit, core.bountiful = True, False
                b.log('reaction_construct', owner, construct='dendro_core', operation='deceive', identity=core.identity)

    def absorb_cores(self, owner, limit=None):
        """``owner`` 吸收诳言之核（按生成先后，至多 ``limit`` 枚）；单目标模型里都在吸收范围内，返回吸收的数量。"""
        taken = sorted(i for i, c in self.cores.items() if c.deceit)[:limit]
        for identity in taken:
            self.remove_core(identity)
            self.battle.log('reaction_construct', owner, construct='dendro_core', operation='absorb', identity=identity)
        return len(taken)

    def transform_cores(self, identities, element, owner, cast_frame, damage_type=None):
        if element not in ('pyro', 'electro'):
            return
        reaction = R.BURGEON if element == 'pyro' else R.HYPERBLOOM
        for identity in identities:
            if identity in self.cores and (self.cores[identity].bountiful or self.cores[identity].deceit):
                continue  # 丰穰之核、诳言之核不能触发超绽放与烈绽放
            core = self.remove_core(identity)
            if core is None:
                continue
            self.battle.log('reaction_construct', owner, construct='dendro_core', operation=reaction.value,
                            identity=identity, creator=core.owner)
            self.system.publish(Occurrence(reaction, 'dendro', contributors={owner}), owner, cast_frame,
                                damage_type=damage_type)

    def coexist(self):
        return self.gauge.amount('hydro') > 0 and self.gauge.amount('electro') > 0 and not self.gauge.frozen

    def ec_tick(self, state):
        """周期跳伤：感电仍在进行且水雷共存才结算，之后 60 帧再跳（gcsim nextECTick）。"""
        if self.ec is not state:
            return
        if not self.coexist():
            self.ec = None
            return
        self.ec_hit(state)
        self.battle.schedule(self.battle.frame + EC_TICK_INTERVAL, lambda: self.ec_tick(state))

    def ec_hit(self, attack):
        """一次感电伤害。首跳不再检查感电是否仍在进行（gcsim 首跳是已排队的攻击）。
        造成伤害时水雷仍共存，则 6 帧后水雷各消耗 0.4U（gcsim waneEC）。"""
        result = self.damage(R.ELECTRO_CHARGED, 'electro', attack['owner'], attack['cast'], snapshot=attack['snapshot'])
        if result is not None and self.coexist():
            self.battle.schedule(self.battle.frame + EC_WANE_DELAY, self.ec_wane)

    def ec_wane(self):
        self.gauge.consume('hydro', .4)
        self.gauge.consume('electro', .4)
        self.reconcile()

    def watch_ec(self):
        """水或雷自然衰减耗尽的那一帧结束感电，之后的触发是新的感电（gcsim 每帧衰减检查 ecTickSrc）。"""
        b = self.battle
        version = b.version(('reaction', 'ec_watch'))
        expiry = min(self.gauge.values[e]['expires'] for e in ('hydro', 'electro'))
        def check():
            if b.versions.get(('reaction', 'ec_watch')) == version and self.ec is not None and not self.coexist():
                self.ec = None
        b.schedule(max(expiry, b.frame), check)

    def burning_tick(self, state):
        if self.burning is not state:
            return
        if not self.gauge.burning or not self.gauge.burning_fuel:
            self.burning = None
            return
        b = self.battle
        state['ticks'] += 1
        if state['ticks'] != 9:
            self.damage(R.BURNING, 'pyro', state['owner'], state['cast'], snapshot=state['snapshot'])
            if b.frame - state['application'] >= 120:
                state['application'] = b.frame
                self.system.apply_secondary('pyro', 1, state['owner'], state['cast'])
        b.schedule(b.frame + 15, lambda: self.burning_tick(state))

    def start_cloud(self, owner, cast_frame):
        b = self.battle
        if self.cloud is None:
            self.cloud = dict(owner=owner, cast=cast_frame, expires=b.frame + LUNAR_CLOUD_LIFETIME)
            state = self.cloud
            b.schedule(b.frame + LUNAR_CLOUD_FIRST_TICK, lambda: self.cloud_tick(state))
        else:
            self.cloud.update(owner=owner, cast=cast_frame, expires=b.frame + LUNAR_CLOUD_LIFETIME)
        self.expiry('cloud', self.cloud)
        b.log('reaction_construct', owner, construct='thundercloud', operation='refresh', expires=self.cloud['expires'])

    def cloud_tick(self, state):
        b = self.battle
        if self.cloud is not state or b.frame >= state['expires']:
            return
        if self.coexist() and b.ready(0, 'lunar_cloud_damage'):
            owners = self.gauge.sources('hydro') | self.gauge.sources('electro')
            self.damage(R.LUNAR_CHARGED, 'electro', state['owner'], state['cast'], owners=owners)
            self.gauge.consume('hydro', .4)
            self.gauge.consume('electro', .4)
            b.gate(0, 'lunar_cloud_damage', LUNAR_CLOUD_STRIKE_GATE, inclusive=True)
            # 额外雷击：同一批贡献者，36 帧后，不消耗元素量（gcsim）。
            self.maybe_extra_hit(R.LUNAR_CHARGED, lambda: self.damage(
                R.LUNAR_CHARGED, 'electro', state['owner'], state['cast'], owners=owners), LUNAR_CLOUD_EXTRA_DELAY)
        b.schedule(b.frame + 6, lambda: self.cloud_tick(state))

    def expiry(self, name, state):
        b = self.battle
        version = b.version(('reaction_expiry', name))
        def expire():
            if b.versions.get(('reaction_expiry', name)) != version or getattr(self, name) is not state:
                return
            setattr(self, name, None)
            if name == 'moondrift':
                object.__setattr__(b.world, 'moondrift', False)
            b.log('reaction_construct', state['owner'], construct=name, operation='expire')
        b.schedule(state['expires'], expire, priority=0)

    def generate_dew(self, owner):
        b = self.battle
        if self.context.verdant_dew + self.dew_pending >= 3:
            return
        self.dew_pending += 1
        self.dew_end = max(self.dew_end, b.frame) + self.dew_interval()
        def fill():
            self.dew_pending -= 1
            self.context.verdant_dew = min(3, self.context.verdant_dew + 1)
            self.output('verdant_dew', owner, operation='generate', amount=self.context.verdant_dew)
        b.schedule(self.dew_end, fill)

    def dew_interval(self):
        """草露生成间隔（帧）：全队 ``verdant_dew_speed`` 声明的获取速度提升取最大值（如奈芙尔四命 +25%）。"""
        from gi_simulator.skills.runtime import party_handlers
        world = self.battle.world
        bonuses = [h.verdant_dew_speed(world) for h in party_handlers(world, 'verdant_dew_speed')
                   if h.verdant_dew_speed is not None]
        bonus = max([v for v in bonuses if v] or [0])
        return round(VERDANT_DEW_INTERVAL / (1 + bonus))

    def consume_resource(self, amount, *, owner=None):
        if type(amount) is not int or amount < 0 or amount > self.context.dew:
            raise ValueError('Invalid Verdant Dew consumption')
        verdant = min(amount, self.context.verdant_dew)
        self.context.verdant_dew -= verdant
        self.context.moonridge_dew -= amount - verdant
        self.output('verdant_dew', owner or self.battle.ids[self.battle.world.caster_index],
                    operation='consume', consumed=amount, amount=self.context.verdant_dew,
                    moonridge=self.context.moonridge_dew)

    def add_verdant_dew(self, owner):
        """立即获得一枚草露（至多 3 枚，不经过月绽放的生成队列，如奈芙尔突破二蛇行）；返回是否获得。"""
        if self.context.verdant_dew >= 3:
            return False
        self.context.verdant_dew += 1
        self.output('verdant_dew', owner, operation='generate', amount=self.context.verdant_dew)
        return True

    def add_moonridge_dew(self, owner):
        """获得一枚山月草露（至多 3 枚）；返回是否获得。"""
        if self.context.moonridge_dew >= 3:
            return False
        self.context.moonridge_dew += 1
        self.output('moonridge_dew', owner, operation='generate', amount=self.context.moonridge_dew)
        return True

    def extra_hit_chance(self, reaction):
        from gi_simulator.skills.runtime import party_handlers
        world = self.battle.world
        return max([h.reaction_extra_hit(world, reaction) for h in party_handlers(world, 'reaction_extra_hit')
                    if h.reaction_extra_hit is not None] or [0])

    def maybe_extra_hit(self, reaction, strike, delay):
        """按全队声明的概率追加一次攻击（不消耗元素量）；``strike`` 为结算一次伤害的回调。"""
        chance = self.extra_hit_chance(reaction)
        if chance > 0 and self.battle.rng.random() < chance:
            self.battle.log('reaction_construct', self.battle.ids[0], construct=reaction.value, operation='extra_hit',
                            delay=delay)
            self.battle.schedule(self.battle.frame + delay, strike)

    def crystallize_lunar(self, occurrence, owner, cast_frame):
        b = self.battle
        if self.moondrift is None:
            self.moondrift = dict(owner=owner, count=0, contributors=set(), expires=b.frame + MOONDRIFT_LIFETIME)
            self.expiry('moondrift', self.moondrift)
            # 月笼是岩元素创造物（gcsim 一次生成 3 个）：坚定之岩与计数岩造物的效果（如叶洛亚的夜莺之歌）读取。
            object.__setattr__(b.world, 'moondrift', True)
            self.lifecycle('moondrift_created', owner, R.LUNAR_CRYSTALLIZE)
            b.bindings.party('on_construct', owner, 'moondrift')
        state = self.moondrift
        state['owner'] = owner
        state['count'] = min(6, state['count'] + 1)
        state['contributors'].update(occurrence.contributors)
        if state['count'] >= 3 and b.ready(0, 'moondrift_harmony'):
            state['count'] -= 3
            contributors = set(state['contributors'])
            state['contributors'].clear()
            self.moondrift_harmony(owner, cast_frame, contributors)

    def moondrift_harmony(self, owner, cast_frame, contributors):
        """月笼谐奏：刷新月笼持续时间，37 帧共享间隔，按 ``MOONDRIFT_HIT_FRAMES`` 排入月结晶攻击（贡献者为
        ``contributors``）。反应计数满 3 时调用；角色效果也可直接触发（如莉奈娅二命），此时不消耗计数。
        没有月笼或处于共享间隔内时不触发，返回是否触发。"""
        b = self.battle
        state = self.moondrift
        if state is None or b.frame >= state['expires'] or not b.ready(0, 'moondrift_harmony'):
            return False
        state['expires'] = b.frame + MOONDRIFT_LIFETIME
        self.expiry('moondrift', state)
        b.gate(0, 'moondrift_harmony', 37, inclusive=False)
        # 月笼谐奏通知（gcsim OnMoondriftHarmony，在谐奏攻击排入之前），如兹白突破一。
        self.lifecycle('moondrift_harmony', owner, R.LUNAR_CRYSTALLIZE)
        for delay in MOONDRIFT_HIT_FRAMES:
            def strike():
                if self.moondrift is state:
                    self.damage(R.LUNAR_CRYSTALLIZE, 'geo', owner, cast_frame, owners=contributors)
            b.schedule(b.frame + delay, strike)
            # 每次谐奏攻击可能额外进行一次（同帧，gcsim）。
            self.maybe_extra_hit(R.LUNAR_CRYSTALLIZE, strike, delay)
        b.log('reaction_construct', owner, construct='moondrift', operation='harmony', contributors=sorted(contributors))
        return True

    def start_field(self, owner):
        b = self.battle
        if self.field is None:
            self.field = dict(owner=owner, recorded=0, stacks=0, expires=b.frame + POLESTAR_LIFETIME)
            self.field_tick(self.field)
        else:
            self.field['expires'] = b.frame + POLESTAR_LIFETIME
        self.expiry('field', self.field)

    def field_tick(self, state):
        b = self.battle
        if self.field is not state or b.frame >= state['expires']:
            return
        count = state['recorded']
        state.update(stacks=count, recorded=0)
        self.conduct_multiplier = 1 if not count else 1.4 + .05 * count
        self.conduct_until = b.frame + POLESTAR_INTERVAL + 1
        duration = (POLESTAR_INTERVAL + 1) / 60
        self.physical_shred(state['owner'], duration)
        for i, member in enumerate(b.world.party):
            b.apply_effect(AppliedEffect(effect_id='reaction.polestar', source_id=state['owner'],
                target='member', target_index=i, duration=duration,
                origin=BuffOrigin(source='reaction', mechanism_id='reaction.polestar'),
                buff=Buff(name='极星辉域', elemental_damage_bonus={
                    'cryo': 20 if not count else 28 + count, 'electro': 20 if not count else 28 + count})))
        self.enter_radiance(R.STELLAR_CONDUCT, POLESTAR_INTERVAL + 1)
        b.log('reaction_construct', state['owner'], construct='polestar', operation='buff_update', stacks=count)
        b.schedule(b.frame + POLESTAR_INTERVAL, lambda: self.field_tick(state))

    def record_application(self, element, units, owner):
        if units <= 0:
            return
        b = self.battle
        if self.field and element in ('cryo', 'electro') and b.ready(owner, 'polestar_record'):
            self.field['recorded'] = min(12, self.field['recorded'] + 1)
            # gcsim AddStatus 6 帧，StatusIsActive 判断。
            b.gate(owner, 'polestar_record', 6, inclusive=True)

    def direct_coefficient(self, reaction):
        if reaction == R.STELLAR_CONDUCT and self.battle.frame < self.conduct_until:
            return self.conduct_multiplier
        return None

    def enter_radiance(self, reaction, duration):
        b = self.battle
        for owner in b.ids:
            eligible = self.context.radiance.get(owner, {R.STELLAR_CONDUCT, R.STELLAR_SWIRL})
            if reaction not in eligible:
                continue
            old = self.radiance.get(owner)
            if old and old['reaction'] == R.STELLAR_CONDUCT and reaction == R.STELLAR_SWIRL:
                continue
            extended = self.lifecycle('radiance_entered', owner, reaction, duration)
            state = dict(reaction=reaction, expires=b.frame + extended)
            self.radiance[owner] = state
            self.sync_radiance()
            def expire(owner=owner, state=state):
                if self.radiance.get(owner) is state:
                    del self.radiance[owner]
                    self.sync_radiance()
            b.schedule(state['expires'], expire, priority=0)
            b.log('radiance', owner, reaction=reaction.value, expires=state['expires'])

    def sync_radiance(self):
        object.__setattr__(self.battle.world, 'radiance', {k: v['reaction'] for k, v in self.radiance.items()})

    def swirl_stellar(self, occurrence, owner, cast_frame):
        b = self.battle
        if self.vortex is None:
            self.vortex = dict(owner=owner, cast=cast_frame, count=0, contributors=set(), expires=b.frame + VORTEX_LIFETIME)
            state = self.vortex
            self.lifecycle('vortex_created', owner, R.STELLAR_SWIRL)
            b.schedule(state['expires'], lambda: self.detonate(state))
        state = self.vortex
        state.update(owner=owner, cast=cast_frame, count=state['count'] + 1)
        state['contributors'].update(occurrence.contributors)
        # gcsim queueStellarSwirl 先给全队加辉映·星扩散状态，再按各贡献者的面板计算本次星扩散伤害：
        # 读辉映状态的效果（如凝雪沉心）在触发辉映的这一次星扩散里就已生效。
        self.enter_radiance(R.STELLAR_SWIRL, 480)
        self.damage(R.STELLAR_SWIRL, 'anemo', owner, cast_frame, owners=occurrence.contributors, coefficient=.75)
        b.log('reaction_construct', owner, construct='stellar_vortex', operation='grow', count=state['count'],
              expires=state['expires'], contributors=sorted(state['contributors']))
        if state['count'] >= 6:
            self.detonate(state)

    def detonate(self, state):
        if self.vortex is not state:
            return
        self.vortex = None
        owner = state['owner']
        # Role-specific afterglow is active for the explosion's modifiers.
        self.lifecycle('vortex_detonated', owner, R.STELLAR_SWIRL)
        def damage(occurrences):
            amp = next((r.reaction for r in occurrences if r.reaction == R.MELT), None)
            self.damage(R.STELLAR_SWIRL, 'cryo', owner, state['cast'], owners=state['contributors'],
                        coefficient=3 if state['count'] >= 3 else 2, amplifying=amp)
        self.system.apply_secondary('cryo', 1, owner, state['cast'], deal_damage=damage)
        self.battle.log('reaction_construct', owner, construct='stellar_vortex', operation='detonate', count=state['count'])

    def reconcile(self):
        if self.ec is not None:
            if not self.coexist():
                self.ec = None
            else:
                self.watch_ec()
        if self.burning is not None and (not self.gauge.burning or not self.gauge.burning_fuel):
            self.burning = None
            self.gauge.burning = self.gauge.burning_fuel = 0

    def on_cast(self, execution):
        b = self.battle
        if execution.background or self.context.moonsign_level < 2:
            return
        key = getattr(execution.action, 'key', '')
        dtype = getattr(execution.action, 'damage_type', None)
        if key not in ('skill', 'skill_hold', 'burst') and dtype not in ('skill', 'burst'):
            return
        # gcsim 在任何角色施放战技或爆发时都重置刷新链（月兆角色施放时不提供新的加成，原加成的数值就此不再刷新）。
        version = b.version(('reaction', 'moonsign_gleam'))
        if execution.actor in self.context.moonsign_members:
            return
        caster = b.ids.index(execution.actor)
        bonus = self.gleam_bonus(caster)
        end = b.frame + GLEAM_DURATION_FRAMES
        self.apply_gleam(bonus, GLEAM_DURATION_FRAMES)
        # gcsim 每 60 帧按施放者当前属性重新计算加成（如芙宁娜的静水流涌之辉叠层后生命值提高），持续时间不变。
        current = {'bonus': bonus}

        def refresh():
            if b.versions.get(('reaction', 'moonsign_gleam')) != version or b.frame >= end:
                return
            value = self.gleam_bonus(caster)
            if value != current['bonus']:
                current['bonus'] = value
                self.apply_gleam(value, end - b.frame)
            b.schedule(b.frame + GLEAM_REFRESH_FRAMES, refresh)
        b.schedule(b.frame + GLEAM_REFRESH_FRAMES, refresh)

    def gleam_bonus(self, index):
        """「月兆·满辉」：非月兆角色施放战技或爆发时，按其属性提供的月曜反应伤害提升（小数，至多 36%）。"""
        world = self.battle.world
        stats = resolve_member_snapshot(world, index).stats
        element = world.party[index].character.element.name.lower()
        stat, factor = (('hp', .000006) if element == 'hydro' else ('defense', .0001) if element == 'geo'
                        else ('elemental_mastery', .000225) if element in ('anemo', 'dendro') else ('attack', .00009))
        return min(.36, stats[stat] * factor)

    def apply_gleam(self, bonus, frames):
        b = self.battle
        # Shared source identity implements latest-cast replacement, not max.
        for i in range(len(b.ids)):
            b.apply_effect(AppliedEffect(effect_id='reaction.moonsign', source_id=b.ids[0],
                target='member', target_index=i, duration=frames / 60,
                origin=BuffOrigin(source='moonsign', mechanism_id='reaction.moonsign_gleam'),
                buff=Buff(name='月兆·满辉', reaction_modifiers=[ReactionModifier(
                    reactions={R.LUNAR_CHARGED, R.LUNAR_BLOOM, R.LUNAR_CRYSTALLIZE}, damage_bonus=bonus * 100)])))

    def snapshot(self):
        def encode(value):
            if isinstance(value, dict):
                return {str(k): encode(v) for k, v in value.items() if k != 'snapshot'}
            if isinstance(value, set):
                return sorted(value)
            return value.value if isinstance(value, R) else value
        return dict(rules_version=RULES_VERSION, context=self.context.model_dump(mode='json'),
                    gauges=self.gauge.snapshot(), cores=[c.__dict__.copy() for c in self.cores.values()],
                    shards=[s.__dict__.copy() for s in self.shards.values()],
                    verdant_dew_pending=self.dew_pending, moonridge_dew=self.context.moonridge_dew,
                    **{name: encode(getattr(self, name)) for name in
                       ('ec', 'burning', 'cloud', 'field', 'vortex', 'moondrift', 'radiance')})
