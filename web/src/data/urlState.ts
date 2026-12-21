import { addDays, addMonths, isIsoDate } from './dates';

export type Camada = 'hex' | 'calor';
export type Aba = 'mapa' | 'bairros' | 'dados' | 'sobre';

export interface UrlState {
  inicio?: string;
  fim?: string;
  categoria: string;
  tipoLocal: string;
  camada: Camada;
  aba: Aba;
}

export interface Coverage {
  inicio: string;
  fim: string;
  ultimoAno?: number;
}

export interface SanitizedPeriod {
  inicio: string;
  fim: string;
  ajustado: boolean;
  mensagem?: string;
}

export const DEFAULT_URL_STATE: UrlState = {
  categoria: '',
  tipoLocal: '',
  camada: 'hex',
  aba: 'mapa',
};

export function parseUrlState(search: string): UrlState {
  const params = new URLSearchParams(search);
  const inicio = params.get('inicio') ?? undefined;
  const fim = params.get('fim') ?? undefined;
  const camadaParam = params.get('camada');
  const abaParam = params.get('aba');
  const abaValida: Aba[] = ['mapa', 'bairros', 'dados', 'sobre'];
  return {
    inicio: inicio && isIsoDate(inicio) ? inicio : undefined,
    fim: fim && isIsoDate(fim) ? fim : undefined,
    categoria: params.get('categoria') ?? '',
    tipoLocal: params.get('tipoLocal') ?? '',
    camada: camadaParam === 'calor' ? 'calor' : 'hex',
    aba: abaParam && abaValida.includes(abaParam as Aba) ? (abaParam as Aba) : 'mapa',
  };
}

export function serializeUrlState(state: UrlState): string {
  const params = new URLSearchParams();
  if (state.inicio) params.set('inicio', state.inicio);
  if (state.fim) params.set('fim', state.fim);
  if (state.categoria) params.set('categoria', state.categoria);
  if (state.tipoLocal) params.set('tipoLocal', state.tipoLocal);
  if (state.camada !== 'hex') params.set('camada', state.camada);
  if (state.aba !== 'mapa') params.set('aba', state.aba);
  const query = params.toString();
  return query ? `?${query}` : '';
}

export function sanitizePeriod(
  inicio: string | undefined,
  fim: string | undefined,
  coverage: Coverage,
): SanitizedPeriod {
  const defaultFim = coverage.fim;
  const defaultInicio =
    addDays(defaultFim, -29) < coverage.inicio ? coverage.inicio : addDays(defaultFim, -29);
  let start = inicio && isIsoDate(inicio) ? inicio : defaultInicio;
  let end = fim && isIsoDate(fim) ? fim : defaultFim;
  let ajustado = false;
  let mensagem: string | undefined;

  if (start < coverage.inicio) {
    start = coverage.inicio;
    ajustado = true;
    mensagem = 'A data inicial foi ajustada para o início da cobertura disponível.';
  }
  if (end > coverage.fim) {
    end = coverage.fim;
    ajustado = true;
    mensagem = 'A data final foi ajustada para o último dia disponível.';
  }
  if (start > end) {
    if (start > coverage.fim) start = coverage.fim;
    if (end < coverage.inicio) end = coverage.inicio;
    if (start > end) {
      start = coverage.inicio;
      end = coverage.fim;
    }
    ajustado = true;
    mensagem = 'O período foi ajustado para uma faixa válida dentro da cobertura.';
  }
  return { inicio: start, fim: end, ajustado, mensagem };
}

export interface ShortcutRange {
  label: string;
  inicio: string;
  fim: string;
}

export function buildShortcutRanges(coverage: Coverage): ShortcutRange[] {
  const fim = coverage.fim;
  const ultimoAno = coverage.ultimoAno ?? Number(fim.slice(0, 4));
  const ranges: ShortcutRange[] = [
    { label: '7 dias', inicio: addDays(fim, -6), fim },
    { label: '30 dias', inicio: addDays(fim, -29), fim },
    { label: '3 meses', inicio: addMonths(fim, -3), fim },
    { label: '6 meses', inicio: addMonths(fim, -6), fim },
    { label: '12 meses', inicio: addMonths(fim, -12), fim },
    {
      label: 'Ano atual',
      inicio: `${ultimoAno}-01-01`,
      fim: `${ultimoAno}-12-31`,
    },
    {
      label: 'Ano passado',
      inicio: `${ultimoAno - 1}-01-01`,
      fim: `${ultimoAno - 1}-12-31`,
    },
  ];
  return ranges.map((range) => {
    const adjusted = sanitizePeriod(range.inicio, range.fim, coverage);
    return { ...range, inicio: adjusted.inicio, fim: adjusted.fim };
  });
}
