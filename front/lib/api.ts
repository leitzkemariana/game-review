export type TipoUsuario = "usuario" | "critica" | "admin";

export interface Usuario {
  id: number;
  nome: string;
  username: string;
  email: string;
  tipo: TipoUsuario;
  criado_em: string | null;
}

export interface Desenvolvedora {
  id: number;
  nome: string;
  pais: string | null;
  site_url: string | null;
  criado_em: string | null;
}

export interface Genero {
  id: number;
  nome: string;
  descricao: string | null;
}

export interface Plataforma {
  id: number;
  nome: string;
  fabricante: string | null;
}

export interface ReviewAutor {
  id: number;
  nome: string;
  username: string;
  tipo: TipoUsuario;
}

export interface ComentarioReview {
  id: number;
  review_id: number;
  usuario_id: number;
  conteudo: string;
  criado_em: string | null;
  autor?: ReviewAutor;
}

export interface ReviewJogoResumo {
  id: number;
  titulo: string;
  ano_lancamento: number;
  desenvolvedora: string;
  generos: string[];
  plataformas: string[];
}

export interface Review {
  id: number;
  jogo_id: number;
  usuario_id: number;
  nota: number;
  status: string;
  resumo: string;
  comentario: string;
  criado_em: string | null;
  votos_uteis: number;
  usuario_votou_util: boolean;
  total_comentarios: number;
  comentarios: ComentarioReview[];
  autor?: ReviewAutor;
  jogo?: ReviewJogoResumo;
}

export interface Jogo {
  id: number;
  titulo: string;
  ano_lancamento: number;
  sinopse: string;
  capa_url: string | null;
  desenvolvedora_id: number;
  desenvolvedora: Desenvolvedora | null;
  generos: Genero[];
  plataformas: Plataforma[];
  admin_id: number | null;
  criado_em: string | null;
  nota_media: number | null;
  nota_media_critica: number | null;
  nota_media_usuarios: number | null;
  total_reviews: number;
  total_reviews_critica: number;
  total_reviews_usuarios: number;
  minha_review_id: number | null;
}

export interface JogoDetalhe extends Jogo {
  reviews: Review[];
}

export interface DashboardEstatisticas {
  total_jogos: number;
  total_reviews_geral: number;
  media_geral_jogos: number;
  minhas_reviews_total: number;
  minha_media_notas: number;
  total_reviews_critica: number;
  total_reviews_usuarios: number;
}

export interface DashboardDados {
  usuario: Usuario;
  estatisticas: DashboardEstatisticas;
  jogos: Jogo[];
  minhas_reviews: Review[];
  reviews_recentes: Review[];
  desenvolvedoras: Desenvolvedora[];
  generos: Genero[];
  plataformas: Plataforma[];
}

export interface AuthResposta {
  token: string;
  usuario: Usuario;
}

export interface JogoPayload {
  titulo: string;
  desenvolvedora: string;
  ano_lancamento: number;
  genero_ids: number[];
  plataforma_ids: number[];
  sinopse: string;
  capa_url?: string;
}

export interface VotoReviewResposta {
  review_id: number;
  votos_uteis: number;
  usuario_votou_util: boolean;
}

export class ApiError extends Error {
  status: number;
  erros: Record<string, string>;

  constructor(mensagem: string, status: number, erros: Record<string, string> = {}) {
    super(mensagem);
    this.name = "ApiError";
    this.status = status;
    this.erros = erros;
  }
}

export function rotuloTipoUsuario(tipo: TipoUsuario): string {
  switch (tipo) {
    case "admin":
      return "Administrador";
    case "critica":
      return "Crítica Especializada";
    default:
      return "Usuário";
  }
}

const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:5000").replace(/\/$/, "");
const TOKEN_KEY = "gamereview_token";
const USER_KEY = "gamereview_user";

export function salvarSessao(auth: AuthResposta, manterConectado = true): void {
  if (typeof window === "undefined") return;
  limparSessao();
  const storage = manterConectado ? window.localStorage : window.sessionStorage;
  storage.setItem(TOKEN_KEY, auth.token);
  storage.setItem(USER_KEY, JSON.stringify(auth.usuario));
}

export function obterToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY) || window.sessionStorage.getItem(TOKEN_KEY);
}

export function obterUsuarioSalvo(): Usuario | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(USER_KEY) || window.sessionStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as Usuario;
  } catch {
    return null;
  }
}

export function limparSessao(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(USER_KEY);
  window.sessionStorage.removeItem(TOKEN_KEY);
  window.sessionStorage.removeItem(USER_KEY);
}

async function requisitar<T>(
  caminho: string,
  opcoes: RequestInit = {},
  autenticado = false
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(opcoes.headers as Record<string, string> | undefined),
  };

  if (autenticado) {
    const token = obterToken();
    if (!token) {
      throw new ApiError("Sessão não encontrada. Faça login novamente.", 401);
    }
    headers.Authorization = `Bearer ${token}`;
  }

  let resposta: Response;
  try {
    resposta = await fetch(`${API_URL}${caminho}`, {
      ...opcoes,
      headers,
    });
  } catch {
    throw new ApiError(
      `Não foi possível conectar ao servidor (${API_URL}). Verifique se o backend Flask está em execução.`,
      0
    );
  }

  let corpo: { resultado?: string; detalhes?: unknown; erros?: Record<string, string> } = {};
  try {
    corpo = await resposta.json();
  } catch {
    corpo = {};
  }

  if (!resposta.ok || corpo.resultado === "erro") {
    const mensagem =
      typeof corpo.detalhes === "string"
        ? corpo.detalhes
        : "Ocorreu um erro ao processar sua solicitação.";
    throw new ApiError(mensagem, resposta.status, corpo.erros || {});
  }

  return corpo.detalhes as T;
}

export async function registrarUsuario(payload: {
  nome: string;
  username: string;
  email: string;
  tipo: TipoUsuario;
  senha: string;
  confirmar_senha: string;
}): Promise<AuthResposta> {
  return requisitar<AuthResposta>("/auth/registro", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fazerLogin(payload: {
  identificador: string;
  senha: string;
}): Promise<AuthResposta> {
  return requisitar<AuthResposta>("/auth/login", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function obterDashboard(): Promise<DashboardDados> {
  return requisitar<DashboardDados>("/dashboard", { method: "GET" }, true);
}

export async function buscarJogo(jogoId: number): Promise<JogoDetalhe> {
  return requisitar<JogoDetalhe>(`/jogos/${jogoId}`, { method: "GET" }, true);
}

export async function criarJogo(payload: JogoPayload): Promise<JogoDetalhe> {
  return requisitar<JogoDetalhe>(
    "/jogos",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export async function atualizarJogo(jogoId: number, payload: JogoPayload): Promise<JogoDetalhe> {
  return requisitar<JogoDetalhe>(
    `/jogos/${jogoId}`,
    {
      method: "PUT",
      body: JSON.stringify(payload),
    },
    true
  );
}

export async function excluirJogo(jogoId: number): Promise<string> {
  return requisitar<string>(`/jogos/${jogoId}`, { method: "DELETE" }, true);
}

export async function criarReview(payload: {
  jogo_id: number;
  nota: number;
  status: string;
  resumo: string;
  comentario: string;
}): Promise<Review> {
  return requisitar<Review>(
    "/reviews",
    {
      method: "POST",
      body: JSON.stringify(payload),
    },
    true
  );
}

export async function excluirReview(reviewId: number): Promise<string> {
  return requisitar<string>(`/reviews/${reviewId}`, { method: "DELETE" }, true);
}

export async function alternarVotoReview(reviewId: number): Promise<VotoReviewResposta> {
  return requisitar<VotoReviewResposta>(
    `/reviews/${reviewId}/voto`,
    { method: "POST" },
    true
  );
}

export async function criarComentarioReview(
  reviewId: number,
  conteudo: string
): Promise<ComentarioReview> {
  return requisitar<ComentarioReview>(
    `/reviews/${reviewId}/comentarios`,
    {
      method: "POST",
      body: JSON.stringify({ conteudo }),
    },
    true
  );
}

export async function excluirComentarioReview(comentarioId: number): Promise<string> {
  return requisitar<string>(`/comentarios/${comentarioId}`, { method: "DELETE" }, true);
}
