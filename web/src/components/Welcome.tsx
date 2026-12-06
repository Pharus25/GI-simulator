import { useState, type CSSProperties } from 'react';
import { Icon, Sticker } from './ui';

const DISMISSED_KEY = 'escoffier-kitchen.welcome-dismissed';

function wasDismissed(): boolean {
  try {
    return localStorage.getItem(DISMISSED_KEY) === '1';
  } catch {
    return false;
  }
}

/** 欢迎卡是否显示：每个浏览器只出现到第一次关掉为止。 */
export function useWelcome(): [boolean, () => void] {
  const [open, setOpen] = useState(() => !wasDismissed());
  const dismiss = () => {
    setOpen(false);
    try {
      localStorage.setItem(DISMISSED_KEY, '1');
    } catch {
      // 隐私模式下记不住，下次还会出现，不影响使用。
    }
  };
  return [open, dismiss];
}

const STEPS: [string, string][] = [
  ['配队伍', '点角色卡修改配装'],
  ['写手法', '点选动作，或用文本写'],
  ['开始模拟', '看 DPS 和完整报告'],
];

/** 工作台最上方的欢迎卡：爱可菲表情、三步用法，背景是她的名片横条。 */
export function Welcome({ onClose }: { onClose: () => void }) {
  return (
    <section
      className="card welcome ornate"
      aria-labelledby="welcome-title"
      style={{ '--namecard-strip': `url(${import.meta.env.BASE_URL}icons/banner/escoffier-strip.webp)` } as CSSProperties}
    >
      <Sticker mood="happy" size={88} className="welcome-sticker" />
      <div className="welcome-text">
        <div className="over">BIENVENUE · 欢迎</div>
        <h2 id="welcome-title" className="welcome-title">欢迎来到<wbr />爱可菲的实验厨房</h2>
        <ol className="welcome-steps">
          {STEPS.map(([title, detail]) => (
            <li key={title}><b>{title}</b><span>{detail}</span></li>
          ))}
        </ol>
      </div>
      <button type="button" className="icon-btn welcome-close" aria-label="关闭欢迎卡，以后不再显示" onClick={onClose}>
        <Icon name="close" size={16} />
      </button>
    </section>
  );
}
