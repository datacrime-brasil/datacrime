import type { CategoryTotal, SeriesPoint } from '../data/aggregation';

interface CategoryBarsProps {
  items: CategoryTotal[];
  title?: string;
}

export function CategoryBars({ items, title = 'Distribuição por categoria' }: CategoryBarsProps) {
  const max = Math.max(...items.map((item) => item.total), 1);
  return (
    <section aria-labelledby="titulo-distribuicao" className="flex flex-col gap-2">
      <h3 id="titulo-distribuicao" className="text-sm font-semibold text-slate-800">
        {title}
      </h3>
      {items.length === 0 ? (
        <p className="text-sm text-slate-600">
          Nenhum registro publicado para os filtros selecionados.
        </p>
      ) : (
        <>
          <ul className="flex flex-col gap-2" aria-label="Distribuição por categoria">
            {items.map((item) => (
              <li key={item.categoriaId} className="text-sm">
                <div className="flex justify-between gap-2">
                  <span>
                    {item.nome}
                    {item.sensivel ? ' (sensível)' : ''}
                  </span>
                  <strong>{item.total.toLocaleString('pt-BR')}</strong>
                </div>
                <div className="mt-1 h-2 rounded bg-slate-100" aria-hidden="true">
                  <div
                    className="h-2 rounded bg-sky-700"
                    style={{ width: `${Math.max(2, (item.total / max) * 100)}%` }}
                  />
                </div>
              </li>
            ))}
          </ul>
          <details className="text-sm">
            <summary className="focus-ring cursor-pointer py-1 text-sky-700">
              Ver tabela de distribuição
            </summary>
            <div className="overflow-x-auto">
              <table className="mt-1 w-full border-collapse text-left text-sm">
                <caption className="sr-only">Distribuição por categoria</caption>
                <thead>
                  <tr>
                    <th scope="col" className="border-b p-1">
                      Categoria
                    </th>
                    <th scope="col" className="border-b p-1">
                      Registros
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {items.map((item) => (
                    <tr key={item.categoriaId}>
                      <td className="border-b p-1">{item.nome}</td>
                      <td className="border-b p-1">{item.total.toLocaleString('pt-BR')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </section>
  );
}

interface TimeSeriesChartProps {
  points: SeriesPoint[];
  granularity: 'dia' | 'semana' | 'mes';
}

export function TimeSeriesChart({ points, granularity }: TimeSeriesChartProps) {
  const width = 640;
  const height = 220;
  const padding = 32;
  const max = Math.max(...points.map((point) => point.total), 1);
  const barWidth = points.length ? Math.max(4, (width - padding * 2) / points.length - 2) : 0;
  const granularityLabel =
    granularity === 'dia' ? 'por dia' : granularity === 'semana' ? 'por semana' : 'por mês';

  return (
    <section aria-labelledby="titulo-serie" className="flex flex-col gap-2">
      <h3 id="titulo-serie" className="text-sm font-semibold text-slate-800">
        Série temporal ({granularityLabel})
      </h3>
      {points.length === 0 ? (
        <p className="text-sm text-slate-600">Sem dados publicados no período selecionado.</p>
      ) : (
        <>
          <figure>
            <svg
              viewBox={`0 0 ${width} ${height}`}
              role="img"
              aria-label={`Série temporal de registros ${granularityLabel}, ${points.length} pontos`}
              className="h-auto w-full max-w-full rounded border border-slate-200 bg-white"
            >
              <line
                x1={padding}
                y1={height - padding}
                x2={width - padding}
                y2={height - padding}
                stroke="#94a3b8"
              />
              {points.map((point, index) => {
                const barHeight = (point.total / max) * (height - padding * 2);
                const x = padding + index * ((width - padding * 2) / points.length);
                const y = height - padding - barHeight;
                return (
                  <rect
                    key={point.key}
                    x={x}
                    y={y}
                    width={barWidth}
                    height={Math.max(barHeight, 1)}
                    fill="#0369a1"
                    rx={2}
                  >
                    <title>{`${point.label}: ${point.total} registros`}</title>
                  </rect>
                );
              })}
              <text x={padding} y={height - 8} fontSize="11" fill="#475569">
                {points[0]?.label}
              </text>
              <text
                x={width - padding}
                y={height - 8}
                fontSize="11"
                fill="#475569"
                textAnchor="end"
              >
                {points[points.length - 1]?.label}
              </text>
              <text x={padding} y={16} fontSize="11" fill="#475569">
                máx: {max}
              </text>
            </svg>
            <figcaption className="sr-only">
              Registros publicados no período, agrupados {granularityLabel}. Dias sem dados não são
              preenchidos com zero.
            </figcaption>
          </figure>
          <details className="text-sm">
            <summary className="focus-ring cursor-pointer py-1 text-sky-700">
              Ver tabela da série temporal
            </summary>
            <div className="max-h-60 overflow-auto">
              <table className="mt-1 w-full border-collapse text-left text-sm">
                <caption className="sr-only">Série temporal de registros</caption>
                <thead>
                  <tr>
                    <th scope="col" className="border-b p-1">
                      Período
                    </th>
                    <th scope="col" className="border-b p-1">
                      Registros
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {points.map((point) => (
                    <tr key={point.key}>
                      <td className="border-b p-1">{point.label}</td>
                      <td className="border-b p-1">{point.total.toLocaleString('pt-BR')}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
    </section>
  );
}
