import { useSyncExternalStore } from 'react';
import type { BattleSummary, Catalog, RunOptions, StatMap, Team } from '../model/types';
import { engineTeam } from '../model/team';
import type { EngineSequence } from '../model/rotation';
import type { BriefResult, RunRequest } from '../model/compare';
import type { EngineMethod, WorkerMessage, WorkerRequest } from './worker';

export type EngineStatus =
  | { state: 'loading'; text: string; step: number }
  | { state: 'ready' }
  | { state: 'failed'; error: string };

const STAGES = ['runtime', 'packages', 'data', 'ready'];

/** 页面打开时就开始在后台加载引擎；调用按顺序排队执行。 */
class EngineClient {
  private worker: Worker | null = null;
  private nextId = 1;
  private pending = new Map<number, { resolve: (value: string) => void; reject: (error: Error) => void }>();
  private listeners = new Set<() => void>();
  status: EngineStatus = { state: 'loading', text: '准备启动计算引擎…', step: 0 };

  start() {
    if (this.worker) return;
    this.worker = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
    this.worker.onmessage = (event: MessageEvent<WorkerMessage>) => this.receive(event.data);
    this.worker.onerror = (event) => this.setStatus({ state: 'failed', error: event.message || '引擎加载失败' });
    this.post({ type: 'boot', base: new URL('./', document.baseURI).href });
  }

  private post(message: WorkerRequest) {
    this.worker!.postMessage(message);
  }

  private receive(message: WorkerMessage) {
    if (message.type === 'progress') {
      this.setStatus(message.stage === 'ready' ? { state: 'ready' } : { state: 'loading', text: message.text, step: STAGES.indexOf(message.stage) });
    } else if (message.type === 'failed') {
      this.setStatus({ state: 'failed', error: message.error });
    } else {
      const entry = this.pending.get(message.id);
      this.pending.delete(message.id);
      if (message.error !== undefined) entry?.reject(new Error(message.error));
      else entry?.resolve(message.value!);
    }
  }

  private setStatus(status: EngineStatus) {
    this.status = status;
    this.listeners.forEach((listener) => listener());
  }

  subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  private async call<T>(method: EngineMethod, ...args: string[]): Promise<T> {
    this.start();
    const id = this.nextId++;
    const text = await new Promise<string>((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.post({ type: 'call', id, method, args });
    });
    const data = JSON.parse(text) as { ok: boolean; error?: string } & T;
    if (!data.ok) throw new EngineInputError(data.error ?? '配置有误');
    return data;
  }

  catalog() {
    return this.call<Catalog>('catalog');
  }

  async simulate(team: Team, sequence: EngineSequence, options: RunOptions) {
    const data = await this.call<{ result: BattleSummary }>('simulate', JSON.stringify(engineTeam(team)), JSON.stringify(sequence), JSON.stringify(options));
    return data.result;
  }

  /** 只要汇总数字的模拟（换武器对比用）。request.team 须已经过 runTeam 处理。 */
  async brief(request: RunRequest) {
    const data = await this.call<{ result: BriefResult }>('brief', JSON.stringify(request.team), JSON.stringify(request.sequence), JSON.stringify(request.options));
    return data.result;
  }

  async panels(team: Team) {
    return this.call<{ panels: Record<string, StatMap>; names: Record<string, string> }>('panels', JSON.stringify(engineTeam(team)));
  }
}

/** 引擎拒绝了输入（配置校验失败），与引擎本身出错区分开。 */
export class EngineInputError extends Error {}

export const engine = new EngineClient();

export function useEngineStatus(): EngineStatus {
  return useSyncExternalStore(engine.subscribe, () => engine.status);
}
