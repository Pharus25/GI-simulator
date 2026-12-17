import { useLayoutEffect, useMemo, useRef, useState } from 'react';
import { actionLabel, ELEMENT_COLORS, formatNumber, type ActionTone } from '../model/labels';
import { activeAt, dotRadius, elementOf, fitLabel, onFieldSpans } from '../model/timeline';
import type { BattleSummary, Catalog } from '../model/types';
import { tickStep, useWidth } from './EnergyChart';

/**
 * 每个角色一条泳道：上面的色块是在场动作（从开始到能接下一个动作），下面的细线是在场时间，
 * 圆点是伤害（大小按伤害，颜色按元素，金边是反应）。横轴是战斗时间，可以缩放、横向滚动。
 */

const NAMES_W = 92;
const AXIS_H = 36;
const LANE_H = 58;
const BAR = { top: 8, height: 22 };
const FIELD_Y = 35;
const DOT_Y = 46;
const PAD_RIGHT = 16;
const SCALES = [['fit', '全览'], [60, '1×'], [120, '2×'], [240, '4×']] as const;
type Scale = (typeof SCALES)[number][0];

const TONE_STYLE: Record<ActionTone, { fill: string; stroke: string; text: string; dash?: string }> = {
  skill: { fill: 'var(--ice-tint)', stroke: 'var(--ice-line)', text: 'var(--ice-ink)' },
  burst: { fill: 'var(--gold-tint)', stroke: 'var(--gold-line)', text: '#6e5320' },
  plain: { fill: '#fff', stroke: 'var(--line-2)', text: 'var(--ink-2)' },
  move: { fill: 'transparent', stroke: 'var(--line-2)', text: 'var(--muted)', dash: '3 3' },
};
const PHYSICAL = '#8A8F9C';

interface Tip {
  x: number;
  y: number;
  title: string;
  lines: string[];
}

const seconds = (frame: number) => `${(frame / 60).toFixed(2)} 秒`;

export function TimelineChart({ result, catalog, onJump }: {
  result: BattleSummary;
  catalog: Catalog | null;
  /** 点击伤害点：跳到逐段伤害里的这一行（result.logs 的下标）。 */
  onJump: (index: number) => void;
}) {
  const timeline = result.timeline;
  const [ref, width] = useWidth();
  const scrollRef = useRef<HTMLDivElement>(null);
  const duration = Math.max(1, result.duration_frames);
  const viewW = Math.max(1, width - NAMES_W);
  const fitPps = Math.max(1, (viewW - PAD_RIGHT) / (duration / 60));
  const [scale, setScale] = useState<Scale>(() => (duration / 60 <= 20 ? 'fit' : 60));
  const pps = scale === 'fit' ? fitPps : Math.max(scale, fitPps);
  const plotW = (duration / 60) * pps;
  const totalW = plotW + PAD_RIGHT;
  const x = (frame: number) => (frame / 60) * pps;
  const [tip, setTip] = useState<Tip | null>(null);

  // 缩放时保持视野中央的时刻不变。
  const center = useRef<number | null>(null);
  const zoom = (next: Scale) => {
    const node = scrollRef.current;
    if (node) center.current = ((node.scrollLeft + node.clientWidth / 2) / pps) * 60;
    setScale(next);
    setTip(null);
  };
  useLayoutEffect(() => {
    const node = scrollRef.current;
    if (node && center.current !== null) {
      node.scrollLeft = Math.max(0, x(center.current) - node.clientWidth / 2);
      center.current = null;
    }
  });

  const party = timeline?.party ?? [];
  const laneOf = useMemo(() => new Map(party.map((id, i) => [id, i])), [party]);
  const spans = useMemo(() => (timeline ? onFieldSpans(timeline, duration) : []), [timeline, duration]);
  const maxHit = useMemo(() => result.logs.reduce((m, l) => Math.max(m, l.amount), 0), [result]);
  const nameOf = (id: number) => result.names[String(id)] ?? String(id);
  const infoOf = (id: number) => catalog?.characters.find((c) => c.id === id);
  const colorOf = (id: number) => {
    const element = infoOf(id)?.element;
    return element ? ELEMENT_COLORS[element].solid : PHYSICAL;
  };
  const laneY = (lane: number) => AXIS_H + lane * LANE_H;
  const height = AXIS_H + party.length * LANE_H;

  const durationS = duration / 60;
  const step = tickStep(durationS, plotW);
  const ticks = Array.from({ length: Math.floor(durationS / step) + 1 }, (_, i) => i * step);
  const minor = pps >= 100 ? Array.from({ length: Math.floor(durationS * 4) + 1 }, (_, i) => i / 4).filter((s) => s % step) : [];
  const rotations = result.rotations.length > 1 ? result.rotations : [];
  // 整套重复时每轮同名，改用序号。
  const sameNames = new Set(rotations.map((r) => r.name)).size < rotations.length;

  const show = (event: { currentTarget: Element }, title: string, lines: string[]) => {
    const box = event.currentTarget.getBoundingClientRect();
    const host = event.currentTarget.closest('svg')!.getBoundingClientRect();
    setTip({ x: box.left - host.left + box.width / 2, y: box.bottom - host.top + 6, title, lines });
  };

  const hide = () => setTip(null);

  if (!timeline) {
    return (
      <section className="card card-pad">
        <h2 className="serif" style={{ margin: '0 0 4px', fontSize: 19, fontWeight: 600 }}>时间轴</h2>
        <div className="muted">这份报告没有时间轴数据，重新模拟一次即可看到。</div>
      </section>
    );
  }

  return (
    <section className="card card-pad">
      <div className="timeline-head">
        <div className="grow">
          <h2 className="serif" style={{ margin: '0 0 4px', fontSize: 19, fontWeight: 600 }}>时间轴</h2>
          <div className="small muted">
            色块是在场动作，长度到能接下一个动作为止；细线是谁在场；圆点是伤害，大小按伤害、颜色按元素，金边是反应，点一下看这一段的明细。
          </div>
        </div>
        <div className="seg" role="group" aria-label="缩放">
          {SCALES.map(([value, label]) => (
            <button key={String(value)} type="button" aria-pressed={scale === value} onClick={() => zoom(value)}>{label}</button>
          ))}
        </div>
      </div>
      <div className="timeline-legend small muted">
        <span><i className="timeline-key" style={{ background: TONE_STYLE.skill.fill, borderColor: TONE_STYLE.skill.stroke }} />战技</span>
        <span><i className="timeline-key" style={{ background: TONE_STYLE.burst.fill, borderColor: TONE_STYLE.burst.stroke }} />爆发</span>
        <span><i className="timeline-key" style={{ background: TONE_STYLE.plain.fill, borderColor: TONE_STYLE.plain.stroke }} />普攻、重击等</span>
        <span><i className="timeline-key" style={{ borderStyle: 'dashed', borderColor: TONE_STYLE.move.stroke }} />冲刺、走动、等待</span>
        <span>后台召唤物与协同攻击只画伤害点</span>
      </div>

      <div ref={ref} className="timeline-body">
        {width > 0 && (
          <>
            <div className="timeline-names" style={{ width: NAMES_W, paddingTop: AXIS_H }}>
              {party.map((id) => (
                <div key={id} style={{ height: LANE_H }}>
                  <i style={{ background: colorOf(id) }} />
                  <b>{nameOf(id)}</b>
                </div>
              ))}
            </div>
            <div ref={scrollRef} className="timeline-scroll" onScroll={() => setTip(null)}>
              <div style={{ position: 'relative', width: totalW }}>
                <svg width={totalW} height={height} role="img" style={{ display: 'block' }}
                  aria-label={`时间轴：${party.length} 名角色，${timeline.actions.length} 个在场动作，${result.logs.length} 段伤害，共 ${durationS.toFixed(1)} 秒`}
                  onPointerLeave={hide}>
                  {rotations.map((r, i) => (
                    <g key={r.index}>
                      {i % 2 === 1 && <rect x={x(r.start_frame)} y={AXIS_H} width={x(r.end_frame) - x(r.start_frame)} height={height - AXIS_H} fill="var(--paper-2)" />}
                      {i > 0 && <line x1={x(r.start_frame)} x2={x(r.start_frame)} y1={4} y2={height} stroke="var(--gold-line)" strokeDasharray="2 3" />}
                      <text x={x(r.start_frame) + 4} y={13} className="timeline-round">{sameNames || !r.name ? `第 ${i + 1} 轮` : r.name}</text>
                    </g>
                  ))}
                  {party.map((id, lane) => lane > 0 && (
                    <line key={id} x1={0} x2={totalW} y1={laneY(lane)} y2={laneY(lane)} stroke="var(--paper-3)" />
                  ))}
                  {minor.map((s) => <line key={`m${s}`} x1={x(s * 60)} x2={x(s * 60)} y1={AXIS_H - 3} y2={AXIS_H} stroke="var(--line)" />)}
                  {ticks.map((s) => (
                    <g key={s}>
                      <line x1={x(s * 60)} x2={x(s * 60)} y1={AXIS_H - 6} y2={height} stroke="var(--line)" strokeOpacity={0.55} />
                      <text x={x(s * 60) + (s ? 0 : 2)} y={AXIS_H - 10} textAnchor={s ? 'middle' : 'start'} className="energy-tick">{s} 秒</text>
                    </g>
                  ))}

                  {spans.map((s, i) => laneOf.has(s.actor) && (
                    <rect key={i} x={x(s.start)} y={laneY(laneOf.get(s.actor)!) + FIELD_Y} width={Math.max(1, x(s.end) - x(s.start))} height={3} rx={1.5}
                      fill={colorOf(s.actor)} opacity={0.75} />
                  ))}
                  {timeline.swaps.map((s, i) => laneOf.has(s.from) && laneOf.has(s.to) && (
                    <line key={i} x1={x(s.frame)} x2={x(s.frame)} y1={laneY(laneOf.get(s.from)!) + FIELD_Y + 1.5} y2={laneY(laneOf.get(s.to)!) + FIELD_Y + 1.5}
                      stroke="var(--ink-2)" strokeOpacity={0.35} strokeDasharray="2 2" />
                  ))}

                  {timeline.waits.map((w, i) => {
                    const lane = laneOf.get(activeAt(spans, w.start) ?? -1);
                    if (lane === undefined) return null;
                    const wx = x(w.start);
                    const ww = Math.max(1, x(w.start + w.frames) - wx);
                    const label = w.reason === 'swap_cooldown' ? '等切人冷却' : '等待';
                    return (
                      <g key={`w${i}`} onPointerEnter={(e) => show(e, label, [`${seconds(w.start)} 起 · ${formatNumber(w.frames)} 帧`])} onPointerLeave={hide}>
                        <rect x={wx} y={laneY(lane) + BAR.top} width={ww} height={BAR.height} rx={4} fill="transparent" stroke="var(--line-2)" strokeDasharray="3 3" />
                        {ww > 40 && <text x={wx + ww / 2} y={laneY(lane) + BAR.top + 15} textAnchor="middle" className="timeline-label" fill="var(--muted)">{label}</text>}
                      </g>
                    );
                  })}

                  {timeline.actions.map((a, i) => {
                    const lane = laneOf.get(a.actor);
                    if (lane === undefined) return null;
                    const { label, tone } = actionLabel(a.action, infoOf(a.actor)?.action_labels);
                    const style = TONE_STYLE[tone];
                    const ax = x(a.start);
                    const aw = Math.max(1.5, x(a.end) - ax);
                    const text = fitLabel(label, aw);
                    return (
                      <g key={i} className="timeline-hit" onPointerLeave={hide}
                        onPointerEnter={(e) => show(e, `${nameOf(a.actor)} · ${label}`, [`${seconds(a.start)} – ${seconds(a.end)}`, `${formatNumber(a.end - a.start)} 帧`])}>
                        <rect x={ax + 0.5} y={laneY(lane) + BAR.top} width={Math.max(1, aw - 1)} height={BAR.height} rx={4}
                          fill={style.fill} stroke={style.stroke} strokeDasharray={style.dash} />
                        {text && <text x={ax + aw / 2} y={laneY(lane) + BAR.top + 15} textAnchor="middle" className="timeline-label" fill={style.text}>{text}</text>}
                      </g>
                    );
                  })}

                  {result.logs.map((log, i) => {
                    const lane = laneOf.get(log.actor);
                    if (lane === undefined) return null;
                    const element = elementOf(log.element);
                    const extra = [log.reaction, log.element].filter(Boolean).join(' · ');
                    return (
                      <circle key={i} className="timeline-dot" cx={x(log.frame)} cy={laneY(lane) + DOT_Y} r={dotRadius(log.amount, maxHit)}
                        fill={element ? ELEMENT_COLORS[element].solid : PHYSICAL} fillOpacity={0.85}
                        stroke={log.reaction ? 'var(--gold)' : '#fff'} strokeWidth={log.reaction ? 2 : 1}
                        onPointerEnter={(e) => show(e, `${nameOf(log.actor)} · ${log.skill}`, [
                          `${formatNumber(log.amount)}${extra ? ` · ${extra}` : ''}`, `${seconds(log.frame)} · 第 ${log.frame} 帧 · 点击看明细`])}
                        onPointerLeave={hide} onClick={() => onJump(i)} />
                    );
                  })}
                </svg>
                {tip && (
                  <div className="energy-tip timeline-tip" style={{ top: tip.y, ...(tip.x > totalW - 240 ? { right: totalW - tip.x - 12 } : { left: Math.max(0, tip.x - 12) }) }}>
                    <b>{tip.title}</b>
                    {tip.lines.map((line, i) => <div key={i} className="muted">{line}</div>)}
                  </div>
                )}
              </div>
            </div>
          </>
        )}
      </div>
    </section>
  );
}
