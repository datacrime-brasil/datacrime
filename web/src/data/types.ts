export interface Category {
  id: string;
  nome: string;
  sensivel: boolean;
}

export interface TipoLocal {
  id: string;
  nome: string;
}

export interface Bairro {
  id: string;
  nome: string;
}

export interface Limiares {
  celula: number;
  bairro: number;
  categoriaSensivel: number;
}

export interface YearCoverage {
  inicio: string;
  fim: string;
  completo: boolean;
  preliminar: boolean;
  diasComDados?: number;
}

export interface YearInfo {
  arquivo: string;
  inicio: string;
  fim: string;
  completo: boolean;
  preliminar: boolean;
}

export interface IndexData {
  versao: number;
  dataExtracao: string;
  diaZero: string;
  municipio: { ibge: string; nome: string };
  fonte: { nome: string; urlTemplate: string };
  cobertura: {
    inicio: string;
    fim: string;
    ultimoDiaDisponivel: string;
    anos: string[];
    preliminar: boolean;
    ultimoAno?: number;
  };
  anos: Record<string, YearInfo>;
  politicaPrivacidadeVersao: number;
  limiares: Limiares;
  categorias: Category[];
  tiposLocal: TipoLocal[];
  bairros: Bairro[];
  qualidadePorArquivo?: Record<string, Record<string, number>>;
}

export type TotaisEntry = [diaDoAno: number, categoriaId: string, total: number];
export type CelulaEntry = [
  diaDoAno: number,
  celulaId: string,
  categoriaId: string,
  tipoLocalId: string,
  total: number,
];
export type BairroEntry = [diaDoAno: number, bairroId: string, categoriaId: string, total: number];
export type RecorteEntry = [mes: string, categoriaId: string, total: number];

export interface YearData {
  versao: number;
  ano: number;
  cobertura: YearCoverage;
  totaisMunicipio: TotaisEntry[];
  celulas: CelulaEntry[];
  bairros: BairroEntry[];
  recortesAmplos: RecorteEntry[];
}

export interface HeartbeatData {
  versao: number;
  atualizadoEm: string;
  status: string;
  dataExtracao: string | null;
  ultimoDiaDisponivel: string | null;
}
