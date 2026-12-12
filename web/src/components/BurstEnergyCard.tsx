import { isShort, summarizeBursts } from '../model/energy';
import { formatNumber } from '../model/labels';
import type { BattleSummary } from '../model/types';

/** 「爆发无视能量」的结果：每个角色每次开 Q 时差多少能量。没开这个选项时不显示。 */
export function BurstEnergyCard({ result, colorOf }: { result: BattleSummary; colorOf: Map<number, string> }) {
  const groups = summarizeBursts(result.burst_energy ?? []);
  if (!groups.length) return null;
  const order = Object.keys(result.names).map(Number);
  groups.sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
  return (
    <section className="card card-pad">
      <h2 className="serif" style={{ margin: '0 0 10px', fontSize: 19, fontWeight: 600 }}>开 Q 时差多少能量</h2>
      {groups.map((g) => (
        <div key={g.id} className="burst-row">
          <div className="burst-head">
            <span className="swatch" style={{ background: colorOf.get(g.id) ?? 'var(--muted)' }} />
            <b>{result.names[String(g.id)] ?? g.id}</b>
            <span className="small muted">
              {g.resource === '元素能量' ? '' : `${g.resource} · `}开 Q {g.bursts.length} 次 ·{' '}
              {g.short ? <>{g.short} 次不够，平均差 {formatNumber(g.average, 1)}，<b className="burst-worst">最多差 {formatNumber(g.most, 1)}</b></> : '每次都够'}
            </span>
          </div>
          <div className="burst-list">
            {g.bursts.map((b, i) => (
              <span key={i} className={isShort(b) ? 'burst-chip burst-chip-short' : 'burst-chip'}
                title={`当时 ${formatNumber(b.available, 1)} / 需要 ${formatNumber(b.required)}`}>
                <span className="muted">{(b.frame / 60).toFixed(1)} 秒</span>
                {isShort(b) ? <><b>差 {formatNumber(b.missing, 1)}</b><span className="muted">{formatNumber(b.available, 1)}/{formatNumber(b.required)}</span></> : '够'}
              </span>
            ))}
          </div>
        </div>
      ))}
    </section>
  );
}
