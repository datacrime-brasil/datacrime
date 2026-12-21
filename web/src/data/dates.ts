const MS_DAY = 86_400_000;
const ISO_DATE_RE = /^\d{4}-\d{2}-\d{2}$/;

export function isIsoDate(value: string): boolean {
  if (!ISO_DATE_RE.test(value)) return false;
  const [y, m, d] = value.split('-').map(Number);
  const date = new Date(Date.UTC(y, m - 1, d));
  return date.getUTCFullYear() === y && date.getUTCMonth() === m - 1 && date.getUTCDate() === d;
}

export function dateToUtcMs(iso: string): number {
  const [y, m, d] = iso.split('-').map(Number);
  return Date.UTC(y, m - 1, d);
}

export function isoFromUtcMs(ms: number): string {
  return new Date(ms).toISOString().slice(0, 10);
}

export function addDays(iso: string, days: number): string {
  return isoFromUtcMs(dateToUtcMs(iso) + days * MS_DAY);
}

export function addMonths(iso: string, months: number): string {
  const [y, m, d] = iso.split('-').map(Number);
  const targetFirst = new Date(Date.UTC(y, m - 1 + months, 1));
  const lastDay = new Date(
    Date.UTC(targetFirst.getUTCFullYear(), targetFirst.getUTCMonth() + 1, 0),
  ).getUTCDate();
  const day = Math.min(d, lastDay);
  return isoFromUtcMs(Date.UTC(targetFirst.getUTCFullYear(), targetFirst.getUTCMonth(), day));
}

export function diffDays(startIso: string, endIso: string): number {
  return Math.round((dateToUtcMs(endIso) - dateToUtcMs(startIso)) / MS_DAY);
}

export function daysInclusive(startIso: string, endIso: string): number {
  if (endIso < startIso) return 0;
  return diffDays(startIso, endIso) + 1;
}

export function dayIndexOfIso(iso: string, diaZero: string): number {
  return diffDays(diaZero, iso);
}

export function isoFromDayIndex(index: number, diaZero: string): string {
  return addDays(diaZero, index);
}

export function formatBrDate(iso: string): string {
  const [y, m, d] = iso.split('-');
  return `${d}/${m}/${y}`;
}

export function formatBrPeriod(startIso: string, endIso: string): string {
  return `${formatBrDate(startIso)} a ${formatBrDate(endIso)}`;
}

export function weekStartIso(iso: string): string {
  const date = new Date(dateToUtcMs(iso));
  const day = date.getUTCDay(); // 0 = domingo
  const offset = (day + 6) % 7; // segunda = 0
  return addDays(iso, -offset);
}

export function monthKey(iso: string): string {
  return iso.slice(0, 7);
}

export function formatMonthKey(key: string): string {
  const [y, m] = key.split('-');
  return `${m}/${y}`;
}
