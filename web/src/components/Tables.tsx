import type { BairroAggregate, CellAggregate } from '../data/aggregation';
import type { IndexData } from '../data/types';

interface CellsTableProps {
  cells: CellAggregate[];
  index: IndexData;
  selectedCellId: string | null;
  onSelectCell: (cellId: string) => void;
}

export function CellsTable({ cells, index, selectedCellId, onSelectCell }: CellsTableProps) {
  if (cells.length === 0) {
    return (
      <p className="text-sm text-slate-600">
        Nenhuma célula publicável para os filtros selecionados (limiar de privacidade:{' '}
        {index.limiares.celula} registros).
      </p>
    );
  }
  const nomes = new Map(index.categorias.map((categoria) => [categoria.id, categoria.nome]));
  return (
    <section aria-labelledby="titulo-celulas" className="flex flex-col gap-2">
      <h3 id="titulo-celulas" className="text-sm font-semibold text-slate-800">
        Tabela equivalente de células H3
      </h3>
      <p className="text-xs text-slate-600">
        Células H3 resolução 9 com {index.limiares.celula} ou mais registros publicados; nomes de
        categoria apenas para leitura.
      </p>
      <div className="max-h-72 overflow-auto rounded border border-slate-200">
        <table className="w-full border-collapse text-left text-sm">
          <caption className="sr-only">Células H3 agregadas no período</caption>
          <thead className="sticky top-0 bg-slate-50">
            <tr>
              <th scope="col" className="border-b p-2">
                Célula H3
              </th>
              <th scope="col" className="border-b p-2">
                Registros
              </th>
              <th scope="col" className="border-b p-2">
                Categorias
              </th>
              <th scope="col" className="border-b p-2">
                Detalhe
              </th>
            </tr>
          </thead>
          <tbody>
            {cells.map((cell) => {
              const categorias = Object.entries(cell.categorias)
                .map(([id, total]) => `${nomes.get(id) ?? id}: ${total}`)
                .join('; ');
              return (
                <tr
                  key={cell.celulaId}
                  className={cell.celulaId === selectedCellId ? 'bg-sky-50' : ''}
                >
                  <td className="border-b p-2 font-mono text-xs">{cell.celulaId}</td>
                  <td className="border-b p-2">{cell.total.toLocaleString('pt-BR')}</td>
                  <td className="border-b p-2 text-xs">{categorias}</td>
                  <td className="border-b p-2">
                    <button
                      type="button"
                      className="focus-ring min-h-11 rounded border border-slate-300 px-2 text-xs font-medium text-sky-800"
                      onClick={() => onSelectCell(cell.celulaId)}
                    >
                      Ver detalhe
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </section>
  );
}

interface BairrosTableProps {
  bairros: BairroAggregate[];
  index: IndexData;
}

export function BairrosTable({ bairros, index }: BairrosTableProps) {
  const nomes = new Map(index.categorias.map((categoria) => [categoria.id, categoria.nome]));
  return (
    <section aria-labelledby="titulo-bairros" className="flex flex-col gap-2">
      <div className="rounded border border-amber-200 bg-amber-50 p-3 text-sm text-amber-900">
        Ranking por nomes normalizados de bairro (cobertura do dicionário: 93,29%). Não há polígonos
        oficiais de bairros de São Carlos; o MVP não exibe mapa coroplético. Bairros sem
        correspondência no dicionário não aparecem nesta tabela.
      </div>
      {bairros.length === 0 ? (
        <p className="text-sm text-slate-600">
          Nenhum bairro com {index.limiares.bairro} ou mais registros publicados para os filtros
          selecionados.
        </p>
      ) : (
        <div className="overflow-x-auto rounded border border-slate-200">
          <table className="w-full border-collapse text-left text-sm">
            <caption className="sr-only">Ranking de bairros por registros publicados</caption>
            <thead className="bg-slate-50">
              <tr>
                <th scope="col" className="border-b p-2">
                  Bairro
                </th>
                <th scope="col" className="border-b p-2">
                  Registros
                </th>
                <th scope="col" className="border-b p-2">
                  Categorias
                </th>
              </tr>
            </thead>
            <tbody>
              {bairros.map((bairro) => (
                <tr key={bairro.bairroId}>
                  <td className="border-b p-2 font-medium">{bairro.nome}</td>
                  <td className="border-b p-2">{bairro.total.toLocaleString('pt-BR')}</td>
                  <td className="border-b p-2 text-xs">
                    {Object.entries(bairro.categorias)
                      .map(([id, total]) => `${nomes.get(id) ?? id}: ${total}`)
                      .join('; ')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="text-xs text-slate-600">
        O filtro de tipo de local não se aplica ao recorte por bairro. Use linguagem de registros,
        nunca de risco.
      </p>
    </section>
  );
}
