import { cellToBoundary, cellToLatLng } from 'h3-js';
import {
  AttributionControl,
  Map as MapLibreMap,
  NavigationControl,
  setWorkerUrl,
} from 'maplibre-gl';
import type { GeoJSONSource, MapMouseEvent } from 'maplibre-gl';
import maplibreWorkerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url';
import { useEffect, useMemo, useRef, useState } from 'react';
import type { CellAggregate } from '../data/aggregation';
import type { Camada } from '../data/urlState';
import 'maplibre-gl/dist/maplibre-gl.css';

interface MapViewProps {
  cells: CellAggregate[];
  camada: Camada;
  selectedCellId: string | null;
  onSelectCell: (cellId: string) => void;
}

const HEX_COLORS = ['#e0f2fe', '#7dd3fc', '#38bdf8', '#0284c7', '#075985'];

function cellsToGeoJson(cells: CellAggregate[]) {
  return {
    type: 'FeatureCollection' as const,
    features: cells.map((cell) => {
      const boundary = cellToBoundary(cell.celulaId).map(([lat, lng]) => [lng, lat]);
      const ring = [...boundary, boundary[0]];
      return {
        type: 'Feature' as const,
        properties: { cellId: cell.celulaId, total: cell.total },
        geometry: { type: 'Polygon' as const, coordinates: [ring] },
      };
    }),
  };
}

function centersToGeoJson(cells: CellAggregate[]) {
  return {
    type: 'FeatureCollection' as const,
    features: cells.map((cell) => {
      const [lat, lng] = cellToLatLng(cell.celulaId);
      return {
        type: 'Feature' as const,
        properties: { cellId: cell.celulaId, total: cell.total },
        geometry: { type: 'Point' as const, coordinates: [lng, lat] },
      };
    }),
  };
}

export function MapView({ cells, camada, selectedCellId, onSelectCell }: MapViewProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<MapLibreMap | null>(null);
  const [mapReady, setMapReady] = useState(false);
  const [mapError, setMapError] = useState<string | null>(null);

  const cellsGeoJson = useMemo(() => cellsToGeoJson(cells), [cells]);
  const centersGeoJson = useMemo(() => centersToGeoJson(cells), [cells]);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    try {
      setWorkerUrl(maplibreWorkerUrl);
      const map = new MapLibreMap({
        container: containerRef.current,
        style: 'https://tiles.openfreemap.org/styles/liberty',
        center: [-47.8908, -22.0174],
        zoom: 11.5,
        attributionControl: false,
      });
      map.addControl(new NavigationControl({ showCompass: false }), 'top-right');
      map.addControl(
        new AttributionControl({
          compact: true,
          customAttribution: 'Registros: SSP-SP • Base: OpenFreeMap/OpenStreetMap',
        }),
        'bottom-right',
      );
      map.on('load', () => setMapReady(true));
      map.on('error', () => {
        setMapError('Não foi possível carregar o mapa-base. Use a tabela equivalente abaixo.');
      });
      mapRef.current = map;
    } catch {
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setMapError('Mapa indisponível neste dispositivo. Use a tabela equivalente abaixo.');
    }
    return () => {
      mapRef.current?.remove();
      mapRef.current = null;
      setMapReady(false);
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;

    for (const layerId of ['hex-fill', 'hex-line', 'heat']) {
      if (map.getLayer(layerId)) map.removeLayer(layerId);
    }
    if (map.getSource('cells')) {
      (map.getSource('cells') as GeoJSONSource).setData(cellsGeoJson);
    } else {
      map.addSource('cells', { type: 'geojson', data: cellsGeoJson });
    }
    if (map.getSource('cell-centers')) {
      (map.getSource('cell-centers') as GeoJSONSource).setData(centersGeoJson);
    } else {
      map.addSource('cell-centers', { type: 'geojson', data: centersGeoJson });
    }

    if (camada === 'hex') {
      map.addLayer({
        id: 'hex-fill',
        type: 'fill',
        source: 'cells',
        paint: {
          'fill-color': [
            'step',
            ['get', 'total'],
            HEX_COLORS[0],
            10,
            HEX_COLORS[1],
            25,
            HEX_COLORS[2],
            50,
            HEX_COLORS[3],
            100,
            HEX_COLORS[4],
          ],
          'fill-opacity': 0.78,
        },
      });
      map.addLayer({
        id: 'hex-line',
        type: 'line',
        source: 'cells',
        paint: { 'line-color': '#0f172a', 'line-width': 0.6, 'line-opacity': 0.55 },
      });
    } else {
      map.addLayer({
        id: 'heat',
        type: 'heatmap',
        source: 'cell-centers',
        paint: {
          'heatmap-weight': ['interpolate', ['linear'], ['get', 'total'], 5, 0.2, 100, 1],
          'heatmap-intensity': 0.8,
          'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 10, 18, 15, 34],
          'heatmap-opacity': 0.78,
          'heatmap-color': [
            'interpolate',
            ['linear'],
            ['heatmap-density'],
            0,
            'rgba(68,1,84,0)',
            0.2,
            '#3b528b',
            0.4,
            '#21918c',
            0.65,
            '#5ec962',
            0.9,
            '#fde725',
          ],
        },
      });
    }

    const activeLayer = camada === 'hex' ? 'hex-fill' : 'heat';
    const handleClick = (event: MapMouseEvent) => {
      const features = map.queryRenderedFeatures(event.point, { layers: [activeLayer] });
      const cellId = features[0]?.properties?.cellId as string | undefined;
      if (cellId) onSelectCell(cellId);
    };
    const handleMove = (event: MapMouseEvent) => {
      const features = map.queryRenderedFeatures(event.point, { layers: [activeLayer] });
      map.getCanvas().style.cursor = features.length ? 'pointer' : '';
    };
    map.on('click', handleClick);
    map.on('mousemove', handleMove);

    if (selectedCellId && map.getSource('cells')) {
      map.setPaintProperty('hex-line', 'line-color', [
        'case',
        ['==', ['get', 'cellId'], selectedCellId],
        '#f59e0b',
        '#0f172a',
      ]);
      map.setPaintProperty('hex-line', 'line-width', [
        'case',
        ['==', ['get', 'cellId'], selectedCellId],
        2,
        0.6,
      ]);
    }
    return () => {
      map.off('click', handleClick);
      map.off('mousemove', handleMove);
    };
  }, [cellsGeoJson, centersGeoJson, camada, mapReady, onSelectCell, selectedCellId]);

  return (
    <div className="relative h-full min-h-[320px] w-full overflow-hidden rounded-lg border border-slate-200 bg-slate-100">
      <div
        ref={containerRef}
        className="h-full min-h-[320px] w-full"
        role="region"
        aria-label="Mapa de registros por área em São Carlos"
      />
      {mapError && (
        <p
          role="status"
          className="absolute left-2 right-2 top-2 rounded bg-amber-50 p-2 text-sm text-amber-900 shadow"
        >
          {mapError}
        </p>
      )}
      <div className="pointer-events-none absolute bottom-2 left-2 rounded bg-white/95 p-2 text-xs text-slate-800 shadow">
        <p className="font-semibold">
          {camada === 'hex'
            ? 'Hexágonos H3 — registros por área'
            : 'Mapa de calor — registros por área'}
        </p>
        <div className="mt-1 flex items-center gap-2">
          <span className="map-legend-swatch" style={{ backgroundColor: HEX_COLORS[0] }} />
          <span>5–9</span>
          {camada === 'hex' && (
            <>
              <span className="map-legend-swatch" style={{ backgroundColor: HEX_COLORS[2] }} />
              <span>25+</span>
              <span className="map-legend-swatch" style={{ backgroundColor: HEX_COLORS[4] }} />
              <span>100+</span>
            </>
          )}
          {camada === 'calor' && <span>mais registros = cor mais intensa</span>}
        </div>
        <p className="mt-1 text-[11px] text-slate-600">Nunca representa risco real.</p>
      </div>
    </div>
  );
}
