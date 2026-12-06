import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { createPortal } from 'react-dom';
import { GameIcon, Icon, Sticker } from './ui';

export interface PickerItem {
  key: string;
  name: string;
  subtitle?: string;
  rarity?: number;
  /** 不能选时的说明，如「另一组已选」。 */
  disabledReason?: string;
}

export interface PickerFilter {
  id: string;
  label: string;
  dot?: string;
  match: (item: PickerItem) => boolean;
}

interface PickerProps {
  kind: 'weapon' | 'set';
  over: string;
  title: string;
  items: PickerItem[];
  selected: string;
  filters?: PickerFilter[];
  searchPlaceholder: string;
  noneLabel: string;
  footer: ReactNode;
  onPick: (key: string) => void;
  onClose: () => void;
}

/** 带图标的网格选择弹窗（武器、圣遗物套装），盖在配装抽屉上面。 */
function ItemPicker({ kind, over, title, items, selected, filters, searchPlaceholder, noneLabel, footer, onPick, onClose }: PickerProps) {
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState('all');
  const gridRef = useRef<HTMLDivElement>(null);
  const list = useMemo(() => {
    const q = query.trim().toLowerCase();
    const active = filters?.find((f) => f.id === filter);
    return items.filter((item) => (!active || active.match(item)) && (!q || item.name.toLowerCase().includes(q) || item.key.includes(q)));
  }, [items, filters, filter, query]);
  useEffect(() => {
    gridRef.current?.querySelector('[aria-pressed="true"]')?.scrollIntoView({ block: 'nearest' });
  }, []);

  return createPortal(
    <>
      <div className="overlay stacked" onClick={onClose} />
      <div
        className="modal stacked"
        role="dialog"
        aria-modal="true"
        aria-labelledby="item-picker-title"
        onKeyDown={(e) => {
          // 只关弹窗，不让 Esc 冒泡到抽屉把抽屉也关掉。
          if (e.key === 'Escape') {
            e.stopPropagation();
            onClose();
          }
        }}
      >
        <div className="modal-head">
          <div style={{ flex: '1 1 200px' }}>
            <div className="over">{over}</div>
            <h2 id="item-picker-title" className="section-title">{title}</h2>
          </div>
          <label style={{ position: 'relative', flex: '1 1 240px', maxWidth: 320 }}>
            <span className="visually-hidden">搜索</span>
            <span style={{ position: 'absolute', left: 12, top: 11, color: 'var(--muted)' }}>
              <Icon name="search" size={17} />
            </span>
            <input className="input" style={{ paddingLeft: 38 }} placeholder={searchPlaceholder} value={query} onChange={(e) => setQuery(e.target.value)} autoFocus />
          </label>
          <button type="button" className="icon-btn" aria-label="关闭" onClick={onClose}>
            <Icon name="close" />
          </button>
        </div>
        {filters && filters.length > 1 && (
          <div className="filters" role="group" aria-label="筛选">
            <button type="button" className="filter" aria-pressed={filter === 'all'} onClick={() => setFilter('all')}>
              <span className="dot" style={{ background: 'var(--gold)' }} />全部
            </button>
            {filters.map((f) => (
              <button key={f.id} type="button" className="filter" aria-pressed={filter === f.id} onClick={() => setFilter(f.id)}>
                {f.dot && <span className="dot" style={{ background: f.dot }} />}
                {f.label}
              </button>
            ))}
          </div>
        )}
        <div className="roster" ref={gridRef}>
          {list.map((item) => (
            <button
              key={item.key}
              type="button"
              className="item-card"
              aria-pressed={item.key === selected}
              disabled={!!item.disabledReason}
              onClick={() => onPick(item.key)}
            >
              <GameIcon kind={kind} itemKey={item.key} rarity={item.rarity} size={60} />
              <span className="item-name">{item.name}</span>
              <span className="small muted">{item.key === selected ? '当前' : item.disabledReason ?? item.subtitle}</span>
            </button>
          ))}
          {!list.length && <div className="not-found"><Sticker mood="thinking" size={72} /><span>没有找到「{query}」。</span></div>}
        </div>
        <div className="modal-foot item-foot">
          <span>{footer}</span>
          <button type="button" className="btn" disabled={!selected} onClick={() => onPick('')}>{noneLabel}</button>
        </div>
      </div>
    </>,
    document.body,
  );
}

interface FieldProps extends Omit<PickerProps, 'onClose' | 'onPick' | 'title'> {
  /** 按钮和弹窗标题用的名字，如「武器」「第一组 2 件套」。 */
  label: string;
  onChange: (key: string) => void;
}

/** 抽屉里替代下拉框的按钮：显示当前选中的图标和名字，点开网格选择弹窗。 */
export function PickerField({ label, onChange, ...picker }: FieldProps) {
  const [open, setOpen] = useState(false);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const current = picker.items.find((item) => item.key === picker.selected);
  const close = () => {
    setOpen(false);
    buttonRef.current?.focus();
  };
  return (
    <>
      <button ref={buttonRef} type="button" className={`picker-field${current ? '' : ' empty'}`} aria-label={`${label}：${current?.name ?? picker.noneLabel}，点开更换`} onClick={() => setOpen(true)}>
        {current && <GameIcon kind={picker.kind} itemKey={current.key} rarity={current.rarity} size={40} />}
        <span className="picker-field-text">
          <span className="picker-field-name">{current?.name ?? picker.noneLabel}</span>
          {current?.subtitle && <span className="small muted">{current.subtitle}</span>}
        </span>
        <span className="picker-field-action">更换<Icon name="right" size={14} /></span>
      </button>
      {open && (
        <ItemPicker
          {...picker}
          title={`选择${label}`}
          onClose={close}
          onPick={(key) => {
            onChange(key);
            close();
          }}
        />
      )}
    </>
  );
}
