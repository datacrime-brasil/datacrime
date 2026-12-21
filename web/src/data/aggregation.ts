import {
  dayIndexOfIso,
  daysInclusive,
  formatBrDate,
  formatMonthKey,
  isoFromDayIndex,
  monthKey,
  weekStartIso,
} from './dates';
import type { IndexData, YearData } from './types';

export interface Filters {
  inicio: string;
  fim: string;
  categoria?: string;
  tipoLocal?: string;
}

export interface CategoryTotal {
  categoriaId: string;
  nome: string;
  sensivel: boolean;
  total: number;
}

export interface CellAggregate {
  celulaId: string;
  total: number;
  categorias: Record<string, number>;
}

export interface BairroAggregate {
  bairroId: string;
  nome: string;
  total: number;
  categorias: Record<string, number>;
}

export type Granularity = 'dia' | 'semana' | 'mes';

export interface SeriesPoint {
  key: string;
  label: string;
  total: number;
}

export function yearsNeeded(inicio: string, fim: string, index: IndexData): string[] {
  const startYear = Number(inicio.slice(0, 4));
  const endYear = Number(fim.slice(0, 4));
  return Object.keys(index.anos)
    .filter((ano) => Number(ano) >= startYear && Number(ano) <= endYear)
    .sort();
}

function sensitiveSet(index: IndexData): Set<string> {
  return new Set(index.categorias.filter((c) => c.sensivel).map((c) => c.id));
}

function rangeBounds(filters: Filters, index: IndexData): [number, number] {
  return [dayIndexOfIso(filters.inicio, index.diaZero), dayIndexOfIso(filters.fim, index.diaZero)];
}

export function aggregateMunicipalTotals(
  years: YearData[],
  index: IndexData,
  filters: Filters,
): CategoryTotal[] {
  const [startDay, endDay] = rangeBounds(filters, index);
  const sensitive = sensitiveSet(index);
  const names = new Map(index.categorias.map((c) => [c.id, c]));
  const totals = new Map<string, number>();
  for (const year of years) {
    for (const [dia, categoriaId, total] of year.totaisMunicipio) {
      if (dia < startDay || dia > endDay) continue;
      if (filters.categoria && categoriaId !== filters.categoria) continue;
      if (!Number.isFinite(total) || total <= 0) continue;
      if (sensitive.has(categoriaId) && total < index.limiares.categoriaSensivel) continue;
      totals.set(categoriaId, (totals.get(categoriaId) ?? 0) + total);
    }
  }
  return [...totals.entries()]
    .map(([categoriaId, total]) => {
      const info = names.get(categoriaId);
      return {
        categoriaId,
        nome: info?.nome ?? categoriaId,
        sensivel: info?.sensivel ?? sensitive.has(categoriaId),
        total,
      };
    })
    .sort((a, b) => b.total - a.total || a.categoriaId.localeCompare(b.categoriaId));
}

export function aggregateCells(
  years: YearData[],
  index: IndexData,
  filters: Filters,
): CellAggregate[] {
  const [startDay, endDay] = rangeBounds(filters, index);
  const sensitive = sensitiveSet(index);
  const cells = new Map<string, CellAggregate>();
  for (const year of years) {
    for (const [dia, celulaId, categoriaId, tipoLocalId, total] of year.celulas) {
      if (dia < startDay || dia > endDay) continue;
      if (!celulaId || sensitive.has(categoriaId)) continue;
      if (!Number.isFinite(total) || total < index.limiares.celula) continue;
      if (filters.categoria && categoriaId !== filters.categoria) continue;
      if (filters.tipoLocal && tipoLocalId !== filters.tipoLocal) continue;
      const current = cells.get(celulaId) ?? { celulaId, total: 0, categorias: {} };
      current.total += total;
      current.categorias[categoriaId] = (current.categorias[categoriaId] ?? 0) + total;
      cells.set(celulaId, current);
    }
  }
  return [...cells.values()]
    .filter((cell) => cell.total >= index.limiares.celula)
    .sort((a, b) => b.total - a.total || a.celulaId.localeCompare(b.celulaId));
}

export function aggregateBairros(
  years: YearData[],
  index: IndexData,
  filters: Filters,
): BairroAggregate[] {
  const [startDay, endDay] = rangeBounds(filters, index);
  const sensitive = sensitiveSet(index);
  const names = new Map(index.bairros.map((b) => [b.id, b.nome]));
  const bairros = new Map<string, BairroAggregate>();
  for (const year of years) {
    for (const [dia, bairroId, categoriaId, total] of year.bairros) {
      if (dia < startDay || dia > endDay) continue;
      if (sensitive.has(categoriaId)) continue;
      if (!names.has(bairroId)) continue;
      if (!Number.isFinite(total) || total < index.limiares.bairro) continue;
      if (filters.categoria && categoriaId !== filters.categoria) continue;
      const current = bairros.get(bairroId) ?? {
        bairroId,
        nome: names.get(bairroId) ?? bairroId,
        total: 0,
        categorias: {},
      };
      current.total += total;
      current.categorias[categoriaId] = (current.categorias[categoriaId] ?? 0) + total;
      bairros.set(bairroId, current);
    }
  }
  return [...bairros.values()]
    .filter((bairro) => bairro.total >= index.limiares.bairro)
    .sort((a, b) => b.total - a.total || a.bairroId.localeCompare(b.bairroId));
}

export function chooseGranularity(days: number): Granularity {
  if (days <= 31) return 'dia';
  if (days <= 180) return 'semana';
  return 'mes';
}

export function aggregateSeries(
  years: YearData[],
  index: IndexData,
  filters: Filters,
  granularity?: Granularity,
): { granularity: Granularity; points: SeriesPoint[] } {
  const days = daysInclusive(filters.inicio, filters.fim);
  const chosen = granularity ?? chooseGranularity(days);
  const [startDay, endDay] = rangeBounds(filters, index);
  const sensitive = sensitiveSet(index);
  const totals = new Map<string, number>();
  for (const year of years) {
    for (const [dia, categoriaId, total] of year.totaisMunicipio) {
      if (dia < startDay || dia > endDay) continue;
      if (filters.categoria && categoriaId !== filters.categoria) continue;
      if (!Number.isFinite(total) || total <= 0) continue;
      if (sensitive.has(categoriaId) && total < index.limiares.categoriaSensivel) continue;
      const iso = isoFromDayIndex(dia, index.diaZero);
      const key = chosen === 'dia' ? iso : chosen === 'semana' ? weekStartIso(iso) : monthKey(iso);
      totals.set(key, (totals.get(key) ?? 0) + total);
    }
  }
  const points = [...totals.entries()]
    .map(([key, total]) => ({ key, label: labelForKey(key, chosen), total }))
    .sort((a, b) => a.key.localeCompare(b.key));
  return { granularity: chosen, points };
}

function labelForKey(key: string, granularity: Granularity): string {
  if (granularity === 'mes') return formatMonthKey(key);
  if (granularity === 'semana') return `sem. ${formatBrDate(key)}`;
  return formatBrDate(key);
}

export function aggregateBairrosRanking(
  years: YearData[],
  index: IndexData,
  filters: Filters,
): BairroAggregate[] {
  return aggregateBairros(years, index, filters);
}

export function isSensitiveCategory(index: IndexData, categoriaId: string): boolean {
  if (!categoriaId) return false;
  return index.categorias.some((c) => c.id === categoriaId && c.sensivel);
}

export function filterOptions(index: IndexData): {
  categorias: { id: string; nome: string }[];
  tiposLocal: { id: string; nome: string }[];
} {
  return {
    categorias: index.categorias.map((c) => ({ id: c.id, nome: c.nome })),
    tiposLocal: index.tiposLocal.map((t) => ({ id: t.id, nome: t.nome })),
  };
}
