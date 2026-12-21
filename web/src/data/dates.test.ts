import { describe, expect, it } from 'vitest';
import {
  addDays,
  addMonths,
  dayIndexOfIso,
  daysInclusive,
  formatBrDate,
  formatBrPeriod,
  isIsoDate,
  isoFromDayIndex,
  weekStartIso,
} from './dates';

describe('dates', () => {
  it('valida datas ISO', () => {
    expect(isIsoDate('2026-02-28')).toBe(true);
    expect(isIsoDate('2026-02-30')).toBe(false);
    expect(isIsoDate('12/12/2025')).toBe(false);
  });

  it('calcula intervalo inclusivo e virada de ano', () => {
    expect(daysInclusive('2025-12-12', '2026-12-12')).toBe(366);
    expect(daysInclusive('2024-02-28', '2024-03-01')).toBe(3); // ano bissexto
    expect(daysInclusive('2026-01-02', '2026-01-01')).toBe(0);
  });

  it('converte diaDoAno com época fixa', () => {
    expect(dayIndexOfIso('2022-01-01', '2022-01-01')).toBe(0);
    expect(dayIndexOfIso('2022-01-10', '2022-01-01')).toBe(9);
    expect(isoFromDayIndex(9, '2022-01-01')).toBe('2022-01-10');
  });

  it('soma meses respeitando fim de mês', () => {
    expect(addMonths('2026-03-31', -1)).toBe('2026-02-28');
    expect(addMonths('2024-03-31', -1)).toBe('2024-02-29');
    expect(addDays('2025-12-31', 1)).toBe('2026-01-01');
  });

  it('encontra segunda-feira da semana', () => {
    expect(weekStartIso('2026-12-21')).toBe('2026-12-21'); // segunda
    expect(weekStartIso('2026-12-27')).toBe('2026-12-21'); // domingo
    expect(weekStartIso('2026-01-01')).toBe('2025-12-29');
  });

  it('formata datas em pt-BR', () => {
    expect(formatBrDate('2025-12-12')).toBe('12/12/2025');
    expect(formatBrPeriod('2025-12-12', '2026-12-12')).toBe('12/12/2025 a 12/12/2026');
  });
});
