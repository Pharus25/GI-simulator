import { useState } from 'react';
import {
  ELEMENT_NAMES, formatNumber, formatPercent, MAIN_STAT_NAMES, PANEL_FIELDS, STAT_NAMES, WEAPON_MAIN_STATS, WEAPON_NAMES,
} from '../model/labels';
import { rollsToValue, switchArtifactMode, valueToRolls } from '../model/artifacts';
import type { ArtifactDrafts, Artifacts, Catalog, StatMap, SubstatInput, TeamMember } from '../model/types';
import {
  CHARACTER_MAX_LEVEL, defaultAscension, lockedPassives, validAscension, weaponMaxLevel, weaponMaxRefinement,
} from '../model/progression';
import { PickerField, type PickerFilter, type PickerItem } from './ItemPicker';
import { Avatar, Icon, NumberInput } from './ui';

type Tab = 'character' | 'weapon' | 'artifacts';
const RARITY_DOTS: Record<number, string> = { 5: '#c4934a', 4: '#8d6bb8', 3: '#5b88b0', 2: '#6a9a6e', 1: '#8a8a8a' };
const SLOTS: ['sands' | 'goblet' | 'circlet', string][] = [['sands', '时之沙'], ['goblet', '空之杯'], ['circlet', '理之冠']];

interface Props {
  member: TeamMember;
  index: number;
  catalog: Catalog;
  panel: StatMap | undefined;
  onChange: (member: TeamMember) => void;
  onCancel: () => void;
  onDone: () => void;
}

export function CharacterDrawer(props: Props) {
  const { member, catalog, panel, onChange } = props;
  const [tab, setTab] = useState<Tab>('artifacts');
  const info = catalog.characters.find((c) => c.key === member.character.id);
  const update = (patch: Partial<TeamMember>) => onChange({ ...member, ...patch });

  return (
    <>
      <div className="overlay" onClick={props.onDone} />
      <aside className="drawer" role="dialog" aria-modal="true" aria-labelledby="drawer-title" onKeyDown={(e) => e.key === 'Escape' && props.onDone()}>
        <div className="drawer-head">
          <Avatar name={info?.name ?? member.character.id} characterKey={member.character.id} element={info?.element} size={52} />
          <div style={{ flex: 1, minWidth: 0 }}>
            <div id="drawer-title" className="serif" style={{ fontSize: 22, fontWeight: 700 }}>{info?.name ?? member.character.id}</div>
            <div className="small muted">
              {info ? `${ELEMENT_NAMES[info.element]}元素 · ${WEAPON_NAMES[info.weapon] ?? info.weapon} · ` : ''}队伍第 {props.index + 1} 位
            </div>
          </div>
          <button type="button" className="icon-btn" aria-label="关闭配装面板" onClick={props.onDone}>
            <Icon name="close" />
          </button>
        </div>
        <div className="tabs" role="tablist" aria-label="配装分类">
          {([['character', '角色'], ['weapon', '武器'], ['artifacts', '圣遗物']] as [Tab, string][]).map(([id, label]) => (
            <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => setTab(id)}>{label}</button>
          ))}
        </div>
        <div className="drawer-body">
          {tab === 'character' && <CharacterTab {...props} update={update} />}
          {tab === 'weapon' && <WeaponTab member={member} catalog={catalog} weaponType={info?.weapon} update={update} />}
          {tab === 'artifacts' && (
            <ArtifactsTab
              artifacts={member.artifacts}
              drafts={member.artifact_drafts}
              catalog={catalog}
              element={info?.element}
              substatInput={member.substat_input ?? 'value'}
              onSubstatInput={(substat_input) => update({ substat_input })}
              onChange={(artifacts, drafts) => update(drafts ? { artifacts, artifact_drafts: drafts } : { artifacts })}
            />
          )}
          <PanelPreview panel={panel} element={info?.element} />
        </div>
        <div className="drawer-foot">
          <button type="button" className="btn" style={{ minHeight: 46 }} onClick={props.onCancel}>取消修改</button>
          <button type="button" className="btn-primary" style={{ minHeight: 46, flex: 1, width: 'auto', fontSize: 15 }} onClick={props.onDone}>完成</button>
        </div>
      </aside>
    </>
  );
}

function CharacterTab({ member, catalog, update }: Props & { update: (p: Partial<TeamMember>) => void }) {
  const talents = member.talents ?? { normal: 10, skill: 10, burst: 10 };
  const level = member.character.level ?? 90;
  const ascension = validAscension(level, member.character.ascension, CHARACTER_MAX_LEVEL);
  const locked = lockedPassives(ascension);
  // 旅行者的空 / 荧：天赋相同，动作帧与重击倍率不同；不选时按引擎默认的第一个。
  const variants = catalog.characters.find((c) => c.key === member.character.id)?.variants;
  return (
    <>
      {variants && (
        <div className="block">
          <h3 className="block-title">旅行者</h3>
          <div className="pills" role="group" aria-label="旅行者">
            {variants.map((v) => (
              <button key={v.key} type="button" className="pill" aria-pressed={(member.variant ?? variants[0].key) === v.key} onClick={() => update({ variant: v.key })}>{v.name}</button>
            ))}
          </div>
        </div>
      )}
      <div className="block">
        <h3 className="block-title">等级</h3>
        <LevelField
          label="角色等级"
          cap={CHARACTER_MAX_LEVEL}
          level={level}
          ascension={ascension}
          onChange={(lv, asc) => update({ character: { ...member.character, level: lv, ascension: asc } })}
        />
        {locked && <div className="hint">{locked}</div>}
      </div>
      <div className="block">
        <h3 className="block-title">命之座</h3>
        <div className="pills" role="group" aria-label="命之座">
          {[0, 1, 2, 3, 4, 5, 6].map((c) => (
            <button key={c} type="button" className="pill" aria-pressed={(member.constellation ?? 0) === c} onClick={() => update({ constellation: c })}>{c}</button>
          ))}
        </div>
      </div>
      <div className="block">
        <h3 className="block-title">天赋等级</h3>
        <div className="grid-3">
          {([['normal', '普通攻击'], ['skill', '元素战技'], ['burst', '元素爆发']] as const).map(([key, label]) => (
            <label key={key} className="field">
              {label}
              <NumberInput value={talents[key]} integer min={1} max={10} onChange={(v) => update({ talents: { ...talents, [key]: v } })} />
            </label>
          ))}
        </div>
        <div className="hint">填基础等级（1–10），命座带来的 +3 会自动加上。</div>
      </div>
    </>
  );
}

/** 等级输入（1 到上限）；突破阶段按已突破计算（80 级 = 突破 6 阶）。 */
function LevelField({ label, cap, level, ascension, onChange }: {
  label: string; cap: number; level: number; ascension: number; onChange: (level: number, ascension: number) => void;
}) {
  return (
    <div className="level-field">
      <NumberInput
        label={label}
        integer
        min={1}
        max={cap}
        value={level}
        style={{ width: 96 }}
        onChange={(lv) => onChange(lv, defaultAscension(lv, cap))}
      />
      <span className="small muted">级（1–{cap}） · 突破 {ascension} 阶</span>
    </div>
  );
}

const WEAPON_DEFAULT_LEVEL = 90;

function WeaponTab({ member, catalog, weaponType, update }: { member: TeamMember; catalog: Catalog; weaponType?: string; update: (p: Partial<TeamMember>) => void }) {
  const options = catalog.weapons.filter((w) => !weaponType || w.weapon === weaponType).sort((a, b) => b.rarity - a.rarity);
  const current = catalog.weapons.find((w) => w.key === member.weapon?.key);
  const weapon: NonNullable<TeamMember['weapon']> = member.weapon ?? { key: '', level: 90, ascension: 6, refinement: 1 };
  const cap = weaponMaxLevel(current?.rarity);
  const level = Math.min(weapon.level ?? cap, cap);
  const typeName = weaponType ? (WEAPON_NAMES[weaponType] ?? '') : '';
  const items: PickerItem[] = options.map((w) => ({
    key: w.key, name: w.name, rarity: w.rarity,
    subtitle: w.main_stat ? `副属性 ${WEAPON_MAIN_STATS[w.main_stat] ?? w.main_stat}` : '无副属性',
  }));
  const rarityFilters: PickerFilter[] = [5, 4, 3, 2, 1]
    .filter((r) => options.some((w) => w.rarity === r))
    .map((r) => ({ id: String(r), label: `${r} 星`, dot: RARITY_DOTS[r], match: (item) => item.rarity === r }));
  return (
    <>
      <div className="block">
        <h3 className="block-title">武器</h3>
        <PickerField
          kind="weapon"
          label="武器"
          over={`CHOISIR · ${typeName}武器`}
          items={items}
          selected={weapon.key}
          filters={rarityFilters}
          searchPlaceholder="搜索武器名字或英文"
          noneLabel="不装备武器"
          onChange={(key) => {
            // 换到不支持必定触发的武器时去掉这个开关，引擎不接受。
            const { always_proc, ...rest } = weapon;
            const next = catalog.weapons.find((w) => w.key === key);
            const keep = always_proc && next?.always_proc;
            // 一、二星武器只到 70 级且不能精炼：超出的等级降到上限，精炼回到 1。
            const nextCap = weaponMaxLevel(next?.rarity);
            const clamped = (rest.level ?? WEAPON_DEFAULT_LEVEL) > nextCap ? { level: nextCap, ascension: defaultAscension(nextCap, nextCap) } : {};
            const refinement = Math.min(rest.refinement ?? 1, weaponMaxRefinement(next?.rarity));
            update({ weapon: key ? { ...rest, ...clamped, refinement, key, ...(keep ? { always_proc } : {}) } : undefined });
          }}
        />
      </div>
      {member.weapon && (
        <>
          <div className="block">
            <h3 className="block-title">精炼</h3>
            <div className="pills" role="group" aria-label="精炼等级">
              {[1, 2, 3, 4, 5].slice(0, weaponMaxRefinement(current?.rarity)).map((r) => (
                <button key={r} type="button" className="pill" aria-pressed={(weapon.refinement ?? 1) === r} onClick={() => update({ weapon: { ...weapon, refinement: r } })}>{r}</button>
              ))}
            </div>
          </div>
          {current?.always_proc && (
            <div className="block">
              <h3 className="block-title">被动触发</h3>
              <label className="check-line">
                <input type="checkbox" checked={weapon.always_proc ?? false} onChange={(e) => update({ weapon: { ...weapon, always_proc: e.target.checked } })} />
                必定触发
              </label>
            </div>
          )}
          <div className="block">
            <h3 className="block-title">等级</h3>
            <LevelField
              label="武器等级"
              cap={cap}
              level={level}
              ascension={validAscension(level, weapon.ascension, cap)}
              onChange={(lv, asc) => update({ weapon: { ...weapon, level: lv, ascension: asc } })}
            />
          </div>
        </>
      )}
    </>
  );
}

function ArtifactsTab({ artifacts, drafts, catalog, element, substatInput, onSubstatInput, onChange }: {
  artifacts?: Artifacts; drafts?: ArtifactDrafts; catalog: Catalog; element?: string;
  substatInput: SubstatInput; onSubstatInput: (input: SubstatInput) => void;
  onChange: (a: Artifacts, drafts?: ArtifactDrafts) => void;
}) {
  const [showModes, setShowModes] = useState(false);
  const value: Artifacts = artifacts ?? {
    mode: 'manual',
    main_stats: { sands: 'attack_percent', goblet: element ? `${element}_damage_bonus` : 'attack_percent', circlet: 'crit_rate' },
    substats: {},
    sets: {},
  };
  const mains = 'main_stats' in value ? value.main_stats : { sands: 'attack_percent', goblet: 'attack_percent', circlet: 'crit_rate' };

  // 切换填法时，原来那种填法的内容存进草稿，切回来还在。
  const switchMode = (mode: Artifacts['mode']) => {
    if (mode === value.mode) return;
    const next = switchArtifactMode(value, drafts, mode);
    onChange(next.artifacts, next.drafts);
  };

  return (
    <>
      <SetPicker sets={value.sets} catalog={catalog} onChange={(sets) => onChange({ ...value, sets })} />
      {value.mode !== 'totals' && (
        <div className="block">
          <h3 className="block-title">主词条</h3>
          <div className="grid-3">
            {SLOTS.map(([slot, label]) => (
              <label key={slot} className="field">
                {label}
                <select className="select" value={mains[slot]} onChange={(e) => onChange({ ...value, main_stats: { ...mains, [slot]: e.target.value } } as Artifacts)}>
                  {catalog.stats.main[slot].map((stat) => <option key={stat} value={stat}>{MAIN_STAT_NAMES[stat] ?? stat}</option>)}
                </select>
              </label>
            ))}
          </div>
          <div className="hint">生之花、死之羽和这三件的主词条按五星 20 级自动补齐。</div>
        </div>
      )}
      {value.mode === 'manual' && (
        <StatList
          title="副词条"
          subtitle="五件加起来的总数"
          stats={value.substats}
          allowed={catalog.stats.substats}
          averages={catalog.stats.substat_averages}
          input={substatInput}
          onInput={onSubstatInput}
          onChange={(substats) => onChange({ ...value, substats })}
        />
      )}
      {value.mode === 'totals' && (
        <StatList
          title="圣遗物总属性"
          subtitle="五件的主词条和副词条全部加总"
          stats={value.total_stats}
          allowed={catalog.stats.totals}
          onChange={(total_stats) => onChange({ ...value, total_stats })}
        />
      )}
      <div className="disclosure">
        <button type="button" aria-expanded={showModes} onClick={() => setShowModes(!showModes)}>
          <span style={{ flex: 1 }}>换一种填法</span>
          <span style={{ color: 'var(--ice)' }}>{showModes ? '收起' : '展开'}</span>
        </button>
        {showModes && (
          <div className="radio-list" role="radiogroup" aria-label="圣遗物填法">
            {([
              ['manual', '填副词条合计', '照游戏里五件圣遗物的副词条加起来填'],
              ['totals', '填圣遗物总属性', '把五件的主词条和副词条全部加总后填入'],
            ] as [Artifacts['mode'], string, string][]).map(([mode, title, hint]) => (
              <label key={mode}>
                <input type="radio" name="artifact-mode" checked={value.mode === mode} onChange={() => switchMode(mode)} />
                <span>
                  <b>{title}</b>
                  {value.mode === mode ? '（当前）' : ''}
                  <br />
                  <span className="hint">{hint}</span>
                </span>
              </label>
            ))}
          </div>
        )}
      </div>
    </>
  );
}

function SetPicker({ sets, catalog, onChange }: { sets: Record<string, number>; catalog: Catalog; onChange: (s: Record<string, number>) => void }) {
  const entries = Object.entries(sets);
  // 还没选套装时也要记住选的是哪种搭配，所以单独存一份。
  const [split, setSplit] = useState(entries.length === 2 || (entries.length === 1 && entries[0][1] === 2));
  const first = entries[0]?.[0] ?? '';
  const second = entries[1]?.[0] ?? '';
  const choose = (a: string, b: string, twoPlusTwo: boolean) => {
    setSplit(twoPlusTwo);
    if (!twoPlusTwo) onChange(a ? { [a]: 4 } : {});
    else onChange(Object.fromEntries([a, b].filter(Boolean).map((k) => [k, 2])));
  };
  const select = (value: string, onSelect: (v: string) => void, label: string, exclude?: string) => (
    <PickerField
      kind="set"
      label={label}
      over="CHOISIR · 圣遗物套装"
      // 祭礼系列只有一件套效果，这里只能选 4 件或 2+2，先不列出。
      items={catalog.artifact_sets.filter((set) => set.pieces.some((p) => p >= 2)).map((set) => ({ key: set.key, name: set.name, disabledReason: set.key === exclude ? '另一组已选' : undefined }))}
      selected={value}
      searchPlaceholder="搜索套装名字或英文"
      noneLabel="不选套装"
      onChange={onSelect}
    />
  );
  return (
    <div className="block">
      <h3 className="block-title">套装</h3>
      <div className="seg" role="group" aria-label="套装搭配" style={{ alignSelf: 'flex-start' }}>
        <button type="button" aria-pressed={!split} onClick={() => choose(first, '', false)}>4 件套</button>
        <button type="button" aria-pressed={split} onClick={() => choose(first, second, true)}>2 + 2 混搭</button>
      </div>
      {select(first, (v) => choose(v, second, split), split ? '第一组 2 件套' : '4 件套', split ? second : undefined)}
      {split && select(second, (v) => choose(first, v, true), '第二组 2 件套', first)}
    </div>
  );
}

/** 属性列表。给了 averages（副词条平均档）时显示折合条数，并可切换成按条数输入：条数 × 平均档存成数值。 */
function StatList({ title, subtitle, stats, allowed, averages, input = 'value', onInput, onChange }: {
  title: string; subtitle: string; stats: StatMap; allowed: string[]; averages?: StatMap;
  input?: SubstatInput; onInput?: (input: SubstatInput) => void; onChange: (s: StatMap) => void;
}) {
  const entries = Object.entries(stats);
  const unused = allowed.filter((s) => !(s in stats));
  const byRolls = input === 'rolls' && averages !== undefined;
  const rolls = entries.reduce((sum, [k, v]) => sum + (averages?.[k] ? v / averages[k] : 0), 0);
  const set = (key: string, number: number) => onChange({ ...stats, [key]: number });
  return (
    <div className="block">
      <div style={{ display: 'flex', alignItems: 'baseline', gap: 8 }}>
        <h3 className="block-title" style={{ flex: 1 }}>
          {title} <span className="hint" style={{ fontWeight: 400 }}>{subtitle}</span>
        </h3>
        {averages && (
          <span className="small" style={{ color: 'var(--gold-ink)', fontWeight: 500 }}>
            {byRolls ? `共 ${Math.round(rolls * 100) / 100} 条` : `约 ${rolls.toFixed(1)} 条`}
          </span>
        )}
      </div>
      {averages && onInput && (
        <div className="seg" role="group" aria-label="副词条填写方式" style={{ alignSelf: 'flex-start' }}>
          <button type="button" aria-pressed={!byRolls} onClick={() => onInput('value')}>按数值填</button>
          <button type="button" aria-pressed={byRolls} onClick={() => onInput('rolls')}>按词条数填</button>
        </div>
      )}
      {entries.map(([key, amount]) => {
        const name = STAT_NAMES[key] ?? key;
        const average = averages?.[key];
        const rollInput = byRolls && average !== undefined;
        return (
          <div key={key} className="stat-row">
            <span>{name}</span>
            <NumberInput
              value={rollInput ? valueToRolls(amount, average) : amount}
              min={0}
              label={rollInput ? `${name} 词条数` : name}
              style={{ textAlign: 'right' }}
              onChange={(v) => set(key, rollInput ? rollsToValue(v, average) : v)}
            />
            <span className="small muted">
              {average === undefined ? '' : rollInput ? `= ${Number(amount.toFixed(2))}` : `≈ ${(amount / average).toFixed(1)} 条`}
            </span>
            <button
              type="button"
              className="icon-btn"
              aria-label={`删除${name}`}
              onClick={() => onChange(Object.fromEntries(entries.filter(([k]) => k !== key)))}
            >
              <Icon name="close" size={14} />
            </button>
          </div>
        );
      })}
      {unused.length > 0 && (
        <select className="select btn-dashed" style={{ alignSelf: 'flex-start', width: 'auto' }} value="" aria-label="添加一条属性" onChange={(e) => e.target.value && set(e.target.value, 0)}>
          <option value="">＋ 添加{averages ? '副词条' : '属性'}</option>
          {unused.map((s) => <option key={s} value={s}>{STAT_NAMES[s] ?? s}</option>)}
        </select>
      )}
      {byRolls && <div className="hint">每条按五星平均档换算成数值，可以填小数（如 17.5 条）。</div>}
    </div>
  );
}

function PanelPreview({ panel, element }: { panel: StatMap | undefined; element?: string }) {
  const elementKey = element ? `${element}_damage_bonus` : undefined;
  return (
    <div className="panel-preview" aria-live="polite">
      <div style={{ display: 'flex', alignItems: 'baseline', marginBottom: 12, gap: 8 }}>
        <div className="serif" style={{ flex: 1, fontSize: 15, fontWeight: 600, color: 'var(--paper-2)' }}>开场面板</div>
        <div style={{ fontSize: 12, color: '#a9b6c8' }}>随修改实时更新 · 含元素共鸣</div>
      </div>
      {panel ? (
        <div className="panel-grid">
          {PANEL_FIELDS.map(([key, label, kind]) => (
            <div key={key}>
              <div className="k">{label}</div>
              <div className="v">{kind === 'flat' ? formatNumber(panel[key] ?? 0) : formatPercent(panel[key] ?? 0)}</div>
            </div>
          ))}
          {elementKey && (
            <div>
              <div className="k">{ELEMENT_NAMES[element as keyof typeof ELEMENT_NAMES]}伤</div>
              <div className="v">{formatPercent(panel[elementKey] ?? 0)}</div>
            </div>
          )}
        </div>
      ) : (
        <div style={{ fontSize: 13, color: '#a9b6c8' }}>引擎加载完成后显示。</div>
      )}
    </div>
  );
}
