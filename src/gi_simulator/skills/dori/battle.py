"""多莉的时间相关特例：
- 战技断除烦恼炮第 0 帧快照，第 16 帧出手 + travel 帧（默认 10 帧）命中，9 秒冷却从第 16 帧起算；
- 断除烦恼炮命中后产 2 颗雷微粒（1.5 秒限频），并在第 46、59 帧（1 命再加第 59 帧）命中售后服务弹（命中帧快照，共用战技 ICD）；
- 突破四：每次战技的断除烦恼炮或售后服务弹首次命中敌人时，按该攻击快照充能每 100% 回 5 点能量（至多 15 点）；
- 爆发第 0 帧快照，第 4 帧消耗 80 能量，第 1 帧起算 20 秒冷却；
- 第 11 帧召唤灯中幽精（持续 12 秒，再次施放时替换旧幽精）；第 11 帧起每 120 帧共 6 次治疗与固定回能（实时生命上限、施放时快照治疗加成；2 命同帧发射镇灵炮，出手快照、c2_travel 默认 10 帧后命中）；
- 第 28 帧起每 24 帧共 32 次连接伤害（施放时快照，180 帧独立 ICD），每跳为当前场上角色按 180 帧限频附雷（无附着 0.8U、已有附着 1.0U，持续 9.5 秒）并检查 4 命加成（持续 48 帧）；
- 突破一：灯中幽精存在期间，当前场上角色触发雷相关反应后缩短战技冷却 1 秒，3 秒限频；
- 6 命：施放战技后 3 秒（180 帧）雷元素附魔；普攻开始与命中时附魔均有效且多莉在场时，命中全队治疗 4% 生命上限（0.1 秒限频）。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.extensions.registry import character_registration
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ReactionEvent
from .actions import cast_after_sales, cast_burst_connector, cast_c2_jinni_toop
from .definition import (
    A1_COOLDOWN_REDUCTION_FRAMES,
    A1_ICD_FRAMES,
    A1_NAME,
    A4_NAME,
    BURST_CONNECTOR_FIRST_FRAME,
    BURST_CONNECTOR_INTERVAL_FRAMES,
    BURST_CONNECTOR_TICKS,
    BURST_DURATION_FRAMES,
    BURST_HEAL_FIRST_FRAME,
    BURST_HEAL_INTERVAL_FRAMES,
    BURST_HEAL_TICKS,
    BURST_JINNI_START_FRAME,
    BURST_SELF_AURA_DURATION_FRAMES,
    BURST_SELF_AURA_ICD_FRAMES,
    BURST_SELF_AURA_NEW_UNITS,
    BURST_SELF_AURA_REFRESH_UNITS,
    C1_EXTRA_ROUNDS,
    C2_DEFAULT_TRAVEL_FRAMES,
    C4_ENERGY_THRESHOLD,
    C4_HEAL_BONUS_THRESHOLD,
    C4_NAME,
    C6_HEAL_ICD_FRAMES,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SKILL_AFTER_SALES_COUNT,
    SKILL_AFTER_SALES_DELAYS,
    SKILL_DEFAULT_TRAVEL_FRAMES,
    SKILL_PARTICLES,
    SKILL_PARTICLE_GATE_FRAMES,
    SKILL_RELEASE_FRAME,
)
from .mechanics import (
    a4_energy_event,
    burst_energy_event,
    burst_healing_effect,
    c4_er_effect,
    c4_heal_effect,
    c6_healing_effect,
    expire_in_place,
    is_a1_reaction,
    record_rule,
)
from .models import DoriState

TALENT_CATEGORIES = {
    "after_sales_round": "skill",
    "jinni_connector": "burst",
    "c2_jinni_toop": "burst",
}

ACTION_PARAMS = {
    "skill": frozenset({"travel"}),
    "burst": frozenset({"c2_travel"}),
}


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, "key", "") or (act.source.key if getattr(act, "source", None) else "")


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _snapshot_stats(world, index: int, owner_id: int, snapshot):
    if snapshot is None:
        return resolve_member_stats(world, index)
    temp_world = world.model_copy(update={"stat_snapshot": snapshot})
    return resolve_member_stats(temp_world, index)


def battle_adapter() -> BattleAdapter:
    skill_state = {"cast_seq": 0}
    a4_triggered_casts: set[int] = set()
    after_sales_cast_id: dict[int, tuple[object, int]] = {}
    c6_normal_executions: dict[int, object] = {}
    # 每名角色上次被附雷的帧（附雷按角色各 180 帧限频）
    last_self_aura_frame: dict[int, int] = {}

    def initialize(ctx, supplied):
        if ctx.state is None:
            ctx.world.character_states[CHARACTER_ID] = DoriState()
        ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == "skill":
            travel = ctx.action_params.get("travel", SKILL_DEFAULT_TRAVEL_FRAMES)
            if travel < 0:
                raise ValueError("dori.skill travel must be non-negative")
            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [float(SKILL_RELEASE_FRAME + travel)]

    def sample_cast(ctx, execution):
        key = _action_key(execution)
        cons = _cons(ctx)

        if key.startswith("normal_attack_"):
            if cons >= 6 and ctx.state is not None and ctx.state.c6_infusion:
                c6_normal_executions[id(execution)] = execution
            return

        if key == "skill":
            skill_state["cast_seq"] += 1
            after_sales_cast_id[id(execution)] = (execution, skill_state["cast_seq"])
            return

        if key == "burst":
            cast_frame = execution.start
            burst_ver = ctx.version("dori.burst")
            burst_level = DEFINITION.action_level(ctx.world, "combat3")
            burst_snap = capture_stat_snapshot(ctx.world, ctx.index)
            snap_stats = _snapshot_stats(ctx.world, ctx.index, CHARACTER_ID, burst_snap)
            if ctx.state is not None:
                ctx.state.burst_snap_heal_bonus = snap_stats["healing_bonus"]
                ctx.state.jinni_active = False

            c2_travel = ctx.action_params.get("c2_travel", C2_DEFAULT_TRAVEL_FRAMES)
            if c2_travel < 0:
                raise ValueError("dori.burst c2_travel must be non-negative")

            # 第 11 帧幽精出现，按本地持续时间 12 秒（720 帧）于第 731 帧结束
            def activate_jinni():
                if not ctx.current("dori.burst", burst_ver) or ctx.state is None:
                    return
                ctx.state.jinni_active = True

            def deactivate_jinni():
                if not ctx.current("dori.burst", burst_ver) or ctx.state is None:
                    return
                ctx.state.jinni_active = False

            ctx.schedule(cast_frame + BURST_JINNI_START_FRAME, activate_jinni, priority=0)
            ctx.schedule(
                cast_frame + BURST_JINNI_START_FRAME + BURST_DURATION_FRAMES,
                deactivate_jinni,
                priority=0,
            )

            # 第 28 帧起每 24 帧共 32 次连接伤害（施放时一次性排好）
            for i in range(BURST_CONNECTOR_TICKS):
                tick_frame = cast_frame + BURST_CONNECTOR_FIRST_FRAME + BURST_CONNECTOR_INTERVAL_FRAMES * i

                def connector_tick(ver=burst_ver, snap=burst_snap, lv=burst_level):
                    if not ctx.current("dori.burst", ver):
                        return
                    ctx.start_action(cast_burst_connector(level=lv, level_mode="final"), snapshot=snap)

                    active_idx = ctx.world.active_index
                    active_member = ctx.world.party[active_idx]
                    active_id = active_member.character.id

                    last_f = last_self_aura_frame.get(active_id)
                    if last_f is None or ctx.frame > last_f + BURST_SELF_AURA_ICD_FRAMES:
                        # gcsim：角色身上没有任何自身附着时 20/25（0.8U），否则 25/25（1.0U），持续 9.5 秒
                        units = BURST_SELF_AURA_REFRESH_UNITS if ctx.self_aura_elements else BURST_SELF_AURA_NEW_UNITS
                        ctx.apply_self_aura("electro", BURST_SELF_AURA_DURATION_FRAMES, units)
                        last_self_aura_frame[active_id] = ctx.frame

                    if _cons(ctx) >= 4:
                        applied = []
                        health = ctx.world.health_states.get(active_id)
                        hp_ratio = 1.0 if health is None or health.maximum <= 0 else health.current / health.maximum
                        if hp_ratio < C4_HEAL_BONUS_THRESHOLD:
                            applied.append(c4_heal_effect(active_idx))
                        energy = ctx.world.equipment_states[active_id].energy
                        energy_max = character_registration(active_id).energy_max or 0.0
                        if energy_max > 0 and energy / energy_max < C4_ENERGY_THRESHOLD:
                            applied.append(c4_er_effect(active_idx))
                        if applied:
                            ctx.run_effects(ActionEffects(applied_effects=applied), C4_NAME)

                ctx.schedule(tick_frame, connector_tick)

            # 第 11 帧起每 120 帧共 6 次治疗与固定回能（2 命同时发射镇灵炮）
            for i in range(BURST_HEAL_TICKS):
                heal_frame = cast_frame + BURST_HEAL_FIRST_FRAME + BURST_HEAL_INTERVAL_FRAMES * i

                def heal_tick(ver=burst_ver, lv=burst_level, travel=c2_travel):
                    if not ctx.current("dori.burst", ver):
                        return
                    active_member = ctx.world.party[ctx.world.active_index]
                    active_id = active_member.character.id

                    if _cons(ctx) >= 2:
                        c2_snap = capture_stat_snapshot(ctx.world, ctx.index)
                        ctx.schedule(
                            ctx.frame + travel,
                            lambda s=c2_snap, v=ver: (
                                ctx.start_action(cast_c2_jinni_toop(), snapshot=s)
                                if ctx.current("dori.burst", v)
                                else None
                            ),
                        )

                    ctx.run_effects(
                        ActionEffects(
                            healings=[burst_healing_effect(lv)],
                            energy_events=[burst_energy_event(active_id, lv)],
                        ),
                        "dori.burst_heal",
                    )

                ctx.schedule(heal_frame, heal_tick)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != CHARACTER_ID:
            return
        source_key = source.key

        if source_key == "skill_shot":
            if ctx.ready("skill_particles"):
                ctx.gate("skill_particles", SKILL_PARTICLE_GATE_FRAMES, inclusive=True)
                ctx.particles(SKILL_PARTICLES, "electro")

            entry = after_sales_cast_id.pop(id(execution), None)
            cast_id = entry[1] if entry is not None and entry[0] is execution else None
            if cast_id is not None:
                skill_level = DEFINITION.action_level(ctx.world, "combat2")
                rounds = SKILL_AFTER_SALES_COUNT + (C1_EXTRA_ROUNDS if _cons(ctx) >= 1 else 0)
                # gcsim 在断除烦恼炮命中的回调里排队售后服务弹（快照延迟 0），各发在命中时锁定此刻的面板。
                rounds_snapshot = capture_stat_snapshot(ctx.world, ctx.index)
                for idx in range(rounds):
                    delay = SKILL_AFTER_SALES_DELAYS[idx]

                    def launch_after_sales(cid=cast_id, lv=skill_level, snap=rounds_snapshot):
                        round_exec = ctx.start_action(cast_after_sales(level=lv, level_mode="final"), snapshot=snap)
                        if round_exec is not None:
                            after_sales_cast_id[id(round_exec)] = (round_exec, cid)

                    ctx.schedule(ctx.frame + delay, launch_after_sales)

                if ctx.member.character.ascension >= 4 and cast_id not in a4_triggered_casts:
                    a4_triggered_casts.add(cast_id)
                    er = _snapshot_stats(ctx.world, ctx.index, CHARACTER_ID, execution.snapshot)["energy_recharge"]
                    ctx.run_effects(ActionEffects(energy_events=[a4_energy_event(er)]), A4_NAME)
                    record_rule("a4", True, f"{A4_NAME}：断除烦恼炮命中恢复能量", energy_recharge=er)

        elif source_key == "skill_after_sales":
            entry = after_sales_cast_id.pop(id(execution), None)
            cast_id = entry[1] if entry is not None and entry[0] is execution else None
            if cast_id is not None and ctx.member.character.ascension >= 4 and cast_id not in a4_triggered_casts:
                a4_triggered_casts.add(cast_id)
                er = _snapshot_stats(ctx.world, ctx.index, CHARACTER_ID, execution.snapshot)["energy_recharge"]
                ctx.run_effects(ActionEffects(energy_events=[a4_energy_event(er)]), A4_NAME)
                record_rule("a4", True, f"{A4_NAME}：售后服务弹首次命中恢复能量", energy_recharge=er)

        elif skill.damage_type == "normal":
            started_infused = c6_normal_executions.get(id(execution)) is execution
            if (
                _cons(ctx) >= 6
                and started_infused
                and ctx.world.active_index == ctx.index
                and ctx.state is not None
                and ctx.state.c6_infusion
                and ctx.ready("c6_heal")
            ):
                ctx.gate("c6_heal", C6_HEAL_ICD_FRAMES, inclusive=True)
                ctx.run_effects(ActionEffects(healings=[c6_healing_effect()]), C6_NAME)
                record_rule("c6", True, f"{C6_NAME}：普攻命中全队治疗")

    def on_event(ctx, event):
        if not isinstance(event, ReactionEvent):
            return
        if ctx.member.character.ascension < 1:
            return
        if ctx.state is None or not ctx.state.jinni_active:
            return
        active_id = ctx.world.party[ctx.world.active_index].character.id
        if event.source_id != active_id:
            return
        if not is_a1_reaction(event):
            return
        if not ctx.ready("a1_icd"):
            return
        ctx.gate("a1_icd", A1_ICD_FRAMES, inclusive=True)
        ctx.reduce_cooldown("skill", A1_COOLDOWN_REDUCTION_FRAMES)
        record_rule("a1", True, f"{A1_NAME}：战技冷却缩短 1 秒", reaction=event.reaction.value)

    def expire_state(ctx, key, target):
        return expire_in_place(ctx.state, key)

    return BattleAdapter(
        normal_count=3,
        talent_categories=TALENT_CATEGORIES,
        action_params=ACTION_PARAMS,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        on_event=on_event,
        expire_state=expire_state,
    )
