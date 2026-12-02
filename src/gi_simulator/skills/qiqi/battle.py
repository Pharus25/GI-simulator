"""七七的时间相关特例：寒病鬼差第 32 帧锁面板与周期伤害/治疗、普攻重击锁面板全队治疗、度厄真符治疗与突破四抽样；
启示版的冷却缩短、协同攻击、产球、辉映同步、爆发星超导判定、突破四/一命/四命/六命的时间部分。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from gi_simulator.skills.stellar import current_radiance
from .definition import (DEFINITION, BURST_NAME, A4_NAME, C1_NAME, HERALD_NAME, TALISMAN_NAME, REVELATION_NAME,
                         SKILL_HITMARK, SKILL_DURATION_FRAMES, SKILL_HEAL_INTERVAL, SKILL_FIRST_TICK_DELAY,
                         SKILL_TICK_INTERVALS, A4_CHANCE, A4_TALISMAN_FRAMES, A4_ICD_FRAMES,
                         TALISMAN_HEAL_ICD_FRAMES, COLLISION_OFFSET, PLUNGE_PARAMS, REVELATION_SKILL_COOLDOWN,
                         COORDINATED_DELAY, COORDINATED_GATE_FRAMES, PARTICLE_COUNT, PARTICLE_GATE_FRAMES,
                         A4_REV_CHANCE, A4_REV_ICD_FRAMES, C1_REV_ENERGY, C1_REV_GATE_FRAMES, C6_REV_FRAMES)
from .mechanics import (ID, EXPIRY_KEYS, HERALD_HITS, c4_heal_effect, continuous_heal_effect, expire_in_place,
                        on_hit_heal_effect, plunge_collision_enabled, record_rule, revealed, talisman_heal_effect)
from .models import QiqiHitInputs, QiqiInputs

ACTION_PARAMS = {'low_plunge': PLUNGE_PARAMS, 'high_plunge': PLUNGE_PARAMS}
TALENT_CATEGORIES = {'herald_tick': 'skill', 'herald_heal': 'skill', 'talisman_heal': 'burst', 'coordinated': 'skill'}
# 爆发效果（度厄真符、六命层数）在第 40 帧结算；gcsim 的六命状态从施放起 12 秒（+1 帧）。
BURST_EFFECT_FRAME = 40


def _talent_level(ctx, slot: str) -> int:
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[slot]
    base = getattr(ctx.member.talents, attr) if ctx.member.talents is not None else 10
    cons = constellation_level(ctx.member.character, ctx.member.constellation)
    return DEFINITION.talent_level(slot, base, cons, 'base')


def battle_adapter():
    skill_snap = None
    talisman_until = 0
    burst_stellar = False

    def _apply_talisman(ctx, frames: int) -> bool:
        """施加或延长度厄真符至至少 ``ctx.frame + frames``；不缩短更长的已有标记（gcsim 同）。"""
        nonlocal talisman_until
        target_end = ctx.frame + frames
        if talisman_until >= target_end:
            return False
        talisman_until = target_end
        if ctx.state is not None:
            ctx.state.talisman_active = True
        version = ctx.version('talisman')

        def clear():
            nonlocal talisman_until
            if not ctx.current('talisman', version):
                return
            talisman_until = 0
            expire_in_place(ctx.world, 'talisman')
        ctx.schedule(target_end, clear, priority=0)
        return True

    def trigger_coordinated(ctx, actor):
        """启示版：寒病鬼差存在时当前场上角色的攻击命中，1 帧后协同攻击；每名角色 2.2 秒一次（gcsim 状态到期当帧仍有效）。"""
        if not revealed(ctx.member) or ctx.state is None or not ctx.state.herald_active or actor != ctx.active_id:
            return
        gate = f'coordinated_{actor}'
        if not ctx.ready(gate):
            return
        ctx.gate(gate, COORDINATED_GATE_FRAMES)
        skill = DEFINITION.damage('coordinated', _talent_level(ctx, 'combat2'), 'final')
        ctx.schedule(ctx.frame + COORDINATED_DELAY, lambda: ctx.start_action(skill))
        record_rule('coordinated', True, f'{HERALD_NAME}协同攻击', trigger=actor)

    def adjust_timing(ctx, key, previous, timing, origins):
        nonlocal burst_stellar
        if key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(ctx.action_params):
            if origins.get('hit_frames') == 'builtin':
                plunge_hit = timing.hit_frames[-1]
                timing.hit_frames = [plunge_hit - COLLISION_OFFSET, plunge_hit]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0, icd_frames=0),
                    1: AttachmentConfig(aura_units=1, icd_frames=0),
                }
        if not revealed(ctx.member):
            return
        if key == 'skill' and origins.get('cooldown_frames') == 'builtin':
            # gcsim 先设 30 秒冷却再缩短 15 秒（第 3 帧）。
            timing.cooldown_frames = REVELATION_SKILL_COOLDOWN * 60
        if key == 'burst':
            # gcsim 在施放时判定辉映·星超导，星超导伤害与爆发伤害同帧命中（不附着元素）。
            burst_stellar = current_radiance(ctx) == 'stellar_conduct'
            if burst_stellar and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1]]
                timing.hit_applications = {**timing.hit_applications,
                                           len(timing.hit_frames) - 1: AttachmentConfig(aura_units=0, icd_frames=0)}

    def prepare_inputs(ctx, execution):
        if not revealed(ctx.member) or ctx.state is None:
            return
        value = current_radiance(ctx)
        if ctx.state.radiance != value:
            ctx.state.radiance = value
        if execution.actor == ctx.owner and getattr(execution.action, 'key', '') == 'burst':
            ctx.world.character_inputs[ctx.owner] = QiqiInputs(burst_stellar=burst_stellar)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if key == 'burst' and execution.actor == ctx.owner:
            # gcsim：度厄真符由第 40 帧的 0 伤害攻击施加，该命中同样会引发协同攻击。
            trigger_coordinated(ctx, ctx.owner)
        if key != 'skill':
            return
        version = ctx.version('herald')
        end_frame = execution.start + SKILL_DURATION_FRAMES
        skill_level = _talent_level(ctx, 'combat2')

        def expire_herald():
            if not ctx.current('herald', version):
                return
            expire_in_place(ctx.world, 'herald')
        ctx.schedule(end_frame, expire_herald, priority=0)

        def activate_herald():
            nonlocal skill_snap
            if not ctx.current('herald', version):
                return
            # gcsim：第 32 帧锁定寒病鬼差面板，先结算首跳持续治疗再结算初始冰元素伤害。
            skill_snap = ctx.freeze_stats(execution)
            execution.effects.healings.clear()
            ctx.run_effects(ActionEffects(healings=[continuous_heal_effect(skill_level)]),
                            f'{HERALD_NAME}·持续治疗', snapshot=skill_snap)
            snap = skill_snap

            def heal_tick():
                if not ctx.current('herald', version) or ctx.state is None or not ctx.state.herald_active:
                    return
                ctx.run_effects(ActionEffects(healings=[continuous_heal_effect(skill_level)]),
                                f'{HERALD_NAME}·持续治疗', snapshot=snap)
                ctx.schedule(ctx.frame + SKILL_HEAL_INTERVAL, heal_tick)
            ctx.schedule(ctx.frame + SKILL_HEAL_INTERVAL, heal_tick)

            tick_skill = DEFINITION.damage('herald_tick', skill_level, 'final')

            def dmg_tick(last_interval):
                if not ctx.current('herald', version) or ctx.state is None or not ctx.state.herald_active:
                    return
                ctx.start_action(tick_skill, snapshot=snap)
                next_interval = SKILL_TICK_INTERVALS[0] if last_interval == SKILL_TICK_INTERVALS[1] else SKILL_TICK_INTERVALS[1]
                ctx.schedule(ctx.frame + next_interval, lambda: dmg_tick(next_interval))
            ctx.schedule(ctx.frame + SKILL_FIRST_TICK_DELAY, lambda: dmg_tick(SKILL_TICK_INTERVALS[1]))

        ctx.schedule(execution.start + SKILL_HITMARK, activate_herald, priority=0)

    def prepare_hit(ctx, execution, hit_context):
        hit_context.character_inputs[ID] = QiqiHitInputs(battle_managed_heals=True)
        if execution.actor == ctx.owner and hit_context.enemy_auras is None:
            hit_context.enemy_auras = list(ctx.enemy_auras)

    def herald_hit(ctx):
        """启示版：寒病鬼差周期伤害与协同攻击命中产 2 个冰元素微粒（6 秒一次）；一命处于辉映时回 6 点能量（6 秒一次）。"""
        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES)
            ctx.particles(PARTICLE_COUNT, 'cryo')
        if (constellation_level(ctx.member.character, ctx.member.constellation) >= 1
                and current_radiance(ctx) != 'none' and ctx.ready('c1_revelation')):
            ctx.gate('c1_revelation', C1_REV_GATE_FRAMES)
            name = f'{C1_NAME}·{REVELATION_NAME}'
            ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=C1_REV_ENERGY, reason=name)]), name)
            record_rule('c1_revelation', True, f'{name}：辉映中{HERALD_NAME}命中恢复能量', energy=C1_REV_ENERGY)

    def resolved(ctx, execution, skill):
        if execution.actor != ctx.owner or ctx.state is None:
            return
        source = skill.source
        if source is not None and source.character_id == ID and source.key in HERALD_HITS:
            if revealed(ctx.member):
                herald_hit(ctx)
            return
        if skill.damage_type not in ('normal', 'charged'):
            return
        if ctx.state.herald_active and skill_snap is not None:
            skill_level = _talent_level(ctx, 'combat2')
            ctx.run_effects(ActionEffects(healings=[on_hit_heal_effect(skill_level)]),
                            f'{HERALD_NAME}·命中治疗', snapshot=skill_snap)
            record_rule('skill_on_hit_heal', True, f'{HERALD_NAME}：普攻/重击命中为全队治疗')
        if ctx.member.character.ascension >= 4 and ctx.ready('a4'):
            # 启示版处于辉映时必定触发、冷却 15 秒（gcsim 在命中时判定）。
            radiant = revealed(ctx.member) and current_radiance(ctx) != 'none'
            chance, icd = (A4_REV_CHANCE, A4_REV_ICD_FRAMES) if radiant else (A4_CHANCE, A4_ICD_FRAMES)
            if (chance >= 1 or ctx.random() <= chance) and _apply_talisman(ctx, A4_TALISMAN_FRAMES):
                ctx.gate('a4', icd)
                record_rule('a4', True, f'{A4_NAME}：施加{TALISMAN_NAME}', duration=A4_TALISMAN_FRAMES / 60)

    def after_hit(ctx, execution):
        if not execution.command.hit:
            return
        trigger_coordinated(ctx, execution.actor)
        if ctx.state is None or not ctx.state.talisman_active:
            return
        if not ctx.ready('talisman_heal'):
            return
        if not any((s.multiplier or 0) > 0 or (s.fixed_damage or 0) > 0 for s in execution.effects.damages):
            return
        attacker_idx = next((i for i, m in enumerate(ctx.world.party) if m.character.id == execution.actor), None)
        if attacker_idx is None:
            return
        ctx.gate('talisman_heal', TALISMAN_HEAL_ICD_FRAMES)
        burst_level = _talent_level(ctx, 'combat3')
        healings = [talisman_heal_effect(burst_level, attacker_idx)]
        extra = c4_heal_effect(ctx.world)
        if extra is not None:
            healings.append(extra)
        ctx.run_effects(ActionEffects(healings=healings), f'{BURST_NAME}·{TALISMAN_NAME}')
        record_rule('talisman_heal', True, f'{TALISMAN_NAME}：命中恢复攻击者生命值', target_id=execution.actor)

    def state_event(ctx, event):
        if event.source_id != ID or not event.key.startswith('qiqi.'):
            return False
        name = event.key.removeprefix('qiqi.')
        if name == 'herald':
            # 寒病鬼差的 901 帧到期由 sample_cast 管理（避免 900 帧提前 1 帧结束）。
            return True
        if name == 'talisman':
            _apply_talisman(ctx, round(event.duration * 60))
            return True
        if name == 'c6':
            # 六命层数在爆发第 40 帧给予，按 gcsim 从施放起 721 帧结束。
            version = ctx.version('c6')

            def clear():
                if ctx.current('c6', version):
                    expire_in_place(ctx.world, 'c6')
            ctx.schedule(ctx.frame + C6_REV_FRAMES - BURST_EFFECT_FRAME, clear, priority=0)
            return True
        return False

    def expire_state(ctx, key, target):
        name = key.removeprefix('qiqi.')
        if not key.startswith('qiqi.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=5, action_params=ACTION_PARAMS, talent_categories=TALENT_CATEGORIES,
                         adjust_timing=adjust_timing, prepare_inputs=prepare_inputs, sample_cast=sample_cast,
                         prepare_hit=prepare_hit, resolved=resolved, after_hit=after_hit, state_event=state_event,
                         expire_state=expire_state)
