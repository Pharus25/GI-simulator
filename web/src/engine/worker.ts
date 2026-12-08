/// <reference lib="webworker" />
/**
 * 在 Web Worker 里运行 Python 引擎，模拟时不卡住页面。
 * 运行时从 jsDelivr 下载 Pyodide；引擎 wheel 和游戏数据来自本站的 py/ 目录（scripts/build_web.py 生成）。
 */
import { loadPyodide, version, type PyodideInterface } from 'pyodide';

export type EngineMethod = 'catalog' | 'simulate' | 'brief' | 'panels';
export type WorkerRequest = { type: 'boot'; base: string } | { type: 'call'; id: number; method: EngineMethod; args: string[] };
export type WorkerMessage =
  | { type: 'progress'; stage: 'runtime' | 'packages' | 'data' | 'ready'; text: string }
  | { type: 'failed'; error: string }
  | { type: 'result'; id: number; value?: string; error?: string };

const scope = self as unknown as DedicatedWorkerGlobalScope;
const post = (message: WorkerMessage) => scope.postMessage(message);
let engine: Promise<{ py: PyodideInterface; call: (method: EngineMethod, args: string[]) => string }> | null = null;

async function boot(base: string) {
  post({ type: 'progress', stage: 'runtime', text: '正在下载 Python 运行环境…' });
  const py = await loadPyodide({ indexURL: `https://cdn.jsdelivr.net/pyodide/v${version}/full/` });
  const manifestResponse = await fetch(new URL('py/manifest.json', base), { cache: 'no-cache' });
  if (!manifestResponse.ok) throw new Error('找不到引擎文件 py/manifest.json，请先运行 npm run py');
  const manifest = (await manifestResponse.json()) as { wheel: string; assets: string; version: string };

  post({ type: 'progress', stage: 'packages', text: '正在安装模拟器引擎…' });
  await py.loadPackage('micropip');
  const micropip = py.pyimport('micropip');
  // wheel 文件名不随版本变，带上版本号，免得浏览器用缓存里的旧引擎。
  await micropip.install(new URL(`py/${manifest.wheel}?v=${manifest.version}`, base).href);

  post({ type: 'progress', stage: 'data', text: '正在载入游戏数据…' });
  const assets = await fetch(new URL(`py/${manifest.assets}?v=${manifest.version}`, base));
  if (!assets.ok) throw new Error('游戏数据下载失败');
  py.unpackArchive(await assets.arrayBuffer(), 'zip', { extractDir: '/assets' });
  py.runPython("import os; os.environ['GI_SIMULATOR_ASSETS'] = '/assets'");
  const web = py.pyimport('gi_simulator.web');
  // 先读一遍角色目录，顺便把常用模块导入好，第一次模拟就不用再等。
  web.catalog();
  post({ type: 'progress', stage: 'ready', text: '引擎已就绪' });
  return { py, call: (method: EngineMethod, args: string[]) => web[method](...args) as string };
}

scope.onmessage = async (event: MessageEvent<WorkerRequest>) => {
  const request = event.data;
  if (request.type === 'boot') {
    engine ??= boot(request.base);
    engine.catch((error: unknown) => post({ type: 'failed', error: String((error as Error)?.message ?? error) }));
    return;
  }
  try {
    if (!engine) throw new Error('引擎还没有启动');
    const { call } = await engine;
    post({ type: 'result', id: request.id, value: call(request.method, request.args) });
  } catch (error) {
    post({ type: 'result', id: request.id, error: String((error as Error)?.message ?? error) });
  }
};
