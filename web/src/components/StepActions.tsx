import { useEffect, useRef, useState } from 'react';
import { acceptedParams, acceptsCollision, actionParam, pickableActions, withActionParam } from '../model/actions';
import { actionLabel, PARAM_LABELS } from '../model/labels';
import { cloneItem, insertAction, itemRange, moveItem, samePath, updateItem, wrapRange, type ActionItem, type Path } from '../model/rotation';
import type { CatalogCharacter } from '../model/types';
import { Icon, NumberInput, Popover, Stepper, useCanHover } from './ui';

/** 正在圈选要重复的一段：step 是哪一步（StepActions 的 keyBase），from 是先选中的那个动作。 */
export interface RangePick {
  step: string;
  from: Path;
}

interface StepActionsProps {
  items: ActionItem[];
  /** 这一步在整个手法里的标识，动作的浮层 key 都以它开头。 */
  keyBase: string;
  info?: CatalogCharacter;
  errorItem?: Path;
  open: string | null;
  setOpen: (key: string | null) => void;
  range: RangePick | null;
  setRange: (range: RangePick | null) => void;
  onItems: (items: ActionItem[]) => void;
}

/** 各层动作块共用的内容；items 是这一步的全部动作，path 都相对于它。 */
interface ChipContext extends Omit<StepActionsProps, 'range' | 'setRange'> {
  /** 正在圈选时，被框住的那一段。 */
  picked: ReturnType<typeof itemRange> | null;
  click: (path: Path, shift: boolean) => void;
  startRange: (path: Path) => void;
}

const itemKey = (keyBase: string, path: Path) => `${keyBase}:${path.join('.')}`;
/** 缝隙的浮层 key：末尾的 < 表示在这个位置插入。 */
const gapKey = (keyBase: string, path: Path) => `${itemKey(keyBase, path)}<`;

/** 一个角色步骤里的全部动作块。 */
export function StepActions({ range, setRange, ...props }: StepActionsProps) {
  const { items, keyBase, info, open, setOpen, onItems } = props;
  const picking = range?.step === keyBase ? range : null;
  const [hover, setHover] = useState<Path | null>(null);
  const ref = useRef<HTMLDivElement>(null);
  // 上一次点开的动作，按住 Shift 再点另一个时从它开始框；动作改过以后下标可能不对，就不用了。
  const lastClicked = useRef<{ items: ActionItem[]; path: Path } | null>(null);

  useEffect(() => {
    setHover(null);
    if (!picking) return;
    const onDown = (event: PointerEvent) => {
      if (!ref.current?.contains(event.target as Node)) setRange(null);
    };
    const onKey = (event: KeyboardEvent) => event.key === 'Escape' && setRange(null);
    document.addEventListener('pointerdown', onDown, true);
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('pointerdown', onDown, true);
      document.removeEventListener('keydown', onKey);
    };
  }, [picking]);

  const startRange = (path: Path) => {
    setOpen(null);
    setRange({ step: keyBase, from: path });
  };
  const wrap = (from: Path, to: Path) => {
    const result = wrapRange(items, from, to);
    lastClicked.current = null;
    setRange(null);
    if (result.items !== items) onItems(result.items);
    setOpen(itemKey(keyBase, result.path));
  };
  const click = (path: Path, shift: boolean) => {
    if (picking) return wrap(picking.from, path);
    if (shift) {
      const last = lastClicked.current;
      return last?.items === items ? wrap(last.path, path) : startRange(path);
    }
    lastClicked.current = { items, path };
    const key = itemKey(keyBase, path);
    setOpen(open === key ? null : key);
  };
  const context: ChipContext = { ...props, picked: picking && itemRange(picking.from, hover ?? picking.from), click, startRange };
  const appendKey = `${keyBase}+`;

  return (
    <div
      ref={ref}
      className={`chips chips-actor${picking ? ' is-picking' : ''}`}
      onPointerOver={picking ? (e) => {
        const item = (e.target as Element).closest<HTMLElement>('[data-item]')?.dataset.item;
        setHover(item ? item.split('.').map(Number) : null);
      } : undefined}
    >
      <ItemChips context={context} items={items} prefix={[]} />
      <span style={{ position: 'relative' }}>
        <button type="button" className="chip chip-add" aria-label="在这一步末尾添加动作" onClick={() => setOpen(open === appendKey ? null : appendKey)}>
          <Icon name="plus" size={14} />
        </button>
        {open === appendKey && (
          <ActionMenu info={info} onClose={() => setOpen(null)} onPick={(name) => onItems(insertAction(items, [items.length], name).items)} />
        )}
      </span>
      {picking && (
        <div className="range-hint" role="status">
          再点一个动作，它们和中间的动作会一起重复。
          <button type="button" className="link-btn" onClick={() => setRange(null)}>取消</button>
        </div>
      )}
    </div>
  );
}

/**
 * 两个动作之间的缝隙：鼠标移上去出现一条竖线，点开菜单往 path 这个位置插入。插入后菜单跟到新动作后面，可以连续插。
 * 触屏没有悬浮，用动作菜单里的「在前面插入动作」打开同一个菜单。
 */
function Gap({ context, path, end }: { context: ChipContext; path: Path; end?: boolean }) {
  const { items, keyBase, info, open, setOpen, onItems } = context;
  const key = gapKey(keyBase, path);
  const isOpen = open === key;
  return (
    <span className={`gap${end ? ' gap-end' : ''}${isOpen ? ' is-open' : ''}`}>
      <button type="button" className="gap-hit" aria-label="在这里插入动作" title="在这里插入动作" onClick={() => setOpen(isOpen ? null : key)}>
        <Icon name="plus" size={12} />
      </button>
      {isOpen && (
        <ActionMenu
          info={info}
          title="在这里插入（可以连续点）"
          onClose={() => setOpen(null)}
          onPick={(name) => {
            const result = insertAction(items, path, name);
            onItems(result.items);
            setOpen(gapKey(keyBase, result.next));
          }}
        />
      )}
    </span>
  );
}

/** 同一层的动作块；items 是这一层的动作，prefix 是这一层所在括号组的路径。 */
function ItemChips({ context, items, prefix }: { context: ChipContext; items: ActionItem[]; prefix: Path }) {
  const { items: root, keyBase, info, errorItem, open, setOpen, onItems, picked, click, startRange } = context;
  const labels = info?.action_labels;
  const canHover = useCanHover();
  return (
    <>
      {items.map((item, index) => {
        const path = [...prefix, index];
        const key = itemKey(keyBase, path);
        const isOpen = open === key;
        const change = (fn: (item: ActionItem) => ActionItem[]) => onItems(updateItem(root, path, fn));
        const inRange = picked && samePath(picked.parent, prefix) && index >= picked.from && index <= picked.to;
        // 调换位置和「在前面插入」只给触屏：有鼠标时直接拖动、点缝隙。
        // 和同一层的前一个/后一个对调；浮层跟着动作走，可以连续点。
        const move = (delta: -1 | 1) => {
          const result = moveItem(root, path, delta);
          onItems(result.items);
          setOpen(itemKey(keyBase, result.path));
        };
        // 最后一个动作右边还有一条缝；最外层的末尾紧挨着「＋」，只在菜单跟到那里时才需要。
        const endPath = [...prefix, items.length];
        const gaps = (
          <>
            <Gap context={context} path={path} />
            {index === items.length - 1 && (prefix.length > 0 || open === gapKey(keyBase, endPath)) && <Gap context={context} path={endPath} end />}
          </>
        );
        const wrapperClass = `item-wrap${inRange ? ' in-range' : ''}`;
        const rangeButton = (items.length > 1 || prefix.length > 0) && (
          <button type="button" className="item" onClick={() => startRange(path)}>
            <Icon name="repeat" size={16} />和旁边的动作一起重复…
          </button>
        );
        const moveRow = !canHover && items.length > 1 && (
          <div className="popover-row">
            <span style={{ flex: 1 }}>调换位置</span>
            <button type="button" className="icon-btn" aria-label="和前一个对调" title="和前一个对调" disabled={index === 0} onClick={() => move(-1)}>
              <Icon name="left" size={16} />
            </button>
            <button type="button" className="icon-btn" aria-label="和后一个对调" title="和后一个对调" disabled={index === items.length - 1} onClick={() => move(1)}>
              <Icon name="right" size={16} />
            </button>
          </div>
        );
        const insertButton = !canHover && (
          <button type="button" className="item" onClick={() => setOpen(gapKey(keyBase, path))}>
            <Icon name="plus" size={16} />在前面插入动作
          </button>
        );
        if (item.kind === 'group') {
          return (
            <span key={index} className={`group ${wrapperClass}`} data-item={path.join('.')}>
              {gaps}
              <span className="group-mark" aria-hidden="true">[</span>
              <ItemChips context={context} items={item.items} prefix={path} />
              <span className="group-mark" aria-hidden="true">]</span>
              <span className="group-tail" style={{ position: 'relative' }}>
                <button type="button" className="group-times" aria-label={`这一组重复 ${item.times} 次，点开修改`} onClick={(e) => click(path, e.shiftKey)}>×{item.times}</button>
                {isOpen && (
                  <Popover label="修改这一组" onClose={() => setOpen(null)}>
                    <div className="popover-title">括号里的动作重复几次</div>
                    <div className="popover-row">
                      <Stepper value={item.times} max={50} label="重复次数" onChange={(times) => change(() => [{ ...item, times }])} />
                    </div>
                    {rangeButton}
                    {moveRow}
                    <hr />
                    <button type="button" className="item" onClick={() => { change(() => [item, cloneItem(item)]); setOpen(null); }}>
                      <Icon name="copy" size={16} />复制这一组
                    </button>
                    {insertButton}
                    <button type="button" className="item" onClick={() => { change(() => Array.from({ length: item.times }, () => item.items).flat()); setOpen(null); }}>
                      拆开括号
                    </button>
                    <button type="button" className="item danger" onClick={() => { change(() => []); setOpen(null); }}>删除这一组</button>
                  </Popover>
                )}
              </span>
            </span>
          );
        }
        const { label, tone, detail } = actionLabel(item.name, labels);
        const error = samePath(errorItem, path);
        return (
          <span key={index} className={wrapperClass} data-item={path.join('.')}>
            {gaps}
            <button
              type="button"
              className={`chip${tone === 'plain' ? '' : ` chip-${tone}`}${error ? ' chip-error' : ''}`}
              aria-haspopup="dialog"
              aria-expanded={isOpen}
              aria-label={`${label}${detail ?? ''}${item.count > 1 ? ` ×${item.count}` : ''}${error ? '（出错）' : ''}，点开修改`}
              onClick={(e) => click(path, e.shiftKey)}
            >
              {label}
              {detail && <span className="chip-detail">{detail}</span>}
              {item.count > 1 && <b>×{item.count}</b>}
            </button>
            {isOpen && (
              <Popover label={`修改「${label}」`} className="popover-wide" onClose={() => setOpen(null)}>
                <div className="popover-title">连续做几次</div>
                <div className="popover-row">
                  <Stepper value={item.count} max={50} label="次数" onChange={(count) => change(() => [{ ...item, count }])} />
                </div>
                {rangeButton}
                {moveRow}
                {acceptsCollision(item.name, info) && (
                  <label className="popover-row" style={{ cursor: 'pointer' }}>
                    <input
                      type="checkbox"
                      checked={actionParam(item.name, 'collision') === 1}
                      onChange={(e) => change(() => [{ ...item, name: withActionParam(item.name, 'collision', e.target.checked ? 1 : undefined) }])}
                    />
                    撞到敌人（另算下坠期间伤害）
                  </label>
                )}
                <ParamFields name={item.name} info={info} onChange={(name) => change(() => [{ ...item, name }])} />
                <hr />
                <div className="popover-title">换成</div>
                <ActionButtons actions={pickableActions(info)} labels={labels} onPick={(name) => { change(() => [{ ...item, name }]); setOpen(null); }} />
                <hr />
                <button type="button" className="item" onClick={() => { change(() => [item, cloneItem(item)]); setOpen(null); }}>
                  <Icon name="copy" size={16} />复制一个
                </button>
                {insertButton}
                <button type="button" className="item danger" onClick={() => { change(() => []); setOpen(null); }}>删除</button>
              </Popover>
            )}
          </span>
        );
      })}
    </>
  );
}

function ActionButtons({ actions, labels, onPick }: { actions: string[]; labels?: Record<string, string>; onPick: (name: string) => void }) {
  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, padding: '4px 6px' }}>
      {actions.map((name) => {
        const { label, tone } = actionLabel(name, labels);
        return (
          <button key={name} type="button" className={`chip${tone === 'plain' ? '' : ` chip-${tone}`}`} onClick={() => onPick(name)}>{label}</button>
        );
      })}
    </div>
  );
}

/** 积木的其他参数（下落的「撞到敌人」另有勾选框）：留空用默认值，一般不用改。 */
function ParamFields({ name, info, onChange }: { name: string; info?: CatalogCharacter; onChange: (name: string) => void }) {
  const params = acceptedParams(name, info).filter((param) => param !== 'collision');
  const set = params.filter((param) => actionParam(name, param) !== undefined);
  if (!params.length) return null;
  return (
    <details className="param-fields" open={set.length > 0}>
      <summary>参数（一般不用改）</summary>
      {params.map((param) => {
        const value = actionParam(name, param);
        return (
          <div key={param} className="popover-row">
            <span className="grow small nowrap" title={param}>{PARAM_LABELS[param] ?? param}</span>
            <NumberInput className="wait-input" label={PARAM_LABELS[param] ?? param} integer placeholder="默认"
              value={value ?? null} onChange={(v) => onChange(withActionParam(name, param, v))} />
            <button type="button" className="icon-btn" aria-label={`${param} 恢复默认`} disabled={value === undefined}
              onClick={() => onChange(withActionParam(name, param, undefined))}>
              <Icon name="trash" size={14} />
            </button>
          </div>
        );
      })}
    </details>
  );
}

function ActionMenu({ info, onPick, onClose, title = '添加动作（可以连续点）' }: { info?: CatalogCharacter; onPick: (name: string) => void; onClose: () => void; title?: string }) {
  const [walk, setWalk] = useState(30);
  return (
    <Popover label="添加动作" className="popover-action-menu" onClose={onClose}>
      <div className="popover-title">{title}</div>
      <ActionButtons actions={pickableActions(info)} labels={info?.action_labels} onPick={onPick} />
      <hr />
      <div className="popover-row">
        <button type="button" className="chip chip-move" onClick={() => onPick(`walk_${walk}`)}>走</button>
        <NumberInput className="wait-input" label="走多少帧" integer min={1} max={3600} value={walk} onChange={setWalk} />
        <span className="small muted nowrap">帧（60 帧 = 1 秒）</span>
      </div>
      {pickableActions(info).some((name) => acceptedParams(name, info).some((param) => param !== 'collision')) && (
        <div className="action-help">部分动作可以自定义参数：添加后点开动作修改。</div>
      )}
      <button type="button" className="item" onClick={onClose}>完成</button>
    </Popover>
  );
}
