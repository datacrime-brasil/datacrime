import { describe, expect, it } from 'vitest';
import {
  aggregateBairros,
  aggregateCells,
  aggregateMunicipalTotals,
  aggregateSeries,
  chooseGranularity,
  yearsNeeded,
} from './aggregation';
import type { IndexData, YearData } from './types';

const DIA_ZERO = '2022-01-01';
const day = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number);
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(2022, 0, 1)) / 86_400_000);
};

function makeIndex(): IndexData {
  return {
    versao: 1,
    dataExtracao: '2026-12-16',
    diaZero: DIA_ZERO,
    municipio: { ibge: '3548906', nome: 'São Carlos' },
    fonte: { nome: 'SSP-SP', urlTemplate: 'x' },
    cobertura: {
      inicio: '2022-01-01',
      fim: '2026-12-12',
      ultimoDiaDisponivel: '2026-12-12',
      anos: ['2022', '2025', '2026'],
      preliminar: true,
      ultimoAno: 2026,
    },
    anos: {
      '2022': {
        arquivo: '2022.json',
        inicio: '2022-01-01',
        fim: '2022-12-31',
        completo: true,
        preliminar: false,
      },
      '2025': {
        arquivo: '2025.json',
        inicio: '2025-01-01',
        fim: '2025-12-31',
        completo: true,
        preliminar: false,
      },
      '2026': {
        arquivo: '2026.json',
        inicio: '2026-01-01',
        fim: '2026-12-12',
        completo: false,
        preliminar: true,
      },
    },
    politicaPrivacidadeVersao: 2,
    limiares: { celula: 4, bairro: 4, categoriaSensivel: 10 },
    categorias: [
      { id: 'furtos', nome: 'Furtos', sensivel: false },
      { id: 'roubos', nome: 'Roubos', sensivel: false },
      { id: 'homicidios', nome: 'Homicídios', sensivel: true },
      { id: 'nao_classificado', nome: 'Não classificado', sensivel: true },
    ],
    tiposLocal: [
      { id: 'via_publica', nome: 'Via Pública' },
      { id: 'residencia', nome: 'Residência' },
    ],
    bairros: [
      { id: 'centro', nome: 'Centro' },
      { id: 'jardim_macarengo', nome: 'Jardim Macarengo' },
    ],
  };
}

const YEAR_2025: YearData = {
  versao: 1,
  ano: 2025,
  cobertura: { inicio: '2025-01-01', fim: '2025-12-31', completo: true, preliminar: false },
  totaisMunicipio: [
    [day('2025-12-12'), 'furtos', 5],
    [day('2025-12-13'), 'roubos', 3],
    [day('2025-12-13'), 'homicidios', 10],
    // entrada fora do limiar sensível (defensiva) não deve ser usada
    [day('2025-12-13'), 'nao_classificado', 2],
    // total zero não deve ser usado
    [day('2025-12-14'), 'furtos', 0],
  ],
  celulas: [
    [day('2025-12-12'), 'cellA', 'furtos', 'via_publica', 5],
    [day('2025-12-12'), 'cellB', 'roubos', 'residencia', 4],
    [day('2025-12-12'), 'cellC', 'homicidios', 'via_publica', 10],
    [day('2025-12-13'), 'cellA', 'furtos', 'via_publica', 6],
  ],
  bairros: [
    [day('2025-12-12'), 'centro', 'furtos', 5],
    [day('2025-12-12'), 'jardim_macarengo', 'furtos', 4],
    [day('2025-12-12'), 'nao_classificado', 'furtos', 20],
  ],
  recortesAmplos: [['2025-12', 'homicidios', 10]],
};

const YEAR_2026: YearData = {
  versao: 1,
  ano: 2026,
  cobertura: { inicio: '2026-01-01', fim: '2026-12-12', completo: false, preliminar: true },
  totaisMunicipio: [
    [day('2026-12-12'), 'furtos', 7],
    [day('2026-02-01'), 'roubos', 2],
  ],
  celulas: [[day('2026-12-12'), 'cellA', 'furtos', 'via_publica', 7]],
  bairros: [[day('2026-12-12'), 'centro', 'furtos', 7]],
  recortesAmplos: [],
};

const INDEX = makeIndex();

describe('yearsNeeded', () => {
  it('carrega apenas os anos que intersectam o período', () => {
    expect(yearsNeeded('2025-12-12', '2026-12-12', INDEX)).toEqual(['2025', '2026']);
    expect(yearsNeeded('2022-01-01', '2022-12-31', INDEX)).toEqual(['2022']);
    expect(yearsNeeded('2023-01-01', '2024-12-31', INDEX)).toEqual([]);
  });
});

describe('filtro inclusivo e agregação', () => {
  it('inclui início e fim e exclui vizinhos (12/12/2025 a 12/12/2026)', () => {
    const totals = aggregateMunicipalTotals([YEAR_2025, YEAR_2026], INDEX, {
      inicio: '2025-12-12',
      fim: '2026-12-12',
    });
    expect(totals).toEqual([
      { categoriaId: 'furtos', nome: 'Furtos', sensivel: false, total: 12 },
      { categoriaId: 'homicidios', nome: 'Homicídios', sensivel: true, total: 10 },
      { categoriaId: 'roubos', nome: 'Roubos', sensivel: false, total: 5 },
    ]);
  });

  it('exclui entradas sensíveis abaixo do limiar e totais zero/negativos', () => {
    const totals = aggregateMunicipalTotals([YEAR_2025], INDEX, {
      inicio: '2025-12-13',
      fim: '2025-12-14',
    });
    expect(totals.map((t) => t.categoriaId)).toEqual(['homicidios', 'roubos']);
    expect(totals.find((t) => t.categoriaId === 'nao_classificado')).toBeUndefined();
  });

  it('aplica filtro de categoria', () => {
    const totals = aggregateMunicipalTotals([YEAR_2025, YEAR_2026], INDEX, {
      inicio: '2025-12-12',
      fim: '2026-12-12',
      categoria: 'furtos',
    });
    expect(totals).toHaveLength(1);
    expect(totals[0].total).toBe(12);
  });

  it('agrega células com limiar e nunca inclui categoria sensível', () => {
    const cells = aggregateCells([YEAR_2025], INDEX, {
      inicio: '2025-12-12',
      fim: '2025-12-13',
    });
    expect(cells).toHaveLength(2);
    expect(cells[0]).toMatchObject({
      celulaId: 'cellA',
      total: 11,
      categorias: { furtos: 11 },
    });
    expect(cells[1]).toMatchObject({
      celulaId: 'cellB',
      total: 4,
      categorias: { roubos: 4 },
    });
    expect(cells.some((c) => c.celulaId === 'cellC')).toBe(false);
  });

  it('aplica filtros de categoria e tipo de local em células', () => {
    const cells = aggregateCells([YEAR_2025], INDEX, {
      inicio: '2025-12-12',
      fim: '2025-12-12',
      tipoLocal: 'residencia',
    });
    expect(cells).toHaveLength(1);
    expect(cells[0].celulaId).toBe('cellB');
    const onlyFurtos = aggregateCells([YEAR_2025], INDEX, {
      inicio: '2025-12-12',
      fim: '2025-12-12',
      categoria: 'furtos',
      tipoLocal: 'via_publica',
    });
    expect(onlyFurtos).toHaveLength(1);
    expect(onlyFurtos[0].celulaId).toBe('cellA');
  });

  it('agrega bairros excluindo fallback e abaixo do limiar', () => {
    const bairros = aggregateBairros([YEAR_2025], INDEX, {
      inicio: '2025-12-12',
      fim: '2025-12-12',
    });
    expect(bairros).toEqual([
      { bairroId: 'centro', nome: 'Centro', total: 5, categorias: { furtos: 5 } },
      {
        bairroId: 'jardim_macarengo',
        nome: 'Jardim Macarengo',
        total: 4,
        categorias: { furtos: 4 },
      },
    ]);
    expect(bairros.some((b) => b.bairroId === 'nao_classificado')).toBe(false);
  });

  it('mantém limiar 4: totais 3 são omitidos em células e bairros', () => {
    const year: YearData = {
      ...YEAR_2026,
      totaisMunicipio: [[day('2026-12-12'), 'furtos', 3]],
      celulas: [
        [day('2026-12-12'), 'cell3', 'furtos', 'via_publica', 3],
        [day('2026-12-12'), 'cell4', 'furtos', 'via_publica', 4],
      ],
      bairros: [
        [day('2026-12-12'), 'centro', 'furtos', 3],
        [day('2026-12-12'), 'jardim_macarengo', 'furtos', 4],
      ],
    };
    const cells = aggregateCells([year], INDEX, {
      inicio: '2026-12-12',
      fim: '2026-12-12',
    });
    expect(cells.map((c) => c.celulaId)).toEqual(['cell4']);
    const bairros = aggregateBairros([year], INDEX, {
      inicio: '2026-12-12',
      fim: '2026-12-12',
    });
    expect(bairros.map((b) => b.bairroId)).toEqual(['jardim_macarengo']);
  });
});

describe('série temporal adaptativa', () => {
  it('escolhe granularidade por duração', () => {
    expect(chooseGranularity(7)).toBe('dia');
    expect(chooseGranularity(30)).toBe('dia');
    expect(chooseGranularity(90)).toBe('semana');
    expect(chooseGranularity(365)).toBe('mes');
  });

  it('série diária não preenche dias sem dados com zero', () => {
    const { granularity, points } = aggregateSeries([YEAR_2025], INDEX, {
      inicio: '2025-12-12',
      fim: '2025-12-20',
    });
    expect(granularity).toBe('dia');
    expect(points.map((p) => p.key)).toEqual(['2025-12-12', '2025-12-13']);
    expect(points.map((p) => p.total)).toEqual([5, 13]);
  });

  it('série mensal soma períodos longos', () => {
    const { granularity, points } = aggregateSeries([YEAR_2025, YEAR_2026], INDEX, {
      inicio: '2025-12-12',
      fim: '2026-12-12',
    });
    expect(granularity).toBe('mes');
    expect(points).toEqual([
      { key: '2025-12', label: '12/2025', total: 18 },
      { key: '2026-02', label: '02/2026', total: 2 },
      { key: '2026-12', label: '12/2026', total: 7 },
    ]);
  });
});
