"""七七的时间相关特例：寒病鬼差第 32 帧锁面板与周期伤害/治疗、普攻重击锁面板全队治疗、度厄真符治疗与突破四抽样。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from .definition import (DEFINITION, SKILL_NAME, BURST_NAME, A4_NAME, HERALD_NAME, TALISMAN_NAME,
                         SKILL_HITMARK, SKILL_DURATION_FRAMES, SKILL_HEAL_INTERVAL, SKILL_FIRST_TICK_DELAY,
                         SKILL_TICK_INTERVALS, A4_CHANCE, A4_TALISMAN_FRAMES, A4_ICD_FRAMES,
                         TALISMAN_HEAL_ICD_FRAMES, COLLISION_OFFSET, PLUNGE_PARAMS)
from .mechanics import (ID, EXPIRY_KEYS, continuous_heal_effect, expire_in_place, on_hit_heal_effect,
                        plunge_collision_enabled, record_rule, talisman_heal_effect)
from .models import QiqiHitInputs

ACTION_PARAMS = {'low_plunge': PLUNGE_PARAMS, 'high_plunge': PLUNGE_PARAMS}
TALENT_CATEGORIES = {'herald_tick': 'skill', 'herald_heal': 'skill', 'talisman_heal': 'burst'}


from gi_simulator.models.constellations import constellation_level


def _talent_level(ctx, slot: str) -> int:
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[slot]
    base = getattr(ctx.member.talents, attr) if ctx.member.talents is not None else 10
    cons = constellation_level(ctx.member.character, ctx.member.constellation)
    return DEFINITION.talent_level(slot, base, cons, 'base')


def battle_adapter():
    skill_snap = None
    talisman_until = 0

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

    def adjust_timing(ctx, key, previous, timing, origins):
        if key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(ctx.action_params):
            if origins.get('hit_frames') == 'builtin':
                plunge_hit = timing.hit_frames[-1]
                timing.hit_frames = [plunge_hit - COLLISION_OFFSET, plunge_hit]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0, icd_frames=0),
                    1: AttachmentConfig(aura_units=1, icd_frames=0),
                }

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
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

    def resolved(ctx, execution, skill):
        if execution.actor != ctx.owner or skill.damage_type not in ('normal', 'charged'):
            return
        if ctx.state is None:
            return
        if ctx.state.herald_active and skill_snap is not None:
            skill_level = _talent_level(ctx, 'combat2')
            ctx.run_effects(ActionEffects(healings=[on_hit_heal_effect(skill_level)]),
                            f'{HERALD_NAME}·命中治疗', snapshot=skill_snap)
            record_rule('skill_on_hit_heal', True, f'{HERALD_NAME}：普攻/重击命中为全队治疗')
        if ctx.member.character.ascension >= 4 and ctx.ready('a4'):
            if ctx.random() <= A4_CHANCE and _apply_talisman(ctx, A4_TALISMAN_FRAMES):
                ctx.gate('a4', A4_ICD_FRAMES)
                record_rule('a4', True, f'{A4_NAME}：施加{TALISMAN_NAME}', duration=A4_TALISMAN_FRAMES / 60)

    def after_hit(ctx, execution):
        if ctx.state is None or not ctx.state.talisman_active or not execution.command.hit:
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
        ctx.run_effects(ActionEffects(healings=[talisman_heal_effect(burst_level, attacker_idx)]),
                        f'{BURST_NAME}·{TALISMAN_NAME}')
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
        return False

    def expire_state(ctx, key, target):
        name = key.removeprefix('qiqi.')
        if not key.startswith('qiqi.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=5, action_params=ACTION_PARAMS, talent_categories=TALENT_CATEGORIES,
                         adjust_timing=adjust_timing, sample_cast=sample_cast, prepare_hit=prepare_hit,
                         resolved=resolved, after_hit=after_hit, state_event=state_event, expire_state=expire_state)
