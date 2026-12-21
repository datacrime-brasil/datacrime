import { parseDate } from '@internationalized/date';
import {
  Button,
  CalendarCell,
  CalendarGrid,
  CalendarGridBody,
  CalendarGridHeader,
  CalendarHeaderCell,
  DateInput,
  DateRangePicker,
  DateSegment,
  Dialog,
  Group,
  Label,
  Popover,
  RangeCalendar,
} from 'react-aria-components';
import { formatBrPeriod } from '../data/dates';
import { buildShortcutRanges, type ShortcutRange } from '../data/urlState';

interface PeriodSelectorProps {
  inicio: string;
  fim: string;
  minIso: string;
  maxIso: string;
  ultimoAno?: number;
  onChange: (inicio: string, fim: string) => void;
}

export function PeriodSelector({
  inicio,
  fim,
  minIso,
  maxIso,
  ultimoAno,
  onChange,
}: PeriodSelectorProps) {
  const startDate = parseDate(inicio);
  const endDate = parseDate(fim);
  const shortcuts: ShortcutRange[] = buildShortcutRanges({
    inicio: minIso,
    fim: maxIso,
    ultimoAno,
  });

  return (
    <div className="flex flex-col gap-2">
      <DateRangePicker
        aria-label="Selecionar período"
        value={{ start: startDate, end: endDate }}
        minValue={parseDate(minIso)}
        maxValue={parseDate(maxIso)}
        onChange={(range) => {
          if (!range?.start || !range?.end) return;
          onChange(range.start.toString(), range.end.toString());
        }}
      >
        <Label className="text-sm font-semibold text-slate-800">Período</Label>
        <Group className="focus-ring flex min-h-11 flex-wrap items-center gap-1 rounded-md border border-slate-300 bg-white px-2 py-1">
          <DateInput slot="start" className="flex items-center gap-0.5">
            {(segment) => (
              <DateSegment
                segment={segment}
                className="rounded px-0.5 text-sm outline-none focus:bg-sky-100"
              />
            )}
          </DateInput>
          <span className="px-1 text-sm text-slate-600" aria-hidden="true">
            até
          </span>
          <DateInput slot="end" className="flex items-center gap-0.5">
            {(segment) => (
              <DateSegment
                segment={segment}
                className="rounded px-0.5 text-sm outline-none focus:bg-sky-100"
              />
            )}
          </DateInput>
          <Button
            className="touch-target focus-ring ml-auto rounded px-2 text-sm font-medium text-sky-700"
            aria-label="Abrir calendário"
          >
            Calendário
          </Button>
        </Group>
        <Popover className="z-50 rounded-lg border border-slate-200 bg-white p-2 shadow-xl">
          <Dialog aria-label="Escolher intervalo de datas" className="focus:outline-none">
            <RangeCalendar className="text-sm" visibleDuration={{ months: 1 }}>
              <header className="mb-2 flex items-center justify-between gap-2">
                <Button
                  slot="previous"
                  className="touch-target focus-ring rounded border border-slate-200"
                  aria-label="Mês anterior"
                >
                  ‹
                </Button>
                <span className="font-medium">
                  {startDate.month}/{startDate.year} – {endDate.month}/{endDate.year}
                </span>
                <Button
                  slot="next"
                  className="touch-target focus-ring rounded border border-slate-200"
                  aria-label="Próximo mês"
                >
                  ›
                </Button>
              </header>
              <CalendarGrid className="border-collapse">
                <CalendarGridHeader>
                  {(day) => (
                    <CalendarHeaderCell className="p-1 text-xs font-semibold text-slate-600">
                      {day}
                    </CalendarHeaderCell>
                  )}
                </CalendarGridHeader>
                <CalendarGridBody>
                  {(date) => (
                    <CalendarCell
                      date={date}
                      className={({ isSelected, isOutsideMonth }) =>
                        `flex h-9 w-9 items-center justify-center rounded text-sm ${
                          isSelected ? 'bg-sky-700 text-white' : 'hover:bg-sky-50'
                        } ${isOutsideMonth ? 'opacity-40' : ''}`
                      }
                    />
                  )}
                </CalendarGridBody>
              </CalendarGrid>
            </RangeCalendar>
          </Dialog>
        </Popover>
      </DateRangePicker>

      <p className="text-xs text-slate-600" aria-live="polite">
        Selecionado: {formatBrPeriod(inicio, fim)}
      </p>

      <div className="flex flex-wrap gap-1" role="group" aria-label="Atalhos de período">
        {shortcuts.map((shortcut) => (
          <button
            key={shortcut.label}
            type="button"
            className="focus-ring min-h-11 rounded-full border border-slate-300 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-100"
            onClick={() => onChange(shortcut.inicio, shortcut.fim)}
          >
            {shortcut.label}
          </button>
        ))}
      </div>
    </div>
  );
}
