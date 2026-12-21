import type { CellAggregate } from '../data/aggregation';
import type { IndexData } from '../data/types';

interface DetailPanelProps {
  cell: CellAggregate | null;
  index: IndexData;
  municipalTotal: number;
  onClose: () => void;
}

export function DetailPanel({ cell, index, municipalTotal, onClose }: DetailPanelProps) {
  if (!cell) {
    return (
      <p className="text-sm text-slate-600">
        Selecione uma célula no mapa ou na tabela equivalente para ver o detalhe.
      </p>
    );
  }
  const nomes = new Map(index.categorias.map((categoria) => [categoria.id, categoria.nome]));
  const sensiveis = new Set(
    index.categorias.filter((categoria) => categoria.sensivel).map((categoria) => categoria.id),
  );
  const participacao = municipalTotal > 0 ? ((cell.total / municipalTotal) * 100).toFixed(1) : null;

  return (
    <section
      aria-labelledby="titulo-detalhe-celula"
      className="flex flex-col gap-2 rounded-lg border border-slate-200 bg-white p-3 text-sm"
    >
      <div className="flex items-start justify-between gap-2">
        <h3 id="titulo-detalhe-celula" className="font-semibold text-slate-900">
          Detalhe da célula H3
        </h3>
        <button
          type="button"
          className="focus-ring min-h-11 rounded px-2 text-xs font-medium text-sky-700"
          onClick={onClose}
          aria-label="Fechar detalhe da célula"
        >
          Fechar
        </button>
      </div>
      <p className="font-mono text-xs text-slate-600">{cell.celulaId}</p>
      <p>
        <strong>{cell.total.toLocaleString('pt-BR')}</strong> registros publicados no período.
      </p>
      {participacao !== null && (
        <p className="text-slate-700">
          Equivale a {participacao}% do total municipal publicado para os filtros atuais.
        </p>
      )}
      <h4 className="font-semibold text-slate-800">Participação por categoria</h4>
      <ul className="flex list-disc flex-col gap-1 pl-5">
        {Object.entries(cell.categorias)
          .sort((a, b) => b[1] - a[1])
          .map(([categoriaId, total]) => (
            <li key={categoriaId}>
              {nomes.get(categoriaId) ?? categoriaId}
              {sensiveis.has(categoriaId) ? ' (sensível)' : ''}: {total.toLocaleString('pt-BR')}
            </li>
          ))}
      </ul>
      <p className="text-xs text-slate-600">
        Células com menos de {index.limiares.celula} registros e categorias sensíveis não são
        publicadas por célula; contagens suprimidas não podem ser inferidas por diferença.
      </p>
    </section>
  );
}
