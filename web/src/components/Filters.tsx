import type { Camada } from '../data/urlState';

interface FiltersProps {
  categorias: { id: string; nome: string }[];
  tiposLocal: { id: string; nome: string }[];
  categoria: string;
  tipoLocal: string;
  camada: Camada;
  onCategoriaChange: (value: string) => void;
  onTipoLocalChange: (value: string) => void;
  onCamadaChange: (value: Camada) => void;
}

export function Filters({
  categorias,
  tiposLocal,
  categoria,
  tipoLocal,
  camada,
  onCategoriaChange,
  onTipoLocalChange,
  onCamadaChange,
}: FiltersProps) {
  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-col gap-1">
        <label htmlFor="filtro-categoria" className="text-sm font-semibold text-slate-800">
          Categoria
        </label>
        <select
          id="filtro-categoria"
          className="focus-ring min-h-11 rounded-md border border-slate-300 bg-white px-2 text-sm"
          value={categoria}
          onChange={(event) => onCategoriaChange(event.target.value)}
        >
          <option value="">Todas as categorias</option>
          {categorias.map((item) => (
            <option key={item.id} value={item.id}>
              {item.nome}
            </option>
          ))}
        </select>
      </div>

      <div className="flex flex-col gap-1">
        <label htmlFor="filtro-tipo" className="text-sm font-semibold text-slate-800">
          Tipo de local
        </label>
        <select
          id="filtro-tipo"
          className="focus-ring min-h-11 rounded-md border border-slate-300 bg-white px-2 text-sm"
          value={tipoLocal}
          onChange={(event) => onTipoLocalChange(event.target.value)}
        >
          <option value="">Todos os tipos de local</option>
          {tiposLocal.map((item) => (
            <option key={item.id} value={item.id}>
              {item.nome}
            </option>
          ))}
        </select>
      </div>

      <fieldset className="flex flex-col gap-1">
        <legend className="text-sm font-semibold text-slate-800">Camada do mapa</legend>
        <div className="grid grid-cols-2 gap-2">
          <button
            type="button"
            aria-pressed={camada === 'hex'}
            className={`focus-ring min-h-11 rounded-md border px-2 text-sm font-medium ${
              camada === 'hex'
                ? 'border-sky-700 bg-sky-50 text-sky-900'
                : 'border-slate-300 bg-white text-slate-700'
            }`}
            onClick={() => onCamadaChange('hex')}
          >
            Hexágonos H3
          </button>
          <button
            type="button"
            aria-pressed={camada === 'calor'}
            className={`focus-ring min-h-11 rounded-md border px-2 text-sm font-medium ${
              camada === 'calor'
                ? 'border-sky-700 bg-sky-50 text-sky-900'
                : 'border-slate-300 bg-white text-slate-700'
            }`}
            onClick={() => onCamadaChange('calor')}
          >
            Mapa de calor
          </button>
        </div>
      </fieldset>
    </div>
  );
}
