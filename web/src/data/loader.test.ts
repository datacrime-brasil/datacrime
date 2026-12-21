import { describe, expect, it, vi } from 'vitest';
import { DataLoader } from './loader';

function jsonResponse(payload: unknown, status = 200): Response {
  return new Response(JSON.stringify(payload), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

describe('DataLoader', () => {
  it('carrega índice com cache e apenas os anos necessários', async () => {
    const calls: string[] = [];
    const fetchImpl = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      calls.push(url);
      if (url.endsWith('indice.json')) {
        return jsonResponse({ ano: 'indice' });
      }
      if (url.endsWith('2025.json')) return jsonResponse({ ano: 2025 });
      if (url.endsWith('2026.json')) return jsonResponse({ ano: 2026 });
      return jsonResponse({}, 404);
    }) as unknown as typeof fetch;

    const loader = new DataLoader({ fetchImpl, baseUrl: '/' });
    const [index1, index2] = await Promise.all([loader.loadIndex(), loader.loadIndex()]);
    expect(index1).toEqual({ ano: 'indice' });
    expect(index2).toBe(index1);
    expect(calls.filter((url) => url.endsWith('indice.json'))).toHaveLength(1);

    const years = await loader.loadYears(['2025', '2026']);
    expect(years).toHaveLength(2);
    expect(calls.some((url) => url.includes('2022.json'))).toBe(false);
    await loader.loadYear('2025');
    expect(calls.filter((url) => url.endsWith('2025.json'))).toHaveLength(1);
  });

  it('propaga erro HTTP e permite nova tentativa', async () => {
    let failFirst = true;
    const fetchImpl = vi.fn(async () => {
      if (failFirst) {
        failFirst = false;
        return jsonResponse({}, 500);
      }
      return jsonResponse({ ano: 2025 });
    }) as unknown as typeof fetch;
    const loader = new DataLoader({ fetchImpl, baseUrl: '/' });
    await expect(loader.loadYear('2025')).rejects.toThrow('HTTP 500');
    await expect(loader.loadYear('2025')).resolves.toEqual({ ano: 2025 });
  });
});
