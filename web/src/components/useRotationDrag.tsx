import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent, type ReactNode } from 'react';
import { getStep, moveAction, moveStep, type ItemPlace, type Path, type Plan, type StepPlace } from '../model/rotation';

/*
 * 拖动动作和步骤。手法面板用 data 属性标出每个积木是谁，这里只按它们在屏幕上的位置找落点：
 *   data-rotation  循环下标（每个循环的外层）
 *   data-steps     一列步骤，值是所在重复段的路径（最外层为空）
 *   data-step      一步，值是步骤路径
 *   data-item      一个动作或括号组，值是它在这一步里的路径；按住即可拖（触屏除外，免得和滚动冲突）
 *   data-handle    步骤的拖动把手
 */

/** 移动超过这么多像素才算拖动，否则仍是点击。 */
const THRESHOLD = 5;
/** 指针离窗口上下边缘这么近时自动滚动。 */
const SCROLL_EDGE = 70;

interface Line {
  left: number;
  top: number;
  width: number;
  height: number;
}
type Source = { kind: 'item'; place: ItemPlace } | { kind: 'step'; place: StepPlace };
interface Drop {
  plan: Plan;
  line: Line;
}

const ghostAt = (x: number, y: number) => `translate(${x + 12}px, ${y + 10}px)`;
const toPath = (value: string | undefined): Path => (value ? value.split('.').map(Number) : []);
const rotationOf = (node: Element) => Number(node.closest<HTMLElement>('[data-rotation]')?.dataset.rotation);

/** 动作的落点：指针所在的那一行里，离得最近的动作左边缘或右边缘。 */
function dropItem(plan: Plan, from: ItemPlace, source: Element, x: number, y: number): Drop | null {
  const row = document.elementFromPoint(x, y)?.closest<HTMLElement>('[data-step]');
  const chips = row?.querySelector<HTMLElement>(':scope > .chips-actor');
  if (!row || !chips) return null;
  const place = { rotation: rotationOf(row), steps: toPath(row.dataset.step) };
  let best: { score: number; item: Path; line: Line } | null = null;
  const consider = (item: Path, edge: number, rect: DOMRect) => {
    const dy = y < rect.top ? rect.top - y : Math.max(0, y - rect.bottom);
    // 折行时先认行，再认同一行里的左右。
    const score = dy * 1000 + Math.abs(x - edge);
    if (!best || score < best.score) best = { score, item, line: { left: edge - 1, top: rect.top - 3, width: 2, height: rect.height + 6 } };
  };
  for (const node of chips.querySelectorAll<HTMLElement>('[data-item]')) {
    if (node !== source && source.contains(node)) continue;
    const path = toPath(node.dataset.item);
    const after = [...path.slice(0, -1), path[path.length - 1] + 1];
    // 括号组可能折成几行：左边以「[」为准，右边以「×N」为准。
    const first = (node.querySelector(':scope > .group-mark') ?? node).getBoundingClientRect();
    const last = (node.querySelector(':scope > .group-tail') ?? node).getBoundingClientRect();
    consider(path, first.left - 4, first);
    consider(after, last.right + 4, last);
  }
  if (!best) {
    const rect = chips.getBoundingClientRect();
    consider([0], rect.left - 4, rect);
  }
  const { item, line } = best!;
  const next = moveAction(plan, from, { ...place, item });
  return next === plan ? null : { plan: next, line };
}

/** 步骤的落点：离指针最近的步骤上边缘或下边缘；重复段内外的步骤靠高度就能分开。 */
function dropStep(plan: Plan, from: StepPlace, source: Element, root: Element, x: number, y: number): Drop | null {
  const bounds = root.getBoundingClientRect();
  if (x < bounds.left - 40 || x > bounds.right + 40 || y < bounds.top - 40 || y > bounds.bottom + 40) return null;
  const isRepeat = getStep(plan, from.rotation, from.steps)?.kind === 'repeat';
  let best: { score: number; to: StepPlace; line: Line } | null = null;
  for (const list of root.querySelectorAll<HTMLElement>('[data-steps]')) {
    const container = toPath(list.dataset.steps);
    if (source.contains(list) || (isRepeat && container.length)) continue;
    const rect = list.getBoundingClientRect();
    const consider = (index: number, edge: number) => {
      const score = Math.abs(y - edge);
      if (!best || score < best.score) {
        best = { score, to: { rotation: rotationOf(list), steps: [...container, index] }, line: { left: rect.left, top: edge - 1, width: rect.width, height: 2 } };
      }
    };
    const rows = [...list.children];
    if (!rows.length) consider(0, rect.top);
    rows.forEach((row, index) => {
      const box = row.getBoundingClientRect();
      consider(index, box.top);
      consider(index + 1, box.bottom);
    });
  }
  if (!best) return null;
  const { to, line } = best as { to: StepPlace; line: Line };
  const next = moveStep(plan, from, to);
  return next === plan ? null : { plan: next, line };
}

/**
 * 返回手法面板根元素要挂的 ref 和按下处理，以及拖动时的提示线和跟随指针的标签。
 * onStart 在真正开始拖动时调用（关掉浮层），onDrop 收到移动后的手法。
 */
export function useRotationDrag({ plan, onStart, onDrop }: { plan: Plan; onStart: () => void; onDrop: (plan: Plan) => void }) {
  const root = useRef<HTMLDivElement>(null);
  const ghost = useRef<HTMLDivElement>(null);
  const [drag, setDrag] = useState<{ label: string; start: string; line: Line | null } | null>(null);
  const cancel = useRef<(() => void) | null>(null);
  // 手法在拖动途中被别处改掉时，记下的位置已经不可信，直接取消。
  useEffect(() => () => cancel.current?.(), [plan]);

  const onPointerDown = (event: ReactPointerEvent) => {
    const target = event.target as Element;
    if (event.button !== 0 || cancel.current || target.closest('.popover, .gap, .step-gap, input, select')) return;
    const handle = target.closest('[data-handle]');
    const source = handle?.closest<HTMLElement>('[data-step]') ?? (event.pointerType === 'touch' ? null : target.closest<HTMLElement>('[data-item]'));
    const row = source?.closest<HTMLElement>('[data-step]');
    if (!source || !row) return;
    const place = { rotation: rotationOf(row), steps: toPath(row.dataset.step) };
    const from: Source = handle ? { kind: 'step', place } : { kind: 'item', place: { ...place, item: toPath(source.dataset.item) } };

    const pointer = event.pointerId;
    const start = { x: event.clientX, y: event.clientY };
    let { x, y } = start;
    let active = false;
    let drop: Drop | null = null;
    let frame = 0;

    const update = () => {
      if (ghost.current) ghost.current.style.transform = ghostAt(x, y);
      const found = from.kind === 'item' ? dropItem(plan, from.place, source, x, y) : dropStep(plan, from.place, source, root.current!, x, y);
      drop = found;
      setDrag((current) => current && { ...current, line: found?.line ?? null });
    };
    const autoScroll = () => {
      const edge = y < SCROLL_EDGE ? y - SCROLL_EDGE : Math.max(0, y - (window.innerHeight - SCROLL_EDGE));
      if (edge) {
        const before = window.scrollY;
        window.scrollBy(0, Math.max(-14, Math.min(14, edge / 4)));
        if (window.scrollY !== before) update();
      }
      frame = requestAnimationFrame(autoScroll);
    };
    const finish = () => {
      cancel.current = null;
      cancelAnimationFrame(frame);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', finish);
      window.removeEventListener('scroll', update);
      window.removeEventListener('keydown', onKey, true);
      source.classList.remove('is-dragging');
      document.body.classList.remove('rotation-dragging');
      setDrag(null);
    };
    const onMove = (e: PointerEvent) => {
      if (e.pointerId !== pointer) return;
      x = e.clientX;
      y = e.clientY;
      if (!active) {
        if (Math.hypot(x - start.x, y - start.y) < THRESHOLD) return;
        active = true;
        onStart();
        source.classList.add('is-dragging');
        document.body.classList.add('rotation-dragging');
        const name = row.querySelector<HTMLSelectElement>(':scope > .step-who select')?.selectedOptions[0]?.text;
        const label = from.kind === 'item' ? (source.querySelector(':scope > .chip') ?? source).textContent! : `第 ${place.steps.map((s) => s + 1).join('-')} 步${name ? ` ${name}` : ''}`;
        setDrag({ label, start: ghostAt(x, y), line: null });
        window.addEventListener('scroll', update);
        frame = requestAnimationFrame(autoScroll);
      }
      e.preventDefault();
      update();
    };
    const onUp = (e: PointerEvent) => {
      if (e.pointerId !== pointer) return;
      const result = drop;
      const moved = active;
      finish();
      if (!moved) return;
      // 松手后浏览器还会补一次 click，别让它打开动作菜单。
      const swallow = (click: Event) => { click.stopPropagation(); click.preventDefault(); };
      window.addEventListener('click', swallow, { capture: true, once: true });
      setTimeout(() => window.removeEventListener('click', swallow, true));
      if (result) onDrop(result.plan);
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape' || !active) return;
      e.stopPropagation();
      finish();
    };
    cancel.current = finish;
    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', finish);
    window.addEventListener('keydown', onKey, true);
  };

  const overlay: ReactNode = drag && (
    <>
      {drag.line && <div className="drop-line" style={drag.line} />}
      <div ref={ghost} className={`drag-ghost${drag.line ? '' : ' is-idle'}`} aria-hidden="true" style={{ transform: drag.start }}>{drag.label}</div>
    </>
  );
  return { root, onPointerDown, overlay };
}
