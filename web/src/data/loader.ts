import type { IndexData, YearData } from './types';

export interface DataLoaderOptions {
  fetchImpl?: typeof fetch;
  baseUrl?: string;
}

export class DataLoader {
  private readonly fetchImpl: typeof fetch;
  private readonly baseUrl: string;
  private indexPromise?: Promise<IndexData>;
  private readonly yearPromises = new Map<string, Promise<YearData>>();

  constructor(options: DataLoaderOptions = {}) {
    this.fetchImpl = options.fetchImpl ?? ((input, init) => globalThis.fetch(input, init));
    const base = options.baseUrl ?? (import.meta.env.BASE_URL || '/');
    this.baseUrl = base.endsWith('/') ? base : `${base}/`;
  }

  loadIndex(): Promise<IndexData> {
    if (!this.indexPromise) {
      this.indexPromise = this.fetchJson<IndexData>('data/indice.json').catch((error) => {
        this.indexPromise = undefined;
        throw error;
      });
    }
    return this.indexPromise;
  }

  loadYear(ano: string): Promise<YearData> {
    let promise = this.yearPromises.get(ano);
    if (!promise) {
      promise = this.fetchJson<YearData>(`data/${ano}.json`).catch((error) => {
        this.yearPromises.delete(ano);
        throw error;
      });
      this.yearPromises.set(ano, promise);
    }
    return promise;
  }

  loadYears(anos: string[]): Promise<YearData[]> {
    return Promise.all(anos.map((ano) => this.loadYear(ano)));
  }

  private async fetchJson<T>(path: string): Promise<T> {
    const response = await this.fetchImpl(`${this.baseUrl}${path}`);
    if (!response.ok) {
      throw new Error(`Falha ao carregar ${path}: HTTP ${response.status}`);
    }
    return (await response.json()) as T;
  }
}
