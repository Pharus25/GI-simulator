import { useLayoutEffect, useRef, useState, type PointerEvent } from 'react';
import { ELEMENT_COLORS, formatNumber } from '../model/labels';
import type { BattleSummary, Catalog, EnergyEvent, EnergyTrack } from '../model/types';

/** 每个角色一张小图：横轴是战斗时间（各图对齐），纵轴是 0 到能量上限，虚线是满能量。 */

const HEIGHT = 92;
const PAD = { left: 34, right: 14, top: 10, bottom: 8 };
const AXIS = 18; // 每张图下方的时间刻度
const SNAP = 8; // 指针离事件多少像素内算「指着这次变化」

export function useWidth() {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const node = ref.current;
    if (!node) return;
    const observer = new ResizeObserver(([entry]) => setWidth(Math.floor(entry.contentRect.width)));
    observer.observe(node);
    setWidth(Math.floor(node.getBoundingClientRect().width));
    return () => observer.disconnect();
  }, []);
  return [ref, width] as const;
}

export function tickStep(seconds: number, width: number): number {
  const most = Math.max(2, Math.floor(width / 72));
  return [1, 2, 5, 10, 15, 20, 30, 60, 120].find((step) => seconds / step <= most) ?? 300;
}

/** 某一帧结束时的能量（同一帧的多次变化取最后一次）。 */
function energyAt(track: EnergyTrack, frame: number): number {
  let value = track.initial;
  for (const event of track.events) {
    if (event.frame > frame) break;
    value = event.after;
  }
  return value;
}

function describe(event: EnergyEvent, nameOf: (id: number) => string): string {
  if (event.source !== undefined && event.source !== null) {
    return `拾取${nameOf(event.source)}的 ${formatNumber(event.count ?? 0, Number.isInteger(event.count) ? 0 : 1)} 个${event.element ?? ''}微粒`;
  }
  return event.reason;
}

function signed(change: number | null): string {
  if (change === null) return '';
  return `${change < 0 ? '−' : '+'}${formatNumber(Math.abs(change), 1)}`;
}

function wastedNote(event: EnergyEvent): string {
  return event.wasted ? `溢出 ${formatNumber(event.wasted, 1)}` : '';
}

/** 获得的能量按来源汇总（含溢出的部分，满能量时也能看出来源）：微粒按产出者，其他按原因。 */
function sources(track: EnergyTrack, nameOf: (id: number) => string): [string, number][] {
  const totals = new Map<string, number>();
  for (const event of track.events) {
    const amount = Math.max(0, event.change ?? 0) + (event.wasted ?? 0);
    if (amount <= 0) continue;
    const key = event.source !== undefined && event.source !== null ? `${nameOf(event.source)}的微粒` : event.reason;
    totals.set(key, (totals.get(key) ?? 0) + amount);
  }
  return [...totals].sort((a, b) => b[1] - a[1]);
}

interface PanelProps {
  track: EnergyTrack;
  name: string;
  color: { solid: string; tint: string };
  width: number;
  duration: number;
  rotationStarts: number[];
  ticks: number[];
  hover: number | null;
  onHover: (frame: number | null) => void;
  nameOf: (id: number) => string;
}

function EnergyPanel({ track, name, color, width, duration, rotationStarts, ticks, hover, onHover, nameOf }: PanelProps) {
  const [open, setOpen] = useState(false);
  const plotW = Math.max(1, width - PAD.left - PAD.right);
  const x = (frame: number) => PAD.left + (frame / Math.max(1, duration)) * plotW;
  const y = (energy: number) => PAD.top + (1 - energy / track.max) * (HEIGHT - PAD.top - PAD.bottom);
  const totalH = HEIGHT + AXIS;

  let line = `M${x(0)},${y(track.initial)}`;
  for (const event of track.events) line += `H${x(event.frame)}V${y(event.after)}`;
  line += `H${x(duration)}`;
  const area = `${line}V${y(0)}H${x(0)}Z`;

  const bursts = track.events.filter((e) => e.reason === '施放元素爆发');
  const gained = track.events.reduce((sum, e) => sum + (e.change && e.change > 0 ? e.change : 0), 0);
  const wasted = track.events.reduce((sum, e) => sum + (e.wasted ?? 0), 0);
  const from = sources(track, nameOf);

  // 指着的那一帧附近（SNAP 像素内）最近的一组同帧变化。
  const near = hover === null ? [] : track.events.filter((e) => Math.abs(x(e.frame) - x(hover)) <= SNAP);
  const closest = near.length ? near.reduce((a, b) => (Math.abs(b.frame - hover!) < Math.abs(a.frame - hover!) ? b : a)).frame : null;
  const pointed = near.filter((e) => e.frame === closest);
  const shownFrame = pointed.length ? pointed[0].frame : hover;
  const value = shownFrame === null ? null : energyAt(track, shownFrame);

  const move = (event: PointerEvent<SVGRectElement>) => {
    const box = event.currentTarget.getBoundingClientRect();
    const frame = ((event.clientX - box.left) / box.width) * duration;
    onHover(Math.max(0, Math.min(duration, Math.round(frame))));
  };

  return (
    <div className="energy-panel">
      <div className="energy-head">
        <b>{name}</b>
        <span className="small muted grow">
          上限 {formatNumber(track.max)} · 爆发 {bursts.length} 次 · 共获得 {formatNumber(gained, 1)} 点
          {wasted > 0 && ` · 满能量溢出 ${formatNumber(wasted, 1)} 点`}
        </span>
        {value !== null && shownFrame !== null && (
          <span className="small energy-readout">
            {(shownFrame / 60).toFixed(2)} 秒 · <b>{formatNumber(value, 1)}</b> / {formatNumber(track.max)}
          </span>
        )}
      </div>
      <div style={{ position: 'relative' }}>
        <svg width={width} height={totalH} role="img" aria-label={`${name}的能量变化，上限 ${track.max}，爆发 ${bursts.length} 次`} style={{ display: 'block' }}>
          {ticks.map((s) => (
            <line key={s} x1={x(s * 60)} x2={x(s * 60)} y1={PAD.top} y2={y(0) + 4} stroke="var(--line)" strokeOpacity={0.6} />
          ))}
          {rotationStarts.map((frame) => (
            <line key={frame} x1={x(frame)} x2={x(frame)} y1={PAD.top} y2={HEIGHT - PAD.bottom} stroke="var(--line)" strokeDasharray="2 3" />
          ))}
          <line x1={PAD.left} x2={width - PAD.right} y1={y(0)} y2={y(0)} stroke="var(--line)" />
          <line x1={PAD.left} x2={width - PAD.right} y1={y(track.max)} y2={y(track.max)} stroke="var(--muted)" strokeOpacity={0.5} strokeDasharray="4 4" />
          <text x={PAD.left - 6} y={y(track.max) + 4} textAnchor="end" className="energy-tick">{formatNumber(track.max)}</text>
          <text x={PAD.left - 6} y={y(0) + 4} textAnchor="end" className="energy-tick">0</text>
          <path d={area} fill={color.tint} fillOpacity={0.7} />
          <path d={line} fill="none" stroke={color.solid} strokeWidth={2} strokeLinejoin="round" />
          {bursts.map((event, i) => (
            <circle key={i} cx={x(event.frame)} cy={y(event.after - (event.change ?? 0))} r={4} fill={color.solid} stroke="white" strokeWidth={2} />
          ))}
          {ticks.map((s) => (
            <text key={s} x={x(s * 60)} y={y(0) + 16} textAnchor="middle" className="energy-tick">{s} 秒</text>
          ))}
          {shownFrame !== null && value !== null && (
            <>
              <line x1={x(shownFrame)} x2={x(shownFrame)} y1={PAD.top} y2={HEIGHT - PAD.bottom} stroke="var(--ink)" strokeOpacity={0.35} />
              <circle cx={x(shownFrame)} cy={y(value)} r={4} fill="white" stroke={color.solid} strokeWidth={2} />
            </>
          )}
          <rect x={PAD.left} y={0} width={plotW} height={HEIGHT} fill="transparent"
            onPointerMove={move} onPointerLeave={() => onHover(null)} style={{ cursor: 'crosshair' }} />
        </svg>
        {pointed.length > 0 && shownFrame !== null && (
          <div className="energy-tip" style={x(shownFrame) > width / 2 ? { right: width - x(shownFrame) + 10 } : { left: x(shownFrame) + 10 }}>
            {pointed.map((event, i) => (
              <div key={i}>
                <span className="grow">{describe(event, nameOf)}</span>
                {event.wasted ? <span className="muted">{wastedNote(event)}</span> : null}
                <b>{signed(event.change)}</b>
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="small muted energy-foot">
        {from.length ? <>来源{wasted > 0 && '（含溢出）'}：{from.slice(0, 4).map(([label, amount]) => `${label} ${formatNumber(amount, 1)}`).join(' · ')}</> : '这场战斗里没有获得能量。'}
        {track.events.length > 0 && (
          <> · <button type="button" className="link-btn" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? '收起明细' : `明细（${track.events.length} 条）`}</button></>
        )}
      </div>
      {open && (
        <div className="energy-list">
          {track.events.map((event, i) => (
            <div key={i}>
              <span className="muted">{(event.frame / 60).toFixed(2)} 秒</span>
              <span>{describe(event, nameOf)}{event.wasted ? <span className="muted"> · {wastedNote(event)}</span> : null}</span>
              <b>{signed(event.change)}</b>
              <span className="muted">→ {formatNumber(event.after, 1)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function EnergyChart({ result, catalog }: { result: BattleSummary; catalog: Catalog | null }) {
  const [ref, width] = useWidth();
  const [hover, setHover] = useState<number | null>(null);
  const nameOf = (id: number) => result.names[String(id)] ?? String(id);
  const duration = Math.max(1, result.duration_frames);
  const seconds = duration / 60;
  const step = tickStep(seconds, width);
  const ticks = Array.from({ length: Math.floor(seconds / step) + 1 }, (_, i) => i * step);
  const rotationStarts = result.rotations.length > 1 ? result.rotations.slice(1).map((r) => r.start_frame) : [];
  const tracks = result.energy ?? [];
  const charted = tracks.filter((t) => t.max > 0);
  const none = tracks.filter((t) => t.max <= 0);

  return (
    <section className="card card-pad">
      <h2 className="serif" style={{ margin: '0 0 4px', fontSize: 19, fontWeight: 600 }}>能量变化</h2>
      <div className="small muted" style={{ marginBottom: 14 }}>
        每张图从 0 到能量上限，虚线是充满；实心圆点是施放元素爆发{rotationStarts.length > 0 && '，竖点线是每一轮的开始'}。指着图上的位置看当时的能量和那一刻的变化。
      </div>
      {!tracks.length && <div className="muted">这份报告没有能量数据，重新模拟一次即可看到。</div>}
      <div ref={ref}>
        {width > 0 && charted.map((track) => {
          const element = catalog?.characters.find((c) => c.id === track.id)?.element;
          const color = element ? ELEMENT_COLORS[element] : { solid: '#8A8F9C', tint: '#E9E6DF' };
          return (
            <EnergyPanel key={track.id} track={track} name={nameOf(track.id)} color={color} width={width} duration={duration}
              rotationStarts={rotationStarts} ticks={ticks} hover={hover} onHover={setHover} nameOf={nameOf} />
          );
        })}
      </div>
      {none.length > 0 && (
        <div className="small muted" style={{ marginTop: 12 }}>
          {none.map((t) => nameOf(t.id)).join('、')}不使用元素能量，没有画图。
        </div>
      )}
    </section>
  );
}
