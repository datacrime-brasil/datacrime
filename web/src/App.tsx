import * as Dialog from '@radix-ui/react-dialog';
import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  aggregateBairros,
  aggregateCells,
  aggregateMunicipalTotals,
  aggregateSeries,
  filterOptions,
  isSensitiveCategory,
  yearsNeeded,
  type Filters as FiltersType,
} from './data/aggregation';
import { formatBrPeriod } from './data/dates';
import { DataLoader } from './data/loader';
import type { IndexData, YearData } from './data/types';
import {
  parseUrlState,
  sanitizePeriod,
  serializeUrlState,
  type Aba,
  type Camada,
  type UrlState,
} from './data/urlState';
import { CategoryBars, TimeSeriesChart } from './components/Charts';
import { DetailPanel } from './components/DetailPanel';
import { Filters } from './components/Filters';
import { MapView } from './components/MapView';
import { PeriodSelector } from './components/PeriodSelector';
import { BairrosTable, CellsTable } from './components/Tables';

const TABS: { id: Aba; label: string }[] = [
  { id: 'mapa', label: 'Mapa' },
  { id: 'bairros', label: 'Bairros' },
  { id: 'dados', label: 'Dados' },
  { id: 'sobre', label: 'Sobre' },
];

function AboutPanel({ index }: { index: IndexData }) {
  return (
    <section className="flex flex-col gap-3 text-sm leading-relaxed text-slate-800">
      <h2 className="text-lg font-semibold">Sobre os dados e a privacidade</h2>
      <p>
        Este site apresenta registros de ocorrências criminais da Secretaria da Segurança Pública de
        São Paulo (SSP-SP) para São Carlos, agregados por área. Os números representam registros
        oficiais, não uma medida de risco real nem de periculosidade de pessoas ou bairros.
      </p>
      <ul className="list-disc space-y-1 pl-5">
        <li>Data de referência: data do fato; recortes usam intervalo inclusivo.</li>
        <li>
          Células H3 (resolução 9) e bairros só são exibidos com {index.limiares.celula} e{' '}
          {index.limiares.bairro} ou mais registros publicados, respectivamente; categorias
          sensíveis só aparecem em totais municipais/mensais com {index.limiares.categoriaSensivel}{' '}
          ou mais registros.
        </li>
        <li>
          A supressão já ocorre nos arquivos públicos: a interface não recebe nem reconstrói
          contagens omitidas por diferença ou combinação de recortes.
        </li>
        <li>
          Bairros usam nomes normalizados (cobertura do dicionário: 93,29%); não há polígonos
          oficiais de bairros de São Carlos. Por isso o MVP não exibe mapa coroplético de bairros.
        </li>
        <li>
          Dias sem cobertura não são preenchidos com zero. Dados do ano mais recente podem ser
          preliminares.
        </li>
      </ul>
      <p>
        Fonte: SSP-SP — microdados georreferenciados. Dados brutos não são redistribuídos pelo
        projeto. Metodologia completa e decisões da Fase 0 estão em <code>docs/</code> no
        repositório.
      </p>
      <p className="text-xs text-slate-600">
        Política de privacidade versão {index.politicaPrivacidadeVersao}. Última extração:{' '}
        {index.dataExtracao}. Cobertura:{' '}
        {formatBrPeriod(index.cobertura.inicio, index.cobertura.fim)}.
      </p>
    </section>
  );
}

export default function App() {
  const [loader] = useState(() => new DataLoader());

  const [urlState, setUrlState] = useState<UrlState>(() =>
    parseUrlState(typeof window === 'undefined' ? '' : window.location.search),
  );
  const [index, setIndex] = useState<IndexData | null>(null);
  const [years, setYears] = useState<YearData[]>([]);
  const [loadingIndex, setLoadingIndex] = useState(true);
  const [loadingYears, setLoadingYears] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [periodNotice, setPeriodNotice] = useState<string | undefined>(undefined);
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [selectedCellId, setSelectedCellId] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    loader
      .loadIndex()
      .then((data) => {
        if (!cancelled) {
          setIndex(data);
          setLoadingIndex(false);
          const current = parseUrlState(
            typeof window === 'undefined' ? '' : window.location.search,
          );
          const sanitized = sanitizePeriod(current.inicio, current.fim, {
            inicio: data.cobertura.inicio,
            fim: data.cobertura.fim,
            ultimoAno: data.cobertura.ultimoAno,
          });
          setPeriodNotice(sanitized.mensagem);
          setUrlState((previous) => ({
            ...previous,
            inicio: sanitized.inicio,
            fim: sanitized.fim,
          }));
        }
      })
      .catch((reason: unknown) => {
        if (!cancelled) {
          setError(reason instanceof Error ? reason.message : 'Falha ao carregar os dados.');
          setLoadingIndex(false);
        }
      });
    return () => {
      cancelled = true;
    };
  }, [loader]);

  useEffect(() => {
    const onPopState = () => setUrlState(parseUrlState(window.location.search));
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  useEffect(() => {
    const query = serializeUrlState(urlState);
    const next = `${window.location.pathname}${query}${window.location.hash}`;
    window.history.replaceState({}, '', next);
  }, [urlState]);

  useEffect(() => {
    if (!index || !urlState.inicio || !urlState.fim) return;
    const anos = yearsNeeded(urlState.inicio, urlState.fim, index);
    let cancelled = false;
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setLoadingYears(true);
    setError(null);
    loader
      .loadYears(anos)
      .then((data) => {
        if (!cancelled) setYears(data);
      })
      .catch((reason: unknown) => {
        if (!cancelled) {
          setError(
            reason instanceof Error ? reason.message : 'Falha ao carregar os dados do período.',
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoadingYears(false);
      });
    return () => {
      cancelled = true;
    };
  }, [index, loader, urlState.inicio, urlState.fim]);

  const inicio = urlState.inicio ?? '';
  const fim = urlState.fim ?? '';
  const filters: FiltersType = useMemo(
    () => ({
      inicio,
      fim,
      categoria: urlState.categoria || undefined,
      tipoLocal: urlState.tipoLocal || undefined,
    }),
    [fim, inicio, urlState.categoria, urlState.tipoLocal],
  );

  const categoryTotals = useMemo(
    () => (index ? aggregateMunicipalTotals(years, index, filters) : []),
    [filters, index, years],
  );
  const cells = useMemo(
    () => (index ? aggregateCells(years, index, filters) : []),
    [filters, index, years],
  );
  const bairros = useMemo(
    () => (index ? aggregateBairros(years, index, filters) : []),
    [filters, index, years],
  );
  const series = useMemo(
    () =>
      index ? aggregateSeries(years, index, filters) : { granularity: 'dia' as const, points: [] },
    [filters, index, years],
  );
  const sensitiveFilter = index ? isSensitiveCategory(index, urlState.categoria) : false;
  const municipalTotal = categoryTotals.reduce((sum, item) => sum + item.total, 0);
  const options = useMemo(
    () => (index ? filterOptions(index) : { categorias: [], tiposLocal: [] }),
    [index],
  );
  const selectedCell = cells.find((cell) => cell.celulaId === selectedCellId) ?? null;

  const updateState = useCallback((partial: Partial<UrlState>) => {
    setUrlState((previous) => ({ ...previous, ...partial }));
  }, []);
  const selectCell = useCallback((cellId: string) => setSelectedCellId(cellId), []);
  const clearCell = useCallback(() => setSelectedCellId(null), []);

  const controls = index ? (
    <>
      <PeriodSelector
        inicio={inicio}
        fim={fim}
        minIso={index.cobertura.inicio}
        maxIso={index.cobertura.fim}
        ultimoAno={index.cobertura.ultimoAno}
        onChange={(start, end) => updateState({ inicio: start, fim: end })}
      />
      <Filters
        categorias={options.categorias}
        tiposLocal={options.tiposLocal}
        categoria={urlState.categoria}
        tipoLocal={urlState.tipoLocal}
        camada={urlState.camada}
        onCategoriaChange={(categoria) => updateState({ categoria })}
        onTipoLocalChange={(tipoLocal) => updateState({ tipoLocal })}
        onCamadaChange={(camada: Camada) => updateState({ camada })}
      />
    </>
  ) : null;

  const lowVolumeMessage =
    'Poucos registros neste período para exibir o mapa com proteção de privacidade. Amplie o período ou veja o total da cidade.';

  return (
    <div className="min-h-screen bg-slate-50 pb-20 text-slate-900 lg:pb-4">
      <header className="border-b border-slate-200 bg-white px-4 py-3">
        <div className="mx-auto flex max-w-7xl flex-col gap-2">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <h1 className="text-xl font-bold text-slate-900">DataCrime — São Carlos</h1>
              <p className="text-sm text-slate-600">
                Registros de ocorrências da SSP-SP por área — não é uma medida de risco real.
              </p>
            </div>
            {index && (
              <div className="flex flex-wrap gap-2 text-xs text-slate-700">
                <span className="rounded-full bg-slate-100 px-3 py-1">
                  Período:{' '}
                  {formatBrPeriod(inicio || index.cobertura.inicio, fim || index.cobertura.fim)}
                </span>
                <span className="rounded-full bg-slate-100 px-3 py-1">
                  Última extração: {index.dataExtracao}
                </span>
                <span className="rounded-full bg-slate-100 px-3 py-1">
                  Último dia disponível: {index.cobertura.ultimoDiaDisponivel}
                </span>
              </div>
            )}
          </div>
          {index?.cobertura.preliminar && (
            <p role="note" className="rounded bg-amber-50 p-2 text-xs text-amber-900">
              Dados preliminares: o ano mais recente pode estar incompleto; confira a cobertura
              antes de interpretar tendências.
            </p>
          )}
          {periodNotice && (
            <p role="status" className="rounded bg-sky-50 p-2 text-xs text-sky-900">
              {periodNotice}
            </p>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-7xl p-4">
        {loadingIndex && (
          <p role="status" className="rounded bg-white p-4 text-sm shadow">
            Carregando dados…
          </p>
        )}
        {error && (
          <div
            role="alert"
            className="rounded border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900"
          >
            <p>{error}</p>
            <button
              type="button"
              className="focus-ring mt-2 min-h-11 rounded border border-rose-300 bg-white px-3 py-1"
              onClick={() => window.location.reload()}
            >
              Tentar novamente
            </button>
          </div>
        )}

        {index && inicio && fim && (
          <div className="grid gap-4 lg:grid-cols-[300px_minmax(0,1fr)_320px]">
            <aside className="hidden flex-col gap-4 rounded-lg border border-slate-200 bg-white p-4 lg:flex">
              {controls}
              <div className="border-t border-slate-200 pt-3 text-sm">
                <p className="font-semibold">Total publicado no período</p>
                <p className="text-2xl font-bold text-sky-900">
                  {municipalTotal.toLocaleString('pt-BR')}
                </p>
                {loadingYears && (
                  <p role="status" className="text-xs text-slate-600">
                    Atualizando período…
                  </p>
                )}
              </div>
            </aside>

            <section className="flex min-w-0 flex-col gap-4">
              <div className="flex items-center justify-between gap-2 lg:hidden">
                <div>
                  <p className="text-xs text-slate-600">Total publicado no período</p>
                  <p className="text-xl font-bold text-sky-900">
                    {municipalTotal.toLocaleString('pt-BR')}
                  </p>
                </div>
                <Dialog.Root open={filtersOpen} onOpenChange={setFiltersOpen}>
                  <Dialog.Trigger asChild>
                    <button
                      type="button"
                      className="focus-ring min-h-11 rounded-md border border-slate-300 bg-white px-3 text-sm font-medium"
                    >
                      Filtros e período
                    </button>
                  </Dialog.Trigger>
                  <Dialog.Portal>
                    <Dialog.Overlay className="fixed inset-0 z-40 bg-slate-900/40" />
                    <Dialog.Content className="fixed inset-x-0 bottom-0 z-50 max-h-[85vh] overflow-y-auto rounded-t-2xl bg-white p-4 shadow-2xl">
                      <div className="mb-3 flex items-center justify-between">
                        <div>
                          <Dialog.Title className="text-base font-semibold">
                            Filtros e período
                          </Dialog.Title>
                          <Dialog.Description className="text-xs text-slate-600">
                            Escolha o intervalo, a categoria, o tipo de local e a camada.
                          </Dialog.Description>
                        </div>
                        <Dialog.Close asChild>
                          <button
                            type="button"
                            className="focus-ring min-h-11 rounded px-2 text-sm font-medium text-sky-700"
                          >
                            Fechar
                          </button>
                        </Dialog.Close>
                      </div>
                      <div className="flex flex-col gap-4">{controls}</div>
                    </Dialog.Content>
                  </Dialog.Portal>
                </Dialog.Root>
              </div>

              {urlState.aba === 'mapa' && (
                <>
                  {sensitiveFilter ? (
                    <p
                      role="status"
                      className="rounded border border-sky-200 bg-sky-50 p-4 text-sm text-sky-900"
                    >
                      Categorias sensíveis são exibidas apenas em totais municipais/mensais. O mapa
                      por células e o recorte por bairros não estão disponíveis para esta categoria.
                    </p>
                  ) : loadingYears ? (
                    <p role="status" className="rounded bg-white p-4 text-sm shadow">
                      Carregando dados do período…
                    </p>
                  ) : cells.length === 0 ? (
                    <p
                      role="status"
                      className="rounded border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"
                    >
                      {lowVolumeMessage}
                    </p>
                  ) : (
                    <div className="h-[420px] lg:h-[calc(100vh-250px)] lg:min-h-[460px]">
                      <MapView
                        cells={cells}
                        camada={urlState.camada}
                        selectedCellId={selectedCellId}
                        onSelectCell={selectCell}
                      />
                    </div>
                  )}

                  {categoryTotals.length > 0 && (
                    <section
                      aria-labelledby="titulo-resumo-mapa"
                      className="rounded-lg border border-slate-200 bg-white p-3"
                    >
                      <h2 id="titulo-resumo-mapa" className="text-sm font-semibold">
                        Resumo do período
                      </h2>
                      <p className="mt-1 text-sm text-slate-700">
                        Total publicado: <strong>{municipalTotal.toLocaleString('pt-BR')}</strong>{' '}
                        registros em {categoryTotals.length} categoria(s).{' '}
                        {sensitiveFilter
                          ? 'O mapa não é exibido para categorias sensíveis.'
                          : 'O total municipal inclui registros sem coordenada válida; o mapa cobre apenas coordenadas válidas.'}
                      </p>
                    </section>
                  )}

                  <div className="rounded-lg border border-slate-200 bg-white p-3 lg:hidden">
                    <DetailPanel
                      cell={selectedCell}
                      index={index}
                      municipalTotal={municipalTotal}
                      onClose={clearCell}
                    />
                  </div>

                  <div className="rounded-lg border border-slate-200 bg-white p-3">
                    <CellsTable
                      cells={sensitiveFilter ? [] : cells}
                      index={index}
                      selectedCellId={selectedCellId}
                      onSelectCell={selectCell}
                    />
                  </div>
                </>
              )}

              {urlState.aba === 'bairros' && (
                <div className="rounded-lg border border-slate-200 bg-white p-3">
                  {sensitiveFilter ? (
                    <p
                      role="status"
                      className="rounded border border-sky-200 bg-sky-50 p-4 text-sm text-sky-900"
                    >
                      Categorias sensíveis não são exibidas por bairro; consulte os totais
                      municipais na aba Dados.
                    </p>
                  ) : (
                    <BairrosTable bairros={bairros} index={index} />
                  )}
                </div>
              )}

              {urlState.aba === 'dados' && (
                <div className="flex flex-col gap-4">
                  <div className="rounded-lg border border-slate-200 bg-white p-4">
                    <CategoryBars items={categoryTotals} />
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-white p-4">
                    <TimeSeriesChart points={series.points} granularity={series.granularity} />
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-white p-4">
                    <CellsTable
                      cells={sensitiveFilter ? [] : cells}
                      index={index}
                      selectedCellId={selectedCellId}
                      onSelectCell={selectCell}
                    />
                  </div>
                  <p className="text-xs text-slate-600">
                    Contagens abaixo dos limiares de privacidade (célula: {index.limiares.celula};
                    bairro: {index.limiares.bairro}; categoria sensível:{' '}
                    {index.limiares.categoriaSensivel}) já foram omitidas dos arquivos públicos e
                    não são reconstruídas por cálculos da interface.
                  </p>
                </div>
              )}

              {urlState.aba === 'sobre' && (
                <div className="rounded-lg border border-slate-200 bg-white p-4">
                  <AboutPanel index={index} />
                </div>
              )}
            </section>

            <aside className="hidden flex-col gap-3 lg:flex">
              <DetailPanel
                cell={selectedCell}
                index={index}
                municipalTotal={municipalTotal}
                onClose={clearCell}
              />
              <div className="rounded-lg border border-slate-200 bg-white p-3 text-xs text-slate-600">
                <p className="font-semibold text-slate-800">Privacidade</p>
                <p className="mt-1">
                  Células com menos de {index.limiares.celula} registros, bairros com menos de{' '}
                  {index.limiares.bairro} registros e categorias sensíveis com menos de{' '}
                  {index.limiares.categoriaSensivel} não são exibidos. Dados suprimidos não são
                  inferidos pela interface.
                </p>
              </div>
            </aside>
          </div>
        )}
      </main>

      {index && (
        <nav
          aria-label="Navegação principal"
          className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-4 border-t border-slate-200 bg-white lg:hidden"
        >
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              aria-current={urlState.aba === tab.id ? 'page' : undefined}
              className={`focus-ring min-h-12 text-sm font-medium ${
                urlState.aba === tab.id ? 'bg-sky-50 text-sky-900' : 'text-slate-700'
              }`}
              onClick={() => updateState({ aba: tab.id })}
            >
              {tab.label}
            </button>
          ))}
        </nav>
      )}
    </div>
  );
}
