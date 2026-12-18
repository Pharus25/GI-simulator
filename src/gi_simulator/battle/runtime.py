"""Deterministic frame scheduler over the existing atomic combat reducers."""
from __future__ import annotations
import heapq
import math
import random
from dataclasses import dataclass, field
from gi_simulator.models.battle import (BattleRequest, BattleResult, BattleLog, ActionCommand, Wait, Swap, ActionTiming,
                                       PickUpCrystallize, AttachmentConfig, BurstEnergy)
from .timing import DEFAULT_PARTICLE_DELAY_FRAMES
from .rotation import expand, InstructionError
from .timing import resolve_timing, category, PLAIN_WALK, split_action, attack_speed_adjust, can_queue_after
from gi_simulator.skills.plunge import PARAM as PLUNGE_PARAM, collision_enabled, collision_key
from gi_simulator.models.actions import ActionRequest, ActionEffects, SkillAction, HitContext, AppliedEffect
from gi_simulator.models.skill import Skill
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.extensions.registry import character_registration
from gi_simulator.engine.actions import _resolve_damage_phase, _resolve_healing_phase, _settle_healing_phase, _dispatch_hook, _finalize_action
from gi_simulator.engine.effects import apply_effects_in_place, apply_equipment_changes
from gi_simulator.engine.health import sync_health

SWAP_COOLDOWN_FRAMES=60  # gcsim SwapCDFrames
# activate() 写入 world 的动作上下文字段
ACTIVATION_FIELDS=('action','caster_index','hit','hit_contexts','followup','cast_type','incoming_damage','incoming_element','combat_events',
                   'character_inputs','equipment_inputs','stat_snapshot')


@dataclass
class Execution:
    command: ActionCommand
    action: object
    actor: int
    timing: ActionTiming
    start: int
    path: str
    effects: ActionEffects | None = None
    cursors: dict = field(default_factory=dict)
    health_events: list = field(default_factory=list)
    cancelled: bool = False
    background: bool = False
    inputs: dict = field(default_factory=dict)
    remaining: int = 0
    finished: bool = False
    snapshot: object = None  # StatSnapshot for 锁面板 actions (e.g. a snapshotted periodic tick)
    # 按时间轴数据（ActionTiming.snapshot_frame / hit_snapshot_frames）冻结的面板：{伤害段索引: StatSnapshot}；
    # ``snapshot`` 已设置时（持续效果或适配器 freeze_stats）以它为准。
    hit_snapshots: dict = field(default_factory=dict)
    last_snapshot: object = None  # 最近一次按数据冻结的面板，供本动作的治疗沿用

    def frozen(self):
        """本动作当前锁定的面板（适配器 / 持续效果的优先，其次是按数据最近一次冻结的）；未锁定时为 None。"""
        return self.snapshot or self.last_snapshot
    period_effect: object = None  # PeriodicEffect for a periodic tick; re-checked when the tick takes effect

from .adapters import Timeline
from .constructs import ConstructRegistry
from .context import BattleBindings
from .aura import ElementalSystem

class Battle:
    def __init__(self, request):
        self.config=request.model_copy(deep=True)
        if self.config.profile is not None:
            from .timing import merge_timings
            selected=self.config.timing_profiles[self.config.profile]
            self.config.timing_profile={key:merge_timings(('selected',selected.get(key)),('direct',self.config.timing_profile.get(key)))[0]
                for key in selected.keys() | self.config.timing_profile.keys()}
        self.result=BattleResult(seed=request.seed,damage_mode=request.damage_mode)
        self.log_mode=request.log_mode or ('full' if request.detailed_log else 'none')
        self.result.character_names={m.character.id:m.character.name for m in request.party}
        self.rng=random.Random(request.seed)
        self.frame=0; self.sequence=0; self.queue=[]; self.processed=0; self.path=''; self.round=0
        self.stack_windows={}; self.versions={}; self.deadlines={}; self.cooldowns={}; self.recharges={}; self.gates={}; self.periods={}
        self.elements=ElementalSystem(self)
        self.hit_target=0
        self.enemy_hp=request.enemy.hp
        self.enemy_max_hp=request.enemy.hp
        self.extra_hp=[enemy.hp for enemy in request.extra_enemies]
        self.extra_max=list(self.extra_hp)
        self.constructs=ConstructRegistry(self)
        self.normal={}
        self.last_action_path='rotation'; self.last_kind={}
        # 全队最近一次前台动作的指令键（切人记为 swap），按 gcsim 的 Player.LastAction 判断冲刺后的跳跃。
        self.last_command=''
        # gcsim_wait：上一动作最早可取消的绝对帧；None 表示下一次 wait 从当前帧往后加。
        self.can_queue_frame=None
        self.pending=None; self.starting_params={}; self.starting_next=''; self.round_start=0; self.round_damage=0
        self.ids=[m.character.id for m in self.config.party]
        self.world=ActionRequest(party=self.config.party,action=Skill(name='initialize',multiplier=0,element='none'),
            enemy=self.config.enemy,active_index=request.active_index,elemental_resonance=request.elemental_resonance,
            auto_moonsign=request.auto_moonsign,ignore_burst_energy=request.ignore_burst_energy,
            character_states=self.config.character_states,equipment_states=self.config.equipment_states)
        from gi_simulator.engine.resonance import active_resonances,cooldown_factor,NAMES
        self.cooldown_factor=cooldown_factor(self.world.party,request.elemental_resonance)
        self.electro_resonance_frame=None  # 强能之雷上次产球的帧
        from .shields import ShieldSystem
        self.shields=ShieldSystem(self)  # 护盾登记、到期与受击吸收
        self.swap_ready_frame=0  # 切人冷却：换人完成后 SWAP_COOLDOWN_FRAMES 帧内不能再切（gcsim 同）
        resonances=active_resonances(self.world.party,request.elemental_resonance)
        if resonances:
            self.assume('Elemental resonance: '+', '.join(f'{NAMES[e]} ({e})' for e in sorted(resonances))+'.')
        from gi_simulator.engine.health import initialize_health
        self.world=initialize_health(self.world)
        for owner,state in request.health_states.items(): self.world.health_states[owner]=state.model_copy(deep=True)
        self.bindings=BattleBindings(self)
        for owner in self.ids: self.bindings.call(owner,'initialize',owner in request.character_states)
        self.timeline=Timeline(self)
        self.elements.initialize()
        for member in self.world.party:
            maximum=self.energy_max(member.character.id)
            state=self.world.equipment_states.setdefault(member.character.id,EquipmentState())
            if state.energy is None: state.energy=maximum or 0
            if state.energy>maximum:raise ValueError(f'Initial energy exceeds {maximum:g} for {member.character.name}')
        sync_health(self.world)
        for member in self.world.party:
            for buff in list(member.buffs):
                if isinstance(buff,AppliedEffect):self.apply_effect(buff)
        for event in request.external_events:
            self.schedule(event.frame,lambda e=event.event:self.external(e),path='external_events')
        if request.external_events:
            self.assume('External combat events are user-supplied inputs; their occurrence is not inferred.')
        if request.enemy.hp is None and not request.extra_enemies:
            self.assume('Single target, no death, no enemy particles, no stamina, displacement or hitlag; 60 fps.')
        else:
            self.assume('No enemy particles, no stamina, displacement or hitlag; 60 fps.')
        if request.gcsim_frame_order:
            self.assume('gcsim_frame_order: reactions commit immediately; unreacted auras apply after other events on that frame.')
        if request.gcsim_wait:
            self.assume('gcsim_wait: wait counts from the previous action\'s earliest cancel frame.')
        if request.enemy.hp is not None:
            self.assume('Primary enemy HP is tracked; damage that reduces it to 0 defeats that enemy.')
        if request.extra_enemies:
            self.assume('Extra enemies take Swirl hits and the absorbed element; direct hits stay on the primary enemy.')
        from .nightsoul import NightsoulBurst
        from .attack_energy import AttackEnergy
        if request.ignore_burst_energy:
            self.assume('Elemental Bursts ignore their energy requirement (ignore_burst_energy).')
        self.nightsoul=NightsoulBurst(self)
        self.attack_energy=AttackEnergy(self)
        from gi_simulator.engine.member_stats import member_panel
        # 在副本上读取，避免面板查询创建的状态槽影响战斗。
        world=self.world.model_copy(deep=True)
        self.result.panels={m.character.id:member_panel(world,i) for i,m in enumerate(world.party)}

    def assume(self,message):
        if message not in self.result.assumptions: self.result.assumptions.append(message)

    def log(self,kind,actor=None,**details):
        self.sequence+=1
        if self.log_mode=='full' or (self.log_mode=='attacks' and kind=='damage'):
            self.result.logs.append(BattleLog(frame=self.frame,sequence=self.sequence,kind=kind,actor=actor,
                path=self.path,rotation=self.round,details=details))

    def schedule(self,frame,callback,priority=1,path=None):
        frame=math.ceil(frame)
        if frame<self.frame: raise ValueError(f'Cannot schedule past event at frame {frame}')
        self.sequence+=1
        heapq.heappush(self.queue,(frame,priority,self.sequence,callback,self.path if path is None else path))
        if len(self.queue)>self.config.max_events: raise ValueError('Event queue exceeds max_events')

    def advance(self,target,*,inclusive=True):
        """Process queued events up to ``target`` (``inclusive=False``: only those before it) and move to ``target``."""
        target=math.ceil(target)
        if target<self.frame: raise ValueError(f'Start frame {target} precedes allowed frame {self.frame}')
        if target>self.config.max_frames: raise ValueError('Battle exceeds max_frames')
        previous=self.path
        while self.queue and (self.queue[0][0]<=target if inclusive else self.queue[0][0]<target):
            frame,_,_,callback,path=heapq.heappop(self.queue)
            self.elements.advance(frame)
            self.frame=frame; self.path=path; self.processed+=1
            if self.processed>self.config.max_events: raise ValueError('Battle exceeds max_events')
            # Capture provenance in every mode. Filtering happens in log(), so
            # enabling a view cannot change source metadata or queue sequence.
            from gi_simulator.engine.action_log import TraceCollector,trace_scope
            # Only the full log shows trace entries; other modes count the mechanism logs they would add.
            collector=TraceCollector(context=self.world,keep_entries=self.log_mode=='full')
            before={k:v.model_dump(mode='json') for k,v in self.world.character_states.items()}
            try:
                with trace_scope(collector):callback()
            finally:
                # A stat snapshot belongs to one action execution; never leak it into later callbacks.
                object.__setattr__(self.world,'stat_snapshot',None)
            for entry in collector.entries:
                if entry.mechanism_id and entry.status=='triggered':
                    self.log('mechanism',entry.details.get('owner_id'),trace=entry.model_dump(mode='json'))
            self.sequence+=collector.mechanism_triggers
            for owner,state in self.world.character_states.items():
                after=state.model_dump(mode='json')
                if before.get(owner)!=after:self.log('state_change',owner,before=before.get(owner),after=after)
        self.elements.advance(target)
        self.frame=target; self.path=previous

    def attack_speed(self,actor):
        # Configured attack speed plus adapter bonuses (e.g. 金流监督), capped at 60% as gcsim; read when an action starts.
        return min(.6,self.config.attack_speed.get(actor,0)+self.bindings.attack_speed(actor))
    def ready(self,owner,key): return self.frame>=self.gates.get((owner,key),-1)
    def gate(self,owner,key,frames,*,inclusive):
        """Lock ``key`` for ``frames`` frames. ``inclusive``: the expiry frame itself is still locked."""
        self.gates[owner,key]=self.frame+math.ceil(frames)+(1 if inclusive else 0)

    def state_event(self,event):
        """Keep the existing explicit state-event entry point."""
        self.timeline.state_event(event)

    def activate(self,execution,snapshot=None):
        w=self.world
        # Atomic action context replacement; party/state objects remain shared.
        for key,value in dict(action=execution.action,caster_index=self.ids.index(execution.actor),
            hit=execution.command.hit,hit_contexts=None,followup=None,cast_type=None,
            incoming_damage=execution.command.incoming_damage,incoming_element=execution.command.incoming_element,combat_events=[],
            character_inputs=dict(execution.inputs),equipment_inputs={},
            stat_snapshot=execution.snapshot or snapshot).items():
            object.__setattr__(w,key,value)
        self.bindings.party('prepare_inputs',execution)

    def resolve_action(self,command,actor,background=False):
        if not isinstance(command.action,str): return command.action.model_copy(deep=True)
        registration=character_registration(actor); key,params=split_action(command.action)
        state=self.world.character_states.get(actor)
        prior=self.normal.get(actor)
        if key=='normal':
            adapter=self.bindings.adapter(actor)
            count=adapter.normal_count_for(state) if adapter.normal_count_for is not None else adapter.normal_count
            previous,last=self.normal.get(actor,(0,-1000))
            n=(previous%count)+1 if self.frame-last<90 else 1
            self.normal[actor]=(n,self.frame)
            key=f'normal_attack_{n}'
        adapter=self.bindings.adapter(actor)
        if key!='normal' and not background:
            if 'normal_attack_' in key and key[-1:].isdigit():
                self.normal[actor]=(int(key[-1]),self.frame)
            elif actor in self.normal and (key in adapter.combo_keys
                    or (adapter.keep_combo is not None and adapter.keep_combo(state,key))):
                # The combo continues after this action (e.g. 莱欧斯利的战技与冲刺): keep the count, restart the window.
                self.normal[actor]=(self.normal[actor][0],self.frame)
            else:self.normal.pop(actor,None)
        if adapter.resolve_action is not None:
            resolved=adapter.resolve_action(state,key)
            if resolved in adapter.uncounted_keys and 'normal_attack_' in key and not background:
                if prior is None: self.normal.pop(actor,None)
                else: self.normal[actor]=prior
            key=resolved
        # 下落动作的 collision（下坠期间伤害）由引擎统一处理（skills/plunge.py），不需要角色声明。
        unknown=set(params)-set(adapter.action_params.get(key,()))-({PLUNGE_PARAM} if collision_key(key) else set())
        if unknown:
            raise ValueError(f'{registration.key}.{key} does not accept parameters: {", ".join(sorted(unknown))}')
        return SkillAction(character_key=registration.key,character_id=actor,key=key,level=command.level,params=params)

    def start_action(self,command,template=None,background=False,inputs=None,snapshot=None,period_effect=None,next_category=''):
        actor=command.actor or self.ids[self.world.active_index]
        if actor not in self.ids: raise ValueError('Action actor does not belong to party')
        if not background and actor!=self.ids[self.world.active_index]:
            raise ValueError('Action actor is off field; insert a swap instruction')
        action=self.resolve_action(command,actor,background)
        char=character_registration(actor).key
        key=action.key if isinstance(action,SkillAction) else (action.source.key if action.source else action.name)
        builtin_override=command.timing
        timing_owner=actor
        if isinstance(action,Skill) and background:
            builtin_override=ActionTiming(duration_frames=0,hit_frames=[0],effect_frame=0,persist_hits=True)
            # 记在其他队员名下的追加攻击（如尼可的奥迹造影视为场上角色造成）：附着等帧数据按技能来源角色查找。
            source=action.source
            if source is not None and source.character_id!=actor and source.character_id in self.ids:
                timing_owner=source.character_id
        timing_char=character_registration(timing_owner).key
        command_key=split_action(command.action)[0] if isinstance(command.action,str) else key
        timing,origins=resolve_timing(timing_char,key,self.config.timing_profile,template,builtin_override,
            state=self.world.character_states.get(timing_owner),background=background,
            adapter=self.bindings.adapter(timing_owner),after_dash=not background and self.last_command=='dash',
            variant=self.member_variant(timing_owner))
        if not background: self.last_command=command_key
        # Attack speed changes recovery/cancel frames (floored at gcsim's CanQueueAfter), not hitmarks.
        if category(key)=='normal':
            speed=min(.6,self.config.attack_speed.get(actor,0)) if background else self.attack_speed(actor)
            attack_speed_adjust(timing,origins,speed)
        previous=self.last_kind.get(actor,'')
        # 适配器在 adjust_timing 中经 ctx.action_params / ctx.next_category 读取本动作的参数与下一动作类别。
        self.starting_params=dict(getattr(action,'params',{}))
        self.starting_next='' if background else next_category
        self.bindings.call(actor,'adjust_timing',key,previous,timing,origins)
        if not background: self.bindings.party('adjust_party_timing',actor,key,previous,timing,origins)
        if isinstance(action,SkillAction) and collision_enabled(key,action.params):
            self.add_collision(actor,timing_char,timing_owner,collision_key(key),previous,timing,background)
        if not background:self.last_kind[actor]=category(key)
        if timing.provisional: self.assume(f'{char}.{key}: provisional timing; override with timing_profile if needed.')
        cooldown_key=self.bindings.adapter(actor).cooldown_keys.get(key) or (
            'burst' if key.startswith('burst') else 'skill' if key in ('skill','skill_hold') else key)
        if not background and self.frame<self.cooldowns.get((actor,cooldown_key),0):
            raise ValueError(f'{char}.{key} cooldown: ready at frame {self.cooldowns[actor,cooldown_key]}')
        cost=timing.energy_cost or 0
        if self.config.ignore_burst_energy:
            self.record_burst_energy(actor,key,cost)
        elif self.world.equipment_states[actor].energy<cost:
            raise ValueError(f'{char}.{key}: needs {cost:g} energy, has {self.world.equipment_states[actor].energy:g}')
        execution=Execution(command,action,actor,timing,self.frame,self.path,background=background,inputs=inputs or {},
                            snapshot=snapshot,period_effect=period_effect)
        if timing.cooldown_frames:
            self.start_cooldown(actor,cooldown_key,timing)
            self.schedule(self.frame+(timing.cooldown_start_frame or 0),
                lambda:self.log('cooldown',actor,action=cooldown_key,ready_frame=self.cooldowns[actor,cooldown_key]))
        if cost:
            self.schedule(self.frame+(timing.energy_frame or 0),lambda:self.spend_energy(actor,cost))
        if not background and self.pending and not self.pending.finished:
            if not self.pending.timing.persist_hits:
                self.pending.cancelled=True
                self.log('action_cancel',self.pending.actor)
        if not background: self.pending=execution
        self.log('action_start',actor,action=key,timing=timing.model_dump(exclude_none=True),origins=origins,
                 background=background)
        self.activate(execution)
        self.world.validate_context()
        from gi_simulator.equipment import on_cast
        execution.effects=ActionEffects()
        apply_equipment_changes(self.world,on_cast(self.world),execution.effects)
        self.elements.effects.on_cast(execution)
        self.drain(execution)
        execution.cursors={}
        self.plan_early_snapshots(execution)
        self.schedule(self.frame+timing.effect_frame,lambda:self.begin(execution))
        if timing.particle_count and command.hit:
            self.schedule(self.frame+(timing.particle_frame or 0),lambda:self.particles(actor,timing.particle_count,
                self.world.party[self.ids.index(actor)].character.element.name.lower(),
                timing.particle_delay_frames if timing.particle_delay_frames is not None else DEFAULT_PARTICLE_DELAY_FRAMES))
        return execution

    def member_variant(self,owner):
        """队员选用的版本（旅行者的空 / 荧），角色没有多个版本时为 None。"""
        return self.config.party[self.ids.index(owner)].variant

    def add_collision(self,actor,char,owner,key,previous,timing,background):
        """把下坠期间伤害（碰撞）作为第 0 段插到下落动作之前：命中帧取碰撞键的帧表（同样经过适配器调整），
        不附着元素（gcsim 碰撞的元素量均为 0）；原有逐段配置顺延一位。"""
        collision,origins=resolve_timing(char,key,self.config.timing_profile,state=self.world.character_states.get(owner),
            background=background,adapter=self.bindings.adapter(owner),variant=self.member_variant(owner))
        self.bindings.call(actor,'adjust_timing',key,previous,collision,origins)
        if not background: self.bindings.party('adjust_party_timing',actor,key,previous,collision,origins)
        if not collision.hit_frames:
            raise ValueError(f'{char}.{key}: needs a hit frame for the plunge collision')
        frame=collision.hit_frames[0]
        if timing.hit_frames and frame>timing.hit_frames[0]:
            raise ValueError(f'{char}.{key}: collision hit (frame {frame:g}) lands after the plunge impact '
                             f'(frame {timing.hit_frames[0]:g})')
        attach={name:getattr(collision,name) for name in AttachmentConfig.model_fields}
        if attach['aura_units'] is None: attach['aura_units']=0.0
        if attach['icd_frames'] is None: attach['icd_frames']=0.0
        applications={0:AttachmentConfig(**attach),**{i+1:v for i,v in timing.hit_applications.items()}}
        snapshots={i+1:v for i,v in timing.hit_snapshot_frames.items()}
        timing.hit_frames=[frame,*timing.hit_frames]
        timing.hit_applications=applications
        timing.hit_snapshot_frames=snapshots

    def start_cooldown(self,actor,key,timing):
        """Single-use keys keep one ready frame; extra charges recover one after another."""
        start=self.frame+(timing.cooldown_start_frame or 0)
        charges=self.bindings.charges(actor,key)
        factor=max(0.0,self.cooldown_factor-self.bindings.cooldown_reduction(actor,key))
        cooldown=timing.cooldown_frames*factor
        if charges==1:
            self.cooldowns[actor,key]=self.frame+math.ceil((timing.cooldown_start_frame or 0)+cooldown)
            if timing.cooldown_start_frame:
                # gcsim SetCDWithDelay reads CDReduction when the cooldown starts, not at the cast (e.g. 重云二命残留结束).
                cast=self.frame
                def restart():
                    late=timing.cooldown_frames*max(0.0,self.cooldown_factor-self.bindings.cooldown_reduction(actor,key))
                    if late!=cooldown and self.cooldowns.get((actor,key))==cast+math.ceil(timing.cooldown_start_frame+cooldown):
                        self.cooldowns[actor,key]=cast+math.ceil(timing.cooldown_start_frame+late)
                self.schedule(start,restart)
            return
        pending=[f for f in self.recharges.get((actor,key),[]) if f>self.frame]
        pending.append(math.ceil(max(start,pending[-1] if pending else start)+cooldown))
        self.recharges[actor,key]=pending
        self.cooldowns[actor,key]=pending[0] if len(pending)>=charges else self.frame

    def begin(self,execution):
        if execution.cancelled: return
        if execution.period_effect is not None and not self.bindings.allow_tick(execution.actor,execution.period_effect):
            # State changed between the tick's start and its effect frame (e.g. Furina switching arkhe).
            execution.cancelled=True
            self.log('tick_skipped',execution.actor,effect=execution.period_effect.effect_id)
            return
        self.activate(execution)
        key=getattr(execution.action,'key','')
        if key in ('dash','jump') or PLAIN_WALK.fullmatch(key):
            execution.effects=ActionEffects(); execution.finished=True; return
        from gi_simulator.skills import resolve_action,apply_party_talent_bonus
        from gi_simulator.equipment import on_cast
        self.bindings.call(execution.actor,'sample_cast',execution)
        deferred=self.plan_snapshots(execution)
        apply_party_talent_bonus(self.world)
        execution.action=self.world.action
        execution.effects=resolve_action(self.world)
        if len(execution.effects.damages)!=len(execution.timing.hit_frames):
            raise ValueError(f'{key}: hit_frames must contain exactly {len(execution.effects.damages)} components')
        _dispatch_hook(self.world,'validate_action',[HitContext(hit=execution.command.hit) for _ in execution.effects.damages])
        for effect in execution.effects.immediate_effects: self.apply_effect(effect)
        self.drain(execution,apply_buffs=False)
        execution.remaining=len(execution.effects.damages)
        for i,offset in enumerate(execution.timing.hit_frames):
            if offset<execution.timing.effect_frame:
                raise ValueError(f'{key}: hit {i} precedes effect_frame')
            self.schedule(execution.start+offset,lambda i=i:self.hit(execution,i))
        # 晚于生效帧的冻结排在本动作同帧命中之后（gcsim 在首段命中的任务里再入队后续段，快照含首段的触发效果）。
        for frame,indices in deferred:
            self.schedule(execution.start+frame,lambda indices=indices:self.capture_snapshot(execution,indices))
        finish=max([execution.timing.effect_frame,*execution.timing.hit_frames])
        healing=execution.timing.healing_frame
        if healing is not None and healing<finish: raise ValueError(f'{key}: healing_frame precedes last primary hit')
        self.schedule(execution.start+(healing if healing is not None else finish),lambda:self.finish(execution))

    def snapshot_groups(self,execution):
        """``{锁面板帧: [段索引]}``：按 ``snapshot_frame`` / ``hit_snapshot_frames``，不早于命中帧的段不锁（命中时读取）。"""
        timing=execution.timing
        if execution.snapshot is not None or (timing.snapshot_frame is None and not timing.hit_snapshot_frames): return {}
        groups={}
        for i,hit in enumerate(timing.hit_frames):
            frame=timing.hit_snapshot_frames.get(i,timing.snapshot_frame)
            if frame is not None and frame<hit: groups.setdefault(frame,[]).append(i)
        return dict(sorted(groups.items()))

    def plan_early_snapshots(self,execution):
        """早于 effect_frame 的锁面板在该帧冻结（gcsim 在 Burst() / Skill() 里直接 Snapshot，例如琴的爆发在施放时锁定、
        第 40 帧才展开领域）：第 0 帧的在动作起点、装备施放触发之后立即冻结（gcsim 先发 OnBurst 等事件再执行动作）。"""
        for frame,indices in self.snapshot_groups(execution).items():
            if frame>=execution.timing.effect_frame: continue
            if frame<=0: self.capture_snapshot(execution,indices)
            else: self.schedule(execution.start+frame,lambda indices=indices:self.capture_snapshot(execution,indices))

    def plan_snapshots(self,execution):
        """按 ``snapshot_frame`` / ``hit_snapshot_frames`` 安排冻结施放者面板（gcsim QueueAttack 的快照延迟）。

        早于 effect_frame 的已由 ``plan_early_snapshots`` 安排；等于 effect_frame 的在此刻（适配器 sample_cast 之后）冻结；
        其余返回 ``[(帧, 段索引)]``，由调用方排在本动作同帧命中之后。"""
        effect=execution.timing.effect_frame
        deferred=[]
        for frame,indices in self.snapshot_groups(execution).items():
            if frame<effect: continue
            if frame==effect: self.capture_snapshot(execution,indices)
            else: deferred.append((frame,indices))
        return deferred

    def capture_snapshot(self,execution,indices):
        if execution.snapshot is not None: return
        from gi_simulator.engine.snapshots import capture_stat_snapshot
        frozen=capture_stat_snapshot(self.world,self.ids.index(execution.actor))
        for i in indices: execution.hit_snapshots[i]=frozen
        execution.last_snapshot=frozen
        self.log('stat_snapshot',execution.actor,action=getattr(execution.action,'key',''),hits=list(indices),
                 buffs=[entry.buff.name for entry in frozen.buffs])

    def hit(self,execution,index):
        if execution.cancelled: return
        self.sync_braveheart()
        self.activate(execution,execution.hit_snapshots.get(index))
        # 命中反应前的敌人附着：角色的命中前钩子就要读取，因此在准备反应之前填写。
        auras=self.elements.aura_names()
        contexts=[HitContext(hit=execution.command.hit,enemy_auras=auras) for _ in execution.effects.damages]
        self.bindings.party('prepare_hit',execution,contexts[index])
        prepared=None
        def prepare(i,resolution,context):
            nonlocal prepared
            from gi_simulator.data.reaction_rules import HIT_REACTIONS
            prepared=self.elements.prepare(execution,i,resolution.skill)
            # 延后的空附着在伤害结算时还没写上，同一次命中看不到它。
            shown=None if self.elements.defers_attachment(prepared) else prepared.gauge
            context.enemy_auras_after=self.elements.aura_names(shown)
            resolution.reaction=prepared.reaction if prepared.reaction in HIT_REACTIONS else None
            if resolution.skill.reaction_damage is not None:
                resolution.reaction_coefficient=self.elements.effects.direct_coefficient(resolution.skill.reaction_damage)
        def reacted(i,resolution,context):
            # gcsim enemy.attack：React（附着与 OnSwirl 等反应事件）在攻击快照之后、calc 读取抗性之前。
            # 事件订阅者可能同步开始其他动作（改写 world 的动作上下文），发布后恢复本命中的上下文。
            saved={key:getattr(self.world,key) for key in ACTIVATION_FIELDS}
            self.elements.commit(execution,prepared)
            for key,value in saved.items(): object.__setattr__(self.world,key,value)
            return bool(prepared.reactions or prepared.core_hits)
        def resolved(i,skill,damage,context):
            # Only landed hits reach here (_resolve_damage_phase skips misses).
            self.timeline.resolved(execution,i,skill,damage,context)
            from gi_simulator.engine.resonance import geo_resonance_condition
            if geo_resonance_condition(self.world):
                from gi_simulator.engine.resonance import geo_shred
                shred=geo_shred(self.world,execution.actor)
                if shred is not None: self.apply_effect(shred)
            self.attack_energy.observe(execution.actor,skill)
        damages,_,_=_resolve_damage_phase(self.world,execution.effects,contexts,execution.health_events,indices={index},
            on_prepared=prepare,on_reacted=reacted,on_resolved=resolved)
        if not contexts[index].hit: self.log('miss',execution.actor,hit=index)
        self.bindings.party('after_hit',execution)
        self.drain(execution)
        execution.remaining-=1
        if execution.remaining==0: _dispatch_hook(self.world,'after_damage_phase',execution.effects)
        self.drain(execution)
        if prepared is not None:
            self.elements.settle(execution,prepared,damages[0].breakdown.reaction_multiplier)

    def finish(self,execution):
        if execution.cancelled: return
        self.activate(execution,execution.last_snapshot)
        effects=execution.effects
        if not effects.damages: _dispatch_hook(self.world,'after_damage_phase',effects)
        caster=self.world.party[self.world.caster_index]
        healings,_,changes,phase=_resolve_healing_phase(self.world,effects,caster)
        health=_settle_healing_phase(self.world,effects,healings,changes,phase,caster)
        execution.health_events.extend(health)
        for healing in healings:
            self.log('healing',execution.actor,target=healing.target_id,amount=healing.healing.amount)
        _finalize_action(self.world,effects)
        self.drain(execution)
        self.bindings.call(execution.actor,'finish',execution)
        if execution.command.incoming_damage:
            from gi_simulator.models.health import HealthChange
            from gi_simulator.engine.health import settle_health
            # 减伤（如雨帘剑）先于护盾结算（gcsim 在伤害计算中处理减伤，再交给护盾）。
            amount=execution.command.incoming_damage*effects.incoming_damage_multiplier
            element=execution.command.incoming_element
            amount=self.shields.absorb(execution.actor,amount,None if element=='physical' else element)
            if amount>0:
                for event in settle_health(self.world,[HealthChange(source_id=execution.actor,target_id=execution.actor,
                        amount=-amount,reason='damage')],effects):
                    self.log('health',event.source_id,**event.model_dump(exclude={'source_id'}))
            self.drain(execution)
            self.apply_enemy_aura(execution.actor, element)
        execution.finished=True
        self.log('action_resolved',execution.actor,action=getattr(execution.action,'key',execution.action.name if isinstance(execution.action,Skill) else ''))

    def side_effects(self,owner,effects,name,snapshot=None):
        """Settle a hit-free effect bundle (healing, energy, state) with ``owner`` as caster, like an action finish."""
        action=Skill(name=name,multiplier=0,element='none')
        execution=Execution(ActionCommand(actor=owner,action=action),action,owner,ActionTiming(),self.frame,self.path,
                            background=True,snapshot=snapshot)
        execution.effects=effects
        self.finish(execution)

    def drain(self,execution,apply_buffs=True):
        effects=execution.effects
        fields=['state_events','energy_events','periodic_effects','followups','emitted_events']
        if apply_buffs: fields.insert(0,'applied_effects')
        for field in fields:
            entries=getattr(effects,field)
            cursor=execution.cursors.get(field,0)
            execution.cursors[field]=len(entries)
            for entry in entries[cursor:]:
                if field=='applied_effects':
                    if not any(entry is e for e in effects.immediate_effects): self.apply_effect(entry)
                elif field=='state_events': self.timeline.state_event(entry)
                elif field=='energy_events': self.energy_event(entry)
                elif field=='periodic_effects': self.timeline.periodic(execution,entry)
                elif field=='followups': self.timeline.followup(execution,entry)
                else: self.external(entry,assumed=False)
        cursor=execution.cursors.get('health',0)
        for event in execution.health_events[cursor:]: self.log('health',event.source_id,**event.model_dump(exclude={'source_id'}))
        execution.cursors['health']=len(execution.health_events)
        for owner,report in effects.character_reports.items():
            self.bindings.call(owner,'report',execution,report)

    def sync_braveheart(self):
        if self.enemy_hp is None:
            return
        above = self.enemy_hp > self.enemy_max_hp * 0.5
        from gi_simulator.equipment.models import EquipmentState
        source = 'artifact:braveheart'
        for member in self.world.party:
            sets = getattr(member.artifacts, 'sets', None) or {}
            if sets.get('braveheart', 0) < 4:
                continue
            equip = self.world.equipment_states.setdefault(member.character.id, EquipmentState())
            current = equip.effect(source)
            if current.enemy_above_half_hp != above:
                equip.effects[source] = current.model_copy(update={'enemy_above_half_hp': above})

    def hurt_enemy(self, owner, amount, target):
        if amount <= 0:
            return
        if target == 0:
            hp, maximum = self.enemy_hp, self.enemy_max_hp
        elif target - 1 < len(self.extra_hp):
            hp, maximum = self.extra_hp[target - 1], self.extra_max[target - 1]
        else:
            return
        if hp is None or hp <= 0:
            return
        remaining = max(0.0, hp - amount)
        if target == 0:
            self.enemy_hp = remaining
        else:
            self.extra_hp[target - 1] = remaining
        self.log('enemy_hp', owner, target=target, before=hp, after=remaining, maximum=maximum)
        self.sync_braveheart()
        if remaining <= 0:
            self.log('enemy_defeat', owner, target=target)
            self.defeat_enemy(owner)

    def defeat_enemy(self, owner):
        from gi_simulator.models.actions import ActionEffects
        from gi_simulator.equipment.runtime import on_enemy_defeat
        from gi_simulator.engine.effects import apply_equipment_changes
        action_effects = ActionEffects()
        apply_equipment_changes(self.world, on_enemy_defeat(self.world, owner), action_effects)
        execution = Execution(ActionCommand(actor=owner, action=Skill(name='defeat', multiplier=0, element='none')),
                              Skill(name='defeat', multiplier=0, element='none'), owner, ActionTiming(),
                              self.frame, self.path, background=True)
        execution.effects = action_effects
        self.drain(execution)
        self.gambler_reset(owner)
        self.bindings.party('on_enemy_defeat', owner)

    def gambler_reset(self, owner):
        member = next((m for m in self.world.party if m.character.id == owner), None)
        artifacts = getattr(member, 'artifacts', None) if member is not None else None
        sets = getattr(artifacts, 'sets', None) or {}
        if sets.get('gambler', 0) < 4 or not self.ready(owner, 'gambler_defeat'):
            return
        self.gate(owner, 'gambler_defeat', 15 * 60, inclusive=True)
        self.cooldowns[owner, 'skill'] = self.frame
        self.recharges.pop((owner, 'skill'), None)
        self.log('cooldown', owner, action='skill', ready_frame=self.frame, reset=True, reason='gambler')

    def apply_enemy_aura(self, target, element):
        if element not in ('pyro', 'hydro', 'electro', 'cryo', 'dendro'):
            return
        frames = 10 * 60
        end = self.elements.self_auras.apply(element, 1, frames, self.frame)
        self.log('self_aura', target, element=element, end_frame=end, source='enemy')
        from gi_simulator.models.events import SelfAuraEvent
        self.external(SelfAuraEvent(source_id=target, target_id=target, element=element), assumed=False)

    def add_damage(self,owner,skill,amount,*,attribution=None,expected_attribution=None,**details):
        # amount/attribution are the rolled outcome; expected mode books details['expected'] instead.
        if self.config.damage_mode=='expected':
            amount=details['expected']
            attribution=expected_attribution if expected_attribution is not None else (None if attribution is None else {owner:amount})
            details['damage_mode']='expected'
        self.result.total_damage+=amount
        shares=attribution if attribution is not None else {owner:amount}
        if not math.isclose(sum(shares.values()),amount,rel_tol=1e-10,abs_tol=1e-7):
            raise ValueError('Damage attribution does not sum to total damage')
        for contributor,value in shares.items():
            self.result.damage_by_character[contributor]=self.result.damage_by_character.get(contributor,0)+value
        self.result.damage_by_skill[skill]=self.result.damage_by_skill.get(skill,0)+amount
        self.log('damage',owner,skill=skill,amount=amount,attribution={str(k):v for k,v in shares.items()},**details)
        self.nightsoul.observe(owner,details.get('element'))
        self.hurt_enemy(owner, amount, self.hit_target)

    def energy_max(self,owner):
        registration=character_registration(owner)
        override=self.bindings.adapter(owner).energy_max
        return override if override is not None else registration.energy_max or 0

    def energy(self,owner,amount,reason):
        state=self.world.equipment_states[owner]
        maximum=self.energy_max(owner)
        before=state.energy
        if amount<0 and before+amount<0: raise ValueError(f'Insufficient energy for {reason}')
        state.energy=min(maximum,max(0,before+amount))
        self.log('energy',owner,before=before,after=state.energy,reason=reason)
        if state.energy<before: self.bindings.party('on_energy_decrease',owner,before-state.energy,reason)

    def spend_energy(self,owner,cost):
        if self.config.ignore_burst_energy: cost=min(cost,self.world.equipment_states[owner].energy)
        self.energy(owner,-cost,'burst_cost')

    def record_burst_energy(self,actor,key,cost):
        """``ignore_burst_energy``: note what a burst about to start needs and has, instead of refusing it."""
        entry=self.bindings.burst_resource(actor,key)
        if entry is None:
            if not cost: return
            entry=('元素能量',cost,self.world.equipment_states[actor].energy)
        resource,required,available=entry
        self.result.burst_energy.append(BurstEnergy(frame=self.frame,actor=actor,action=key,resource=resource,
            required=required,available=available,missing=max(0,required-available)))

    def energy_event(self,event):
        if event.kind=='particles': self.particles(event.source_id,event.amount,event.element,DEFAULT_PARTICLE_DELAY_FRAMES)
        elif event.kind=='direct_energy':
            if not event.applied: self.energy(event.target_id,event.amount,event.reason)
            else: self.log('energy',event.target_id,after=self.world.equipment_states[event.target_id].energy,reason=event.reason,already_applied=True)
        elif event.kind=='energy_drain':
            self.energy(event.target_id,-min(event.amount,self.world.equipment_states[event.target_id].energy),event.reason)
        else: raise ValueError('A timed battle cannot settle expected energy; register a probability adapter')

    def particles(self,source,count,element,delay):
        self.log('particles_spawn',source,count=count,element=element,pickup_frame=self.frame+math.ceil(delay))
        def pickup():
            from gi_simulator.engine.member_stats import resolve_member_stats
            for i,m in enumerate(self.world.party):
                base=2 if element=='neutral' else 3 if m.character.element.name.lower()==element else 1
                share=1 if i==self.world.active_index else 1-.1*len(self.ids)
                er=resolve_member_stats(self.world,i)['energy_recharge']
                self.energy(m.character.id,count*base*share*er,'particle_pickup')
            self.log('particles_pickup',source,active=self.ids[self.world.active_index],count=count,element=element)
            self.bindings.party('on_particles',count,element)
        self.schedule(self.frame+delay,pickup)

    def version(self,key):
        self.versions[key]=self.versions.get(key,0)+1
        return self.versions[key]

    def apply_effect(self,effect):
        apply_effects_in_place(self.world,[effect])
        key=('buff',*effect.identity); version=self.version(key)
        self.log('buff',effect.source_id,effect=effect.effect_id,operation='refresh',duration=effect.duration)
        if effect.duration:
            def expire():
                if self.versions.get(key)!=version: return
                entries=self.world.enemy_buffs if effect.target=='enemy' else self.world.party[effect.target_index].buffs
                entries[:]=[e for e in entries if not isinstance(e,AppliedEffect) or e.identity!=effect.identity]
                sync_health(self.world)
                self.log('buff',effect.source_id,effect=effect.effect_id,operation='expire')
            self.schedule(self.frame+effect.duration*60,expire,priority=0)

    def external(self,event,assumed=True):
        from gi_simulator.engine.events import dispatch_events
        effects=ActionEffects()
        dispatch_events(self.world,[event],effects)
        self.log('external_event' if assumed else 'reaction_event',event.source_id,event=event.model_dump(mode='json'))
        for owner,report in effects.character_reports.items():self.log('mechanism_report',owner,report=report.model_dump(mode='json'))
        self.bindings.party('on_event',event)
        if getattr(event,'kind','')=='shield':
            self.shields.add(event)
        if not assumed and getattr(event,'kind','')=='reaction':
            from gi_simulator.engine.resonance import electro_particle,ELECTRO_PARTICLE_INTERVAL
            last=self.electro_resonance_frame
            if (electro_particle(self.world.party,self.world.elemental_resonance,event.reaction)
                    and (last is None or self.frame-last>=ELECTRO_PARTICLE_INTERVAL)):
                self.electro_resonance_frame=self.frame
                self.particles(event.source_id,1,'electro',0)
        self.drain(Execution(ActionCommand(action='external'),self.world.action,event.source_id,ActionTiming(),self.frame,
                             self.path,effects=effects))

    def run(self):
        groups=[]
        current_round_name=None
        try:
            instructions=expand(self.config)
            for index,instruction in enumerate(instructions):
                self.path=instruction.path; command=instruction.command; op=instruction.operation
                if op=='round_begin':
                    current_round_name=command.name
                    self.round_start=self.frame; self.round_damage=self.result.total_damage
                    self.log('round_start',name=command.name); continue
                if op=='round_end':
                    self.result.rotations.append(dict(name=command.name,index=self.round,start_frame=self.round_start,
                        end_frame=self.frame,total_damage=self.result.total_damage-self.round_damage,
                        dps=(self.result.total_damage-self.round_damage)*60/(self.frame-self.round_start) if self.frame>self.round_start else 0))
                    self.round+=1; current_round_name=None; continue
                if op=='end':
                    start,group=groups.pop()
                    total=getattr(command,'total_frames',None)
                    if total is not None:
                        end=math.ceil(start+total)
                        if self.frame>end:
                            raise InstructionError(f'Combo total_frames ends at {end}, but the last command cannot finish before {self.frame}',
                                                   self.last_action_path)
                        self.advance(end)
                    self.log('combo_end',name=getattr(command,'name','repeat')); continue
                if command.start_frame is not None:
                    self.advance((groups[-1][0] if groups else self.round_start)+command.start_frame)
                if op=='begin':
                    groups.append((self.frame,command));self.log('combo_start',name=getattr(command,'name','repeat'));continue
                if isinstance(command,Wait):
                    self.last_action_path=self.path
                    if self.config.gcsim_wait and self.can_queue_frame is not None:
                        target=self.can_queue_frame+command.frames
                        self.log('wait',frames=command.frames,until=max(self.frame,target))
                        if target>self.frame: self.advance(target)
                        self.can_queue_frame=self.frame
                    else:
                        self.log('wait',frames=command.frames);self.advance(self.frame+command.frames)
                    continue
                if isinstance(command,PickUpCrystallize):
                    self.last_action_path=self.path
                    self.elements.effects.pick_up_shard(element=command.element);continue
                if isinstance(command,Swap):
                    self.last_action_path=self.path
                    if self.ids[self.world.active_index]!=command.actor and self.frame<self.swap_ready_frame:
                        # 切人冷却未结束时等待（gcsim 同：切人动作在冷却结束前不可用）。
                        self.log('swap_wait',frames=self.swap_ready_frame-self.frame);self.advance(self.swap_ready_frame)
                    # 切人耗时内原角色仍在场，耗时结束时才换人（gcsim 同）。
                    self.last_command='swap'
                    # gcsim 在切人结束帧先完成换人，再执行同一帧的任务（产球拾取、领域刷新等按切入的角色在场计算）。
                    self.advance(self.frame+command.frames,inclusive=False);self.timeline.swap(command.actor)
                    self.swap_ready_frame=self.frame+SWAP_COOLDOWN_FRAMES
                    if self.config.gcsim_wait: self.can_queue_frame=self.frame
                    continue
                next_category=''
                for following in instructions[index+1:]:
                    # 拾取晶片不耗时，衔接按其后的动作计算。
                    if following.operation=='command' and not isinstance(following.command,PickUpCrystallize):
                        c=following.command
                        next_category='swap' if isinstance(c,Swap) else category(c.action if isinstance(c.action,str) else getattr(c.action,'key','')) if isinstance(c,ActionCommand) else ''
                        break
                execution=self.start_action(command,instruction.template,next_category=next_category)
                if self.config.gcsim_wait:
                    self.can_queue_frame=execution.start+can_queue_after(execution.timing)
                self.last_action_path=self.path
                timing=execution.timing
                actionkey=getattr(execution.action,'key','')
                release=timing.transition_frames.get(next_category,timing.duration_frames)
                if release<timing.effect_frame: raise ValueError('Transition precedes action effect_frame')
                self.advance(execution.start+release)
                # 适配器可让动作持续到条件满足（如雅珂达的掠影追袭），每次等待后重新询问。
                while (until:=self.bindings.hold_action(execution.actor,execution,next_category)) is not None and until>self.frame:
                    self.advance(until)
                self.log('action_end',execution.actor,action=actionkey,start_frame=execution.start)
            self.result.completed=True
        except (ValueError,KeyError,TypeError) as error:
            self.result.error=str(error)
            self.result.error_path=error.path if isinstance(error, InstructionError) else self.path
            self.log('error',message=str(error))
            if current_round_name is not None:
                elapsed=self.frame-self.round_start
                damage=self.result.total_damage-self.round_damage
                self.result.rotations.append(dict(name=current_round_name,index=self.round,start_frame=self.round_start,
                    end_frame=self.frame,total_damage=damage,dps=damage*60/elapsed if elapsed else 0,completed=False))
        self.result.duration_frames=self.frame
        self.result.dps=self.result.total_damage*60/self.frame if self.frame else 0
        self.result.character_shares={k:v/self.result.total_damage if self.result.total_damage else 0 for k,v in self.result.damage_by_character.items()}
        self.result.skill_shares={k:v/self.result.total_damage if self.result.total_damage else 0 for k,v in self.result.damage_by_skill.items()}
        self.result.final_state=dict(active_id=self.ids[self.world.active_index],
            health={str(k):v.model_dump(mode='json') for k,v in self.world.health_states.items()},
            characters={str(k):v.model_dump(mode='json') for k,v in self.world.character_states.items()},
            equipment={str(k):v.model_dump(mode='json') for k,v in self.world.equipment_states.items()},
            cooldowns={f'{k[0]}.{k[1]}':v for k,v in self.cooldowns.items()},
            aura=self.elements.values,frozen_until=self.elements.frozen_until,
            reactions=self.elements.effects.snapshot())
        return self.result


def simulate_battle(request: BattleRequest | dict) -> BattleResult:
    request=request if isinstance(request,BattleRequest) else BattleRequest.model_validate(request)
    return Battle(request).run()


def validate_battle(request: BattleRequest | dict) -> list[str]:
    """Dry-run the exact scheduler on independent state; return actionable errors."""
    try:
        result=simulate_battle(request)
        return [] if result.completed else [f'{result.error_path}: {result.error}']
    except (ValueError,KeyError,TypeError) as error:
        return [str(error)]
