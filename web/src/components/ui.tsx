import { useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore, type CSSProperties, type ReactNode } from 'react';
import { ELEMENT_COLORS } from '../model/labels';
import type { Element } from '../model/types';
import greet2x from '../assets/stickers/greet@2x.webp';
import greet3x from '../assets/stickers/greet@3x.webp';
import notice2x from '../assets/stickers/notice@2x.webp';
import notice3x from '../assets/stickers/notice@3x.webp';
import proud2x from '../assets/stickers/proud@2x.webp';
import proud3x from '../assets/stickers/proud@3x.webp';
import thinking2x from '../assets/stickers/thinking@2x.webp';
import thinking3x from '../assets/stickers/thinking@3x.webp';

/** 下载失败或缺图的图标地址，之后不再请求。 */
const missingIcons = new Set<string>();

function iconUrl(folder: 'characters' | 'weapons' | 'sets' | 'stickers', key: string): string {
  return `${import.meta.env.BASE_URL}icons/${folder}/${key}.webp`;
}

/**
 * 爱可菲名片（public/icons/banner/），给 CSS 变量用的 url()。必须是绝对地址：变量里的相对地址按使用它的样式表解析，
 * 打包后样式表在 assets/ 下，会找到 assets/icons/ 去；开发时样式内联在页面里，看不出这个问题。
 */
export function namecardUrl(size: 'card' | 'strip'): string {
  return `url("${new URL(`${import.meta.env.BASE_URL}icons/banner/escoffier-${size}.webp`, document.baseURI).href}")`;
}

/** 图片缺失时返回 true；同一地址只请求一次。 */
function useMissing(src: string | null): [boolean, () => void] {
  const [failed, setFailed] = useState(() => !src || missingIcons.has(src));
  useEffect(() => setFailed(!src || missingIcons.has(src)), [src]);
  return [failed, () => {
    if (src) missingIcons.add(src);
    setFailed(true);
  }];
}

/** 角色头像：public/icons/characters/<key>.webp（由 scripts/build_web.py 下载），没有图时显示名字首字。 */
export function Avatar({ name, characterKey, element, size = 48 }: { name: string; characterKey?: string; element?: Element; size?: number }) {
  const colors = ELEMENT_COLORS[element ?? 'geo'];
  const src = characterKey ? iconUrl('characters', characterKey) : null;
  const [failed, onError] = useMissing(src);
  return (
    <div
      className="avatar"
      aria-hidden="true"
      style={{ width: size, height: size, fontSize: size * 0.42, background: colors.tint, color: colors.ink, '--avatar-ring': colors.ring } as CSSProperties}
    >
      {failed ? name.slice(0, 1) : <img src={src!} alt="" width={size} height={size} loading="lazy" draggable={false} onError={onError} />}
    </div>
  );
}

/** 武器（按星级垫底色）或圣遗物套装的小图标；没有图时什么都不显示，只留旁边的文字。 */
export function GameIcon({ kind, itemKey, rarity, size = 24 }: { kind: 'weapon' | 'set'; itemKey?: string; rarity?: number; size?: number }) {
  const src = itemKey ? iconUrl(kind === 'weapon' ? 'weapons' : 'sets', itemKey) : null;
  const [failed, onError] = useMissing(src);
  if (failed) return null;
  return (
    <span className={`game-icon${rarity ? ` rarity-${rarity}` : ''}`} style={{ width: size, height: size }} aria-hidden="true">
      <img src={src!} alt="" width={size} height={size} loading="lazy" draggable={false} onError={onError} />
    </span>
  );
}

/**
 * 爱可菲表情。两套画风：
 * - 派蒙的画作第41弹（public/icons/stickers/，由 scripts/build_web.py 从米游社下载）：
 *   happy 真不错、puzzled 错了吧、cooking "恶魔"主厨、relaxed 享受，用在模拟面板。
 * - 日本麦当劳联动的红裙Q版（src/assets/stickers/，没有官方下载地址，去掉水印和残留黑底后随代码提交，每张有 2 倍、3 倍两个尺寸）：
 *   greet 挥手、notice 闭眼指点、thinking 端咖啡想问题、proud 抱臂得意。
 */
export type StickerMood = 'happy' | 'puzzled' | 'cooking' | 'relaxed' | 'greet' | 'notice' | 'thinking' | 'proud';

/**
 * 联动Q版按各自显示的尺寸（欢迎卡 88px、提示卡 52px、搜不到时 72px、盖章 88px）从原图一次缩成 2 倍和 3 倍
 * 再轻微锐化，浏览器按屏幕挑一张、不用再缩放，线条更清楚。2 倍那张也给普通屏用。
 */
const BUNDLED_STICKERS: Partial<Record<StickerMood, [string, string]>> = {
  greet: [greet2x, greet3x], notice: [notice2x, notice3x], thinking: [thinking2x, thinking3x], proud: [proud2x, proud3x],
};

/** 纯装饰的表情图，旁边的文字已说明状态；没有图时什么都不显示。 */
export function Sticker({ mood, size = 56, className }: { mood: StickerMood; size?: number; className?: string }) {
  const bundled = BUNDLED_STICKERS[mood];
  const src = bundled ? bundled[0] : iconUrl('stickers', mood);
  const [failed, onError] = useMissing(src);
  if (failed) return null;
  return (
    <img
      key={mood}
      className={className ? `sticker ${className}` : 'sticker'}
      src={src}
      srcSet={bundled ? `${bundled[0]} 2x, ${bundled[1]} 3x` : undefined}
      alt="" width={size} height={size} draggable={false} onError={onError} aria-hidden="true"
    />
  );
}

/** 厨师帽上嵌一枚雪花：冰系主厨的厨房。index.html 的网页小图标是同一个图形（没有金线圈）。 */
export function Logo({ size = 34 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 34 34" aria-hidden="true">
      <circle cx="17" cy="17" r="16" fill="#1C2740" />
      <circle cx="17" cy="17" r="14.2" fill="none" stroke="#B08A3E" strokeWidth="0.8" />
      <g fill="#F6F2EA">
        <circle cx="12.2" cy="14.4" r="3.9" />
        <circle cx="17" cy="11.8" r="5" />
        <circle cx="21.8" cy="14.4" r="3.9" />
        <rect x="11" y="14.4" width="12" height="7" />
        <rect x="11" y="22.2" width="12" height="3.4" rx="0.9" />
      </g>
      <path d="M17 14.4v5.2M14.75 15.7l4.5 2.6M14.75 18.3l4.5-2.6" stroke="#2C7393" strokeWidth="1.15" strokeLinecap="round" />
    </svg>
  );
}

const PATHS = {
  close: 'M4 4l10 10M14 4L4 14',
  chevron: 'M6 7.5l3 3 3-3',
  right: 'M7 4.5l4.5 4.5L7 13.5',
  left: 'M11 4.5L6.5 9l4.5 4.5',
  up: 'M5 11l4-4 4 4',
  down: 'M5 7l4 4 4-4',
  plus: 'M9 4v10M4 9h10',
  minus: 'M4 9h10',
  check: 'M4 9.5l3.2 3.2L14 5.5',
  trash: 'M4 5.5h10M7.5 5.5V4h3v1.5M5.5 5.5l.6 8.5h5.8l.6-8.5',
  info: 'M9 8v5M9 5.2v.1',
  search: 'M8 13A5 5 0 1 0 8 3a5 5 0 0 0 0 10zM11.6 11.6L15 15',
  edit: 'M4 14l.8-3.2L11.6 4l2.4 2.4-6.8 6.8z',
  copy: 'M6 6h8v8H6zM4 12V4h8',
  more: 'M4.2 9h.6M8.7 9h.6M13.2 9h.6',
  undo: 'M7 4L4 7l3 3M4.5 7H11a3.5 3.5 0 0 1 0 7H7',
  redo: 'M11 4l3 3-3 3M13.5 7H7a3.5 3.5 0 0 0 0 7h4',
  repeat: 'M4.5 9V7.5a2 2 0 0 1 2-2H14M11.8 3.3L14 5.5l-2.2 2.2M13.5 9v1.5a2 2 0 0 1-2 2H4M6.2 14.7L4 12.5l2.2-2.2',
  swap: 'M4 6.5h9.5M11 4l2.5 2.5L11 9M14 11.5H4.5M7 9l-2.5 2.5L7 14',
} as const;

export function Icon({ name, size = 18, label }: { name: keyof typeof PATHS; size?: number; label?: string }) {
  return (
    <svg width={size} height={size} viewBox="0 0 18 18" role={label ? 'img' : undefined} aria-label={label} aria-hidden={label ? undefined : true}>
      {name === 'info' && <circle cx="9" cy="9" r="7.5" fill="none" stroke="currentColor" strokeWidth="1.3" />}
      <path d={PATHS[name]} fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

const HOVER = '(hover: hover)';
/** 主要指针能悬浮（鼠标、触控板）。触屏没有悬浮，缝隙插入线和拖动动作用不了，要另给按钮。 */
export function useCanHover(): boolean {
  return useSyncExternalStore(
    (notify) => {
      const query = matchMedia(HOVER);
      query.addEventListener('change', notify);
      return () => query.removeEventListener('change', notify);
    },
    () => matchMedia(HOVER).matches,
  );
}

/** 点外面或按 Esc 关闭的浮层菜单。 */
export function Popover({ onClose, children, label, className }: {
  onClose: () => void; children: ReactNode; label: string; className?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  // 浮层从按钮左边缘向右展开；行尾的按钮靠近窗口右侧时，向左挪到窗口里面。
  useLayoutEffect(() => {
    const node = ref.current;
    if (!node) return;
    const overflow = node.getBoundingClientRect().right - (document.documentElement.clientWidth - 8);
    if (overflow > 0) node.style.left = `${-overflow}px`;
  }, []);
  useEffect(() => {
    const onDown = (event: PointerEvent) => {
      // 浮层和打开它的按钮放在同一个外层元素里；点按钮本身由按钮负责开关。
      const anchor = ref.current?.parentElement ?? ref.current;
      if (anchor && !anchor.contains(event.target as Node)) onClose();
    };
    const onKey = (event: KeyboardEvent) => event.key === 'Escape' && onClose();
    document.addEventListener('pointerdown', onDown, true);
    ref.current?.addEventListener('keydown', onKey);
    const node = ref.current;
    (node?.querySelector('button, input, select') as HTMLElement | null)?.focus();
    return () => {
      document.removeEventListener('pointerdown', onDown, true);
      node?.removeEventListener('keydown', onKey);
    };
  }, [onClose]);
  return (
    <div ref={ref} className={className ? `popover ${className}` : 'popover'} role="dialog" aria-label={label} onClick={(e) => e.stopPropagation()}>
      {children}
    </div>
  );
}

/**
 * 数字输入框：输入过程中保留原文（例如「43.」），能解析成数字时才提交，失焦后显示规范值。
 * 不用 type="number"，避免浏览器在受控输入里吞掉小数点。
 */
export function NumberInput({ value, onChange, min, max, integer, className = 'input', style, label, placeholder }: {
  value: number | null;
  onChange: (value: number) => void;
  min?: number;
  max?: number;
  integer?: boolean;
  className?: string;
  style?: CSSProperties;
  label?: string;
  placeholder?: string;
}) {
  const [text, setText] = useState(value === null ? '' : String(value));
  const [focused, setFocused] = useState(false);
  useEffect(() => {
    if (!focused) setText(value === null ? '' : String(value));
  }, [value, focused]);
  return (
    <input
      className={className}
      style={style}
      aria-label={label}
      placeholder={placeholder}
      inputMode={integer ? 'numeric' : 'decimal'}
      value={text}
      onFocus={() => setFocused(true)}
      onBlur={() => setFocused(false)}
      onChange={(event) => {
        const raw = event.target.value;
        setText(raw);
        let number = Number(raw);
        if (raw.trim() === '' || !Number.isFinite(number)) return;
        if (integer) number = Math.round(number);
        if (min !== undefined) number = Math.max(min, number);
        if (max !== undefined) number = Math.min(max, number);
        onChange(number);
      }}
    />
  );
}

export function Stepper({ value, min = 1, max = 99, onChange, label }: { value: number; min?: number; max?: number; onChange: (v: number) => void; label: string }) {
  return (
    <span className="stepper" role="group" aria-label={label}>
      <button type="button" aria-label="减一" onClick={() => onChange(Math.max(min, value - 1))} disabled={value <= min}>
        <Icon name="minus" size={14} />
      </button>
      <span aria-live="polite">× {value}</span>
      <button type="button" aria-label="加一" onClick={() => onChange(Math.min(max, value + 1))} disabled={value >= max}>
        <Icon name="plus" size={14} />
      </button>
    </span>
  );
}
