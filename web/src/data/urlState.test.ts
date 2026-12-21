import { describe, expect, it } from 'vitest';
import { buildShortcutRanges, parseUrlState, sanitizePeriod, serializeUrlState } from './urlState';

const COVERAGE = { inicio: '2022-01-01', fim: '2026-10-31', ultimoAno: 2026 };

describe('urlState', () => {
  it('serializa e reconstrói período e filtros', () => {
    const state = {
      inicio: '2025-12-12',
      fim: '2026-12-12',
      categoria: 'furtos',
      tipoLocal: 'via_publica',
      camada: 'calor' as const,
      aba: 'dados' as const,
    };
    const query = serializeUrlState(state);
    expect(query).toContain('inicio=2025-12-12');
    expect(parseUrlState(query)).toEqual(state);
  });

  it('ignora valores inválidos na URL', () => {
    const state = parseUrlState('?inicio=12/12/2025&fim=abc&camada=outra&aba=x');
    expect(state.inicio).toBeUndefined();
    expect(state.fim).toBeUndefined();
    expect(state.camada).toBe('hex');
    expect(state.aba).toBe('mapa');
  });

  it('ajusta período fora da cobertura com aviso', () => {
    const adjusted = sanitizePeriod('2021-01-01', '2027-01-01', COVERAGE);
    expect(adjusted.inicio).toBe('2022-01-01');
    expect(adjusted.fim).toBe('2026-10-31');
    expect(adjusted.ajustado).toBe(true);
    expect(adjusted.mensagem).toContain('ajustada');
  });

  it('aceita período 12/12/2025 a 12/12/2026 quando coberto', () => {
    const coverage = { inicio: '2022-01-01', fim: '2026-12-12' };
    const result = sanitizePeriod('2025-12-12', '2026-12-12', coverage);
    expect(result).toEqual({
      inicio: '2025-12-12',
      fim: '2026-12-12',
      ajustado: false,
      mensagem: undefined,
    });
  });

  it('gera atalhos limitados à cobertura', () => {
    const shortcuts = buildShortcutRanges(COVERAGE);
    const labels = shortcuts.map((s) => s.label);
    expect(labels).toEqual([
      '7 dias',
      '30 dias',
      '3 meses',
      '6 meses',
      '12 meses',
      'Ano atual',
      'Ano passado',
    ]);
    const current = shortcuts.find((s) => s.label === 'Ano atual');
    expect(current?.inicio).toBe('2026-01-01');
    expect(current?.fim).toBe('2026-10-31');
    const previous = shortcuts.find((s) => s.label === 'Ano passado');
    expect(previous?.inicio).toBe('2025-01-01');
    expect(previous?.fim).toBe('2025-12-31');
    for (const shortcut of shortcuts) {
      expect(shortcut.inicio >= COVERAGE.inicio).toBe(true);
      expect(shortcut.fim <= COVERAGE.fim).toBe(true);
    }
  });
});
