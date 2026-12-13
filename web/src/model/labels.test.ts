import { describe, expect, it } from 'vitest';
import { PARAM_LABELS, PARAM_TOGGLES } from './labels';

type Catalog = { characters: Record<string, { action_params?: Record<string, string[]> }> };

// 引擎目录由 scripts/build_web.py 生成（不入库）；没生成时跳过。
const catalog = Object.values(import.meta.glob<Catalog>('../../public/py/catalog.json', { eager: true, import: 'default' }))[0];

describe.skipIf(!catalog)('PARAM_LABELS', () => {
  it('names every parameter the catalog declares', () => {
    const params = new Set(Object.values(catalog!.characters).flatMap((c) => Object.values(c.action_params ?? {}).flat()));
    expect(params.size).toBeGreaterThan(0);
    expect([...params].filter((p) => !(p in PARAM_LABELS) && !(p in PARAM_TOGGLES)).sort()).toEqual([]);
  });
});
