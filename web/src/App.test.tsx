import { render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import App from './App';

const INDEX = {
  versao: 1,
  dataExtracao: '2026-12-16',
  diaZero: '2022-01-01',
  municipio: { ibge: '3548906', nome: 'São Carlos' },
  fonte: { nome: 'SSP-SP', urlTemplate: 'x' },
  cobertura: {
    inicio: '2026-01-01',
    fim: '2026-10-31',
    ultimoDiaDisponivel: '2026-10-31',
    anos: ['2026'],
    preliminar: true,
    ultimoAno: 2026,
  },
  anos: {
    '2026': {
      arquivo: '2026.json',
      inicio: '2026-01-01',
      fim: '2026-10-31',
      completo: false,
      preliminar: true,
    },
  },
  politicaPrivacidadeVersao: 2,
  limiares: { celula: 4, bairro: 4, categoriaSensivel: 10 },
  categorias: [{ id: 'furtos', nome: 'Furtos', sensivel: false }],
  tiposLocal: [{ id: 'via_publica', nome: 'Via Pública' }],
  bairros: [{ id: 'centro', nome: 'Centro' }],
};

const YEAR = {
  versao: 1,
  ano: 2026,
  cobertura: { inicio: '2026-01-01', fim: '2026-10-31', completo: false, preliminar: true },
  totaisMunicipio: [[0, 'furtos', 4]],
  celulas: [],
  bairros: [],
  recortesAmplos: [],
};

function mockFetch() {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.endsWith('indice.json')) {
      return new Response(JSON.stringify(INDEX), { status: 200 });
    }
    if (url.endsWith('2026.json')) {
      return new Response(JSON.stringify(YEAR), { status: 200 });
    }
    return new Response('{}', { status: 404 });
  }) as unknown as typeof fetch;
}

describe('App', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    window.history.replaceState({}, '', '/');
  });

  it('mostra mensagem de baixo volume quando não há células publicáveis', async () => {
    vi.stubGlobal('fetch', mockFetch());
    render(<App />);
    expect(
      await screen.findByText(/Poucos registros neste período para exibir o mapa/, {
        exact: false,
      }),
    ).toBeInTheDocument();
  });

  it('exibe metadados de cobertura e aviso preliminar', async () => {
    vi.stubGlobal('fetch', mockFetch());
    render(<App />);
    await waitFor(() => {
      expect(screen.getByText('DataCrime — São Carlos')).toBeInTheDocument();
    });
    expect(screen.getAllByText(/Última extração: 2026-12-16/).length).toBeGreaterThan(0);
    expect(screen.getByText(/Dados preliminares/)).toBeInTheDocument();
  });
});
