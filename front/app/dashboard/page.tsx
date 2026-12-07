"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { BrandLogo } from "@/components/BrandLogo";
import { JogoCard } from "@/components/JogoCard";
import { JogoDetalhesModal } from "@/components/JogoDetalhesModal";
import { JogoModal } from "@/components/JogoModal";
import { NovaReviewModal } from "@/components/NovaReviewModal";
import { ReviewCard } from "@/components/ReviewCard";
import {
  ApiError,
  excluirJogo,
  excluirReview,
  limparSessao,
  obterDashboard,
  obterToken,
  obterUsuarioSalvo,
  rotuloTipoUsuario,
  type DashboardDados,
  type Jogo,
  type TipoUsuario,
  type Usuario,
} from "@/lib/api";
import { GENEROS, PLATAFORMAS } from "@/lib/validacoes";

type AbaNavegacao = "catalogo" | "minhas-reviews" | "todas-reviews";
type FiltroTipoAutor = "todas" | "critica" | "usuario";

function estiloBadgeTipo(tipo: TipoUsuario): string {
  switch (tipo) {
    case "admin":
      return "bg-[#fce8e6] text-[#c5221f]";
    case "critica":
      return "bg-[#e8f0fe] text-[#1967d2]";
    default:
      return "bg-[#e6f4ea] text-[#137333]";
  }
}

export default function DashboardPage() {
  const router = useRouter();

  const [dados, setDados] = useState<DashboardDados | null>(null);
  const [usuarioFallback, setUsuarioFallback] = useState<Usuario | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);

  const [aba, setAba] = useState<AbaNavegacao>("catalogo");
  const [busca, setBusca] = useState("");
  const [filtroGenero, setFiltroGenero] = useState<string>("Todos");
  const [filtroPlataforma, setFiltroPlataforma] = useState<string>("Todas");
  const [filtroTipoAutor, setFiltroTipoAutor] = useState<FiltroTipoAutor>("todas");

  // Modais
  const [modalJogoAberto, setModalJogoAberto] = useState(false);
  const [jogoEmEdicao, setJogoEmEdicao] = useState<Jogo | null>(null);
  const [modalReviewAberto, setModalReviewAberto] = useState(false);
  const [jogoParaAvaliarId, setJogoParaAvaliarId] = useState<number | null>(null);
  const [detalhesJogoId, setDetalhesJogoId] = useState<number | null>(null);
  const [recarregarDetalhesChave, setRecarregarDetalhesChave] = useState(0);

  const [menuUsuarioAberto, setMenuUsuarioAberto] = useState(false);
  const [menuMobileAberto, setMenuMobileAberto] = useState(false);
  const [excluindoReviewId, setExcluindoReviewId] = useState<number | null>(null);
  const [excluindoJogoId, setExcluindoJogoId] = useState<number | null>(null);

  const carregarDados = useCallback(async () => {
    setErro(null);
    try {
      const resposta = await obterDashboard();
      setDados(resposta);
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        limparSessao();
        router.replace("/login");
        return;
      }
      setUsuarioFallback(obterUsuarioSalvo());
      setErro(
        err instanceof Error
          ? err.message
          : "Não foi possível carregar os dados do dashboard."
      );
    } finally {
      setCarregando(false);
    }
  }, [router]);

  useEffect(() => {
    const token = obterToken();
    if (!token) {
      router.replace("/login");
      return;
    }

    let cancelado = false;
    async function inicializar() {
      try {
        const resposta = await obterDashboard();
        if (!cancelado) {
          setErro(null);
          setDados(resposta);
        }
      } catch (err) {
        if (cancelado) return;
        if (err instanceof ApiError && err.status === 401) {
          limparSessao();
          router.replace("/login");
          return;
        }
        setUsuarioFallback(obterUsuarioSalvo());
        setErro(
          err instanceof Error
            ? err.message
            : "Não foi possível carregar os dados do dashboard."
        );
      } finally {
        if (!cancelado) {
          setCarregando(false);
        }
      }
    }

    void inicializar();
    return () => {
      cancelado = true;
    };
  }, [router]);

  function sair() {
    limparSessao();
    router.replace("/login");
  }

  function abrirNovoJogo() {
    setJogoEmEdicao(null);
    setModalJogoAberto(true);
  }

  function abrirEditarJogo(jogo: Jogo) {
    setJogoEmEdicao(jogo);
    setModalJogoAberto(true);
  }

  function abrirAvaliarJogo(jogoId: number | null) {
    setDetalhesJogoId(null);
    setJogoParaAvaliarId(jogoId);
    setModalReviewAberto(true);
  }

  async function aoExcluirJogo(jogo: Jogo) {
    setExcluindoJogoId(jogo.id);
    try {
      await excluirJogo(jogo.id);
      if (detalhesJogoId === jogo.id) setDetalhesJogoId(null);
      await carregarDados();
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Erro ao excluir o jogo.");
    } finally {
      setExcluindoJogoId(null);
    }
  }

  async function aoExcluirReview(reviewId: number) {
    setExcluindoReviewId(reviewId);
    try {
      await excluirReview(reviewId);
      await carregarDados();
      setRecarregarDetalhesChave((k) => k + 1);
    } catch (err) {
      setErro(err instanceof Error ? err.message : "Erro ao excluir a review.");
    } finally {
      setExcluindoReviewId(null);
    }
  }

  const usuario = dados?.usuario || usuarioFallback;
  const tipoUsuario: TipoUsuario = usuario?.tipo || "usuario";
  const isAdmin = tipoUsuario === "admin";
  const primeiroNome = usuario?.nome?.split(" ")[0] || "Jogador";
  const iniciaisUsuario = (usuario?.nome || "G")
    .split(" ")
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("");

  const jogosFiltrados = useMemo(() => {
    const lista = dados?.jogos || [];
    const termo = busca.trim().toLowerCase();
    return lista.filter((jogo) => {
      if (filtroGenero !== "Todos" && jogo.genero !== filtroGenero) return false;
      if (filtroPlataforma !== "Todas" && jogo.plataforma !== filtroPlataforma) return false;
      if (!termo) return true;
      return (
        jogo.titulo.toLowerCase().includes(termo) ||
        jogo.desenvolvedora.toLowerCase().includes(termo) ||
        jogo.genero.toLowerCase().includes(termo) ||
        jogo.plataforma.toLowerCase().includes(termo) ||
        jogo.sinopse.toLowerCase().includes(termo)
      );
    });
  }, [dados, busca, filtroGenero, filtroPlataforma]);

  const reviewsFiltradas = useMemo(() => {
    const lista =
      aba === "minhas-reviews"
        ? dados?.minhas_reviews || []
        : dados?.reviews_recentes || [];
    const termo = busca.trim().toLowerCase();

    return lista.filter((rev) => {
      if (aba === "todas-reviews" && filtroTipoAutor !== "todas") {
        if (rev.autor?.tipo !== filtroTipoAutor) return false;
      }
      if (!termo) return true;
      return (
        (rev.jogo?.titulo || "").toLowerCase().includes(termo) ||
        rev.resumo.toLowerCase().includes(termo) ||
        rev.comentario.toLowerCase().includes(termo) ||
        (rev.autor?.nome || "").toLowerCase().includes(termo)
      );
    });
  }, [dados, aba, busca, filtroTipoAutor]);

  const stats = dados?.estatisticas;

  if (carregando) {
    return (
      <main className="flex flex-1 flex-col items-center justify-center bg-[#f8f9fa] p-6">
        <BrandLogo size="lg" />
        <div className="mt-5 h-1 w-44 overflow-hidden rounded-full bg-[#e0e3e7]">
          <div className="h-full w-1/2 animate-pulse rounded-full bg-[#1a73e8]" />
        </div>
        <p className="mt-3 text-[13px] text-[#5f6368]">Carregando seu painel...</p>
      </main>
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-[#f8f9fa]">
      {/* Top App Bar estilo Google */}
      <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-[#e8eaed] bg-[#f8f9fa]/95 px-3 backdrop-blur-sm sm:px-5">
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setMenuMobileAberto((prev) => !prev)}
            className="rounded-full p-2 text-[#5f6368] hover:bg-[#e8eaed] lg:hidden"
            aria-label="Abrir navegação"
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="3" y1="6" x2="21" y2="6" />
              <line x1="3" y1="12" x2="21" y2="12" />
              <line x1="3" y1="18" x2="21" y2="18" />
            </svg>
          </button>
          <BrandLogo size="sm" />
        </div>

        {/* Barra de busca estilo Google */}
        <div className="hidden max-w-[560px] flex-1 md:block">
          <div className="flex items-center rounded-full bg-[#e9eef6] px-4 py-2 transition-all focus-within:bg-white focus-within:shadow-[0_1px_4px_rgba(60,64,67,0.22)]">
            <svg
              className="h-4 w-4 shrink-0 text-[#5f6368]"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              aria-hidden="true"
            >
              <circle cx="11" cy="11" r="8" />
              <line x1="21" y1="21" x2="16.65" y2="16.65" />
            </svg>
            <input
              type="search"
              value={busca}
              onChange={(e) => setBusca(e.target.value)}
              placeholder="Pesquisar jogos, desenvolvedoras, gêneros ou reviews..."
              className="w-full bg-transparent px-3 text-[14px] text-[#202124] placeholder:text-[#5f6368] focus:outline-none"
            />
            {busca && (
              <button
                type="button"
                onClick={() => setBusca("")}
                className="rounded-full p-1 text-[#5f6368] hover:bg-[#e8eaed]"
                aria-label="Limpar busca"
              >
                <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            )}
          </div>
        </div>

        {/* Botão principal por papel + perfil */}
        <div className="flex items-center gap-2.5">
          {isAdmin ? (
            <button
              type="button"
              onClick={abrirNovoJogo}
              className="inline-flex items-center gap-1.5 rounded-full bg-[#1a73e8] px-4 py-2 text-[13px] font-medium text-white transition-all hover:bg-[#1557b0] hover:shadow-[0_1px_3px_rgba(26,115,232,0.35)]"
            >
              <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <line x1="12" y1="5" x2="12" y2="19" />
                <line x1="5" y1="12" x2="19" y2="12" />
              </svg>
              <span className="hidden sm:inline">Cadastrar jogo</span>
            </button>
          ) : (
            <button
              type="button"
              onClick={() => abrirAvaliarJogo(null)}
              className="inline-flex items-center gap-1.5 rounded-full bg-[#1a73e8] px-4 py-2 text-[13px] font-medium text-white transition-all hover:bg-[#1557b0] hover:shadow-[0_1px_3px_rgba(26,115,232,0.35)]"
            >
              <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
                <line x1="12" y1="5" x2="12" y2="19" />
                <line x1="5" y1="12" x2="19" y2="12" />
              </svg>
              <span className="hidden sm:inline">Escrever review</span>
            </button>
          )}

          <div className="relative">
            <button
              type="button"
              onClick={() => setMenuUsuarioAberto((prev) => !prev)}
              className="flex h-9 w-9 items-center justify-center rounded-full bg-[#1a73e8] text-[13px] font-semibold text-white ring-2 ring-transparent transition-all hover:ring-[#d2e3fc]"
              aria-label="Menu da conta"
            >
              {iniciaisUsuario}
            </button>

            {menuUsuarioAberto && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setMenuUsuarioAberto(false)}
                />
                <div className="absolute right-0 z-50 mt-2 w-72 rounded-3xl border border-[#dadce0] bg-[#f0f4f9] p-3 shadow-[0_6px_20px_rgba(60,64,67,0.18)]">
                  <div className="rounded-2xl bg-white p-4 text-center">
                    <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#1a73e8] text-[17px] font-semibold text-white">
                      {iniciaisUsuario}
                    </div>
                    <p className="mt-2.5 text-[15px] font-medium text-[#202124]">
                      {usuario?.nome}
                    </p>
                    <p className="text-[12px] text-[#5f6368]">
                      @{usuario?.username} • {usuario?.email}
                    </p>
                    <span
                      className={`mt-2 inline-block rounded-full px-3 py-0.5 text-[11px] font-medium ${estiloBadgeTipo(
                        tipoUsuario
                      )}`}
                    >
                      {rotuloTipoUsuario(tipoUsuario)}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={sair}
                    className="mt-2 flex w-full items-center justify-center gap-2 rounded-full border border-[#dadce0] bg-white px-4 py-2 text-[13px] font-medium text-[#3c4043] transition-colors hover:border-[#fad2cf] hover:bg-[#fce8e6] hover:text-[#c5221f]"
                  >
                    <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                      <path d="M9 21H5a2 2 0 01-2-2V5a2 2 0 012-2h4" />
                      <polyline points="16 17 21 12 16 7" />
                      <line x1="21" y1="12" x2="9" y2="12" />
                    </svg>
                    Sair da conta
                  </button>
                </div>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Corpo principal */}
      <div className="mx-auto flex w-full max-w-[1440px] flex-1 gap-4 px-3 py-4 sm:px-5">
        {/* Sidebar */}
        <aside
          className={`${
            menuMobileAberto
              ? "fixed inset-y-16 left-0 z-30 block w-64 bg-[#f8f9fa] p-4 shadow-xl"
              : "hidden"
          } lg:static lg:block lg:w-60 lg:shrink-0 lg:bg-transparent lg:p-0 lg:shadow-none`}
        >
          <button
            type="button"
            onClick={() => {
              setMenuMobileAberto(false);
              if (isAdmin) abrirNovoJogo();
              else abrirAvaliarJogo(null);
            }}
            className="mb-4 flex items-center gap-3 rounded-2xl bg-white px-5 py-3.5 text-[14px] font-medium text-[#202124] shadow-[0_1px_2px_rgba(60,64,67,0.2),0_1px_3px_1px_rgba(60,64,67,0.1)] transition-all hover:bg-[#edf2fa]"
          >
            <svg className="h-5 w-5 text-[#1a73e8]" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2">
              <line x1="12" y1="5" x2="12" y2="19" />
              <line x1="5" y1="12" x2="19" y2="12" />
            </svg>
            {isAdmin ? "Cadastrar jogo" : "Escrever review"}
          </button>

          <nav className="space-y-1" aria-label="Navegação principal">
            <button
              type="button"
              onClick={() => {
                setAba("catalogo");
                setMenuMobileAberto(false);
              }}
              className={`flex w-full items-center justify-between rounded-full px-4 py-2.5 text-[14px] transition-colors ${
                aba === "catalogo"
                  ? "bg-[#c2e7ff]/70 font-medium text-[#001d35]"
                  : "text-[#3c4043] hover:bg-[#e8eaed]/75"
              }`}
            >
              <span>Catálogo de jogos</span>
              <span className="text-[12px] text-[#5f6368]">{stats?.total_jogos ?? 0}</span>
            </button>

            {!isAdmin && (
              <button
                type="button"
                onClick={() => {
                  setAba("minhas-reviews");
                  setMenuMobileAberto(false);
                }}
                className={`flex w-full items-center justify-between rounded-full px-4 py-2.5 text-[14px] transition-colors ${
                  aba === "minhas-reviews"
                    ? "bg-[#c2e7ff]/70 font-medium text-[#001d35]"
                    : "text-[#3c4043] hover:bg-[#e8eaed]/75"
                }`}
              >
                <span>Minhas reviews</span>
                <span className="text-[12px] text-[#5f6368]">
                  {stats?.minhas_reviews_total ?? 0}
                </span>
              </button>
            )}

            <button
              type="button"
              onClick={() => {
                setAba("todas-reviews");
                setMenuMobileAberto(false);
              }}
              className={`flex w-full items-center justify-between rounded-full px-4 py-2.5 text-[14px] transition-colors ${
                aba === "todas-reviews"
                  ? "bg-[#c2e7ff]/70 font-medium text-[#001d35]"
                  : "text-[#3c4043] hover:bg-[#e8eaed]/75"
              }`}
            >
              <span>Todas as reviews</span>
              <span className="text-[12px] text-[#5f6368]">
                {stats?.total_reviews_geral ?? 0}
              </span>
            </button>
          </nav>

          {/* Filtro lateral de gêneros */}
          {aba === "catalogo" && (
            <div className="mt-6 border-t border-[#e8eaed] pt-5">
              <p className="px-4 text-[11px] font-medium uppercase tracking-wider text-[#5f6368]">
                Gêneros
              </p>
              <div className="mt-2 max-h-64 space-y-0.5 overflow-y-auto pr-1">
                {["Todos", ...GENEROS].map((g) => (
                  <button
                    key={g}
                    type="button"
                    onClick={() => {
                      setFiltroGenero(g);
                      setMenuMobileAberto(false);
                    }}
                    className={`flex w-full items-center rounded-full px-4 py-1.5 text-[13px] transition-colors ${
                      filtroGenero === g
                        ? "bg-[#e8f0fe] font-medium text-[#1967d2]"
                        : "text-[#5f6368] hover:bg-[#e8eaed]/70"
                    }`}
                  >
                    {g}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Indicador de perfil */}
          <div className="mt-6 rounded-2xl border border-[#e8eaed] bg-white p-3.5">
            <span
              className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-medium ${estiloBadgeTipo(
                tipoUsuario
              )}`}
            >
              {rotuloTipoUsuario(tipoUsuario)}
            </span>
            <p className="mt-2 text-[12px] leading-4 text-[#5f6368]">
              {isAdmin
                ? "Você pode cadastrar, editar e remover jogos do catálogo e moderar reviews."
                : tipoUsuario === "critica"
                ? "Suas avaliações recebem selo de Crítica Especializada e compõem a Nota da Crítica."
                : "Explore todos os jogos publicados, veja as notas médias e deixe sua avaliação."}
            </p>
          </div>
        </aside>

        {/* Área principal */}
        <main className="flex-1 rounded-[24px] border border-[#e8eaed] bg-white p-5 sm:p-8">
          {/* Busca mobile */}
          <div className="mb-5 md:hidden">
            <div className="flex items-center rounded-full bg-[#f1f3f4] px-4 py-2">
              <svg
                className="h-4 w-4 text-[#5f6368]"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <circle cx="11" cy="11" r="8" />
                <line x1="21" y1="21" x2="16.65" y2="16.65" />
              </svg>
              <input
                type="search"
                value={busca}
                onChange={(e) => setBusca(e.target.value)}
                placeholder="Pesquisar jogos ou reviews..."
                className="w-full bg-transparent px-3 text-[14px] text-[#202124] focus:outline-none"
              />
            </div>
          </div>

          {erro && (
            <div
              role="alert"
              className="mb-6 flex items-center justify-between gap-3 rounded-xl border border-[#fad2cf] bg-[#fce8e6] px-4 py-3 text-[13px] text-[#b3261e]"
            >
              <span>{erro}</span>
              <button
                type="button"
                onClick={() => void carregarDados()}
                className="shrink-0 rounded-full bg-white px-3 py-1 text-[12px] font-medium text-[#b3261e]"
              >
                Tentar novamente
              </button>
            </div>
          )}

          {/* Saudação */}
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
            <div>
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="font-display text-[26px] font-normal tracking-[-0.02em] text-[#202124] sm:text-[28px]">
                  Olá, {primeiroNome}
                </h1>
                <span
                  className={`rounded-full px-3 py-0.5 text-[12px] font-medium ${estiloBadgeTipo(
                    tipoUsuario
                  )}`}
                >
                  {rotuloTipoUsuario(tipoUsuario)}
                </span>
              </div>
              <p className="mt-1 text-[14px] text-[#5f6368]">
                {isAdmin
                  ? "Gerencie o catálogo de jogos publicados e acompanhe as avaliações."
                  : "Explore todos os jogos publicados, compare notas da crítica e dos usuários e publique sua review."}
              </p>
            </div>

            <button
              type="button"
              onClick={() => void carregarDados()}
              className="inline-flex w-fit items-center gap-1.5 rounded-full border border-[#dadce0] px-3.5 py-1.5 text-[12px] font-medium text-[#5f6368] hover:bg-[#f8f9fa]"
            >
              Atualizar painel
            </button>
          </div>

          {/* 4 Cards de métricas */}
          <section
            aria-label="Resumo de estatísticas"
            className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4"
          >
            <div className="rounded-2xl border border-[#e8eaed] bg-[#f8f9fa] p-4">
              <span className="text-[13px] font-medium text-[#5f6368]">Jogos publicados</span>
              <p className="mt-2 font-display text-[28px] font-medium text-[#202124]">
                {stats?.total_jogos ?? 0}
              </p>
              <p className="mt-0.5 text-[12px] text-[#5f6368]">Disponíveis no catálogo</p>
            </div>

            <div className="rounded-2xl border border-[#e8eaed] bg-[#f8f9fa] p-4">
              <span className="text-[13px] font-medium text-[#5f6368]">Nota média geral</span>
              <p className="mt-2 font-display text-[28px] font-medium text-[#202124]">
                {(stats?.media_geral_jogos ?? 0).toFixed(1)}
                <span className="text-[14px] font-normal text-[#5f6368]"> / 10</span>
              </p>
              <p className="mt-0.5 text-[12px] text-[#5f6368]">
                {stats?.total_reviews_geral ?? 0} avaliações totais
              </p>
            </div>

            <div className="rounded-2xl border border-[#d2e3fc] bg-[#f8fbff] p-4">
              <span className="text-[13px] font-medium text-[#1967d2]">Reviews da Crítica</span>
              <p className="mt-2 font-display text-[28px] font-medium text-[#1967d2]">
                {stats?.total_reviews_critica ?? 0}
              </p>
              <p className="mt-0.5 text-[12px] text-[#5f6368]">Análises especializadas</p>
            </div>

            <div className="rounded-2xl border border-[#ceead6] bg-[#f6fbf7] p-4">
              <span className="text-[13px] font-medium text-[#137333]">
                {isAdmin ? "Reviews de Usuários" : "Suas reviews"}
              </span>
              <p className="mt-2 font-display text-[28px] font-medium text-[#137333]">
                {isAdmin
                  ? stats?.total_reviews_usuarios ?? 0
                  : stats?.minhas_reviews_total ?? 0}
              </p>
              <p className="mt-0.5 text-[12px] text-[#5f6368]">
                {isAdmin
                  ? "Avaliações da comunidade"
                  : `Sua média: ${(stats?.minha_media_notas ?? 0).toFixed(1)} / 10`}
              </p>
            </div>
          </section>

          {/* Barra de seção + filtros */}
          {aba === "catalogo" ? (
            <>
              <div className="mt-7 flex flex-wrap items-center justify-between gap-3 border-b border-[#e8eaed] pb-4">
                <h2 className="font-display text-[18px] font-medium text-[#202124]">
                  Catálogo de jogos ({jogosFiltrados.length})
                </h2>

                <div className="flex flex-wrap items-center gap-1.5">
                  {["Todas", ...PLATAFORMAS.slice(0, 6)].map((plat) => (
                    <button
                      key={plat}
                      type="button"
                      onClick={() => setFiltroPlataforma(plat)}
                      className={`rounded-lg border px-3 py-1 text-[12px] font-medium transition-colors ${
                        filtroPlataforma === plat
                          ? "border-[#d2e3fc] bg-[#e8f0fe] text-[#1967d2]"
                          : "border-[#dadce0] bg-white text-[#5f6368] hover:bg-[#f8f9fa]"
                      }`}
                    >
                      {plat}
                    </button>
                  ))}
                </div>
              </div>

              {jogosFiltrados.length === 0 ? (
                <div className="mt-10 flex flex-col items-center justify-center rounded-2xl border border-dashed border-[#dadce0] bg-[#f8f9fa]/70 px-6 py-14 text-center">
                  <div className="flex h-14 w-14 items-center justify-center rounded-full bg-[#e8f0fe] text-[#1a73e8]">
                    <svg className="h-7 w-7" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8">
                      <rect x="2" y="6" width="20" height="12" rx="4" />
                      <line x1="6" y1="12" x2="10" y2="12" />
                      <line x1="8" y1="10" x2="8" y2="14" />
                      <circle cx="16.5" cy="11" r="1" fill="currentColor" />
                      <circle cx="18.5" cy="13" r="1" fill="currentColor" />
                    </svg>
                  </div>
                  <h3 className="mt-4 font-display text-[18px] font-medium text-[#202124]">
                    {busca || filtroGenero !== "Todos" || filtroPlataforma !== "Todas"
                      ? "Nenhum jogo encontrado com esses filtros"
                      : "Nenhum jogo publicado no catálogo ainda"}
                  </h3>
                  <p className="mt-1.5 max-w-md text-[14px] text-[#5f6368]">
                    {busca || filtroGenero !== "Todos" || filtroPlataforma !== "Todas"
                      ? "Limpe os filtros para visualizar todos os jogos disponíveis."
                      : isAdmin
                      ? "Como administrador, cadastre o primeiro jogo para que a crítica e os usuários possam avaliá-lo."
                      : "Assim que um administrador cadastrar jogos no sistema, eles aparecerão aqui com suas notas médias."}
                  </p>
                  <div className="mt-5 flex flex-wrap justify-center gap-3">
                    {(busca || filtroGenero !== "Todos" || filtroPlataforma !== "Todas") && (
                      <button
                        type="button"
                        onClick={() => {
                          setBusca("");
                          setFiltroGenero("Todos");
                          setFiltroPlataforma("Todas");
                        }}
                        className="rounded-full border border-[#dadce0] bg-white px-5 py-2 text-[13px] font-medium text-[#3c4043] hover:bg-[#f1f3f4]"
                      >
                        Limpar filtros
                      </button>
                    )}
                    {isAdmin && (
                      <button
                        type="button"
                        onClick={abrirNovoJogo}
                        className="rounded-full bg-[#1a73e8] px-5 py-2 text-[13px] font-medium text-white hover:bg-[#1557b0]"
                      >
                        Cadastrar primeiro jogo
                      </button>
                    )}
                  </div>
                </div>
              ) : (
                <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
                  {jogosFiltrados.map((jogo) => (
                    <JogoCard
                      key={jogo.id}
                      jogo={jogo}
                      tipoUsuario={tipoUsuario}
                      excluindo={excluindoJogoId === jogo.id}
                      onVerDetalhes={(j) => setDetalhesJogoId(j.id)}
                      onAvaliar={(j) => abrirAvaliarJogo(j.id)}
                      onEditar={abrirEditarJogo}
                      onExcluir={aoExcluirJogo}
                    />
                  ))}
                </div>
              )}
            </>
          ) : (
            <>
              <div className="mt-7 flex flex-wrap items-center justify-between gap-3 border-b border-[#e8eaed] pb-4">
                <h2 className="font-display text-[18px] font-medium text-[#202124]">
                  {aba === "minhas-reviews"
                    ? `Minhas reviews (${reviewsFiltradas.length})`
                    : `Todas as reviews (${reviewsFiltradas.length})`}
                </h2>

                {aba === "todas-reviews" && (
                  <div className="flex flex-wrap gap-1.5">
                    {[
                      { id: "todas" as const, rotulo: "Todas" },
                      { id: "critica" as const, rotulo: "Crítica Especializada" },
                      { id: "usuario" as const, rotulo: "Usuários" },
                    ].map((tab) => (
                      <button
                        key={tab.id}
                        type="button"
                        onClick={() => setFiltroTipoAutor(tab.id)}
                        className={`rounded-full px-3.5 py-1 text-[12px] font-medium transition-colors ${
                          filtroTipoAutor === tab.id
                            ? "bg-[#e8f0fe] text-[#1967d2]"
                            : "bg-[#f1f3f4] text-[#5f6368] hover:bg-[#e8eaed]"
                        }`}
                      >
                        {tab.rotulo}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {reviewsFiltradas.length === 0 ? (
                <div className="mt-10 rounded-2xl border border-dashed border-[#dadce0] bg-[#f8f9fa]/70 px-6 py-12 text-center">
                  <h3 className="font-display text-[17px] font-medium text-[#202124]">
                    Nenhuma review encontrada
                  </h3>
                  <p className="mt-1 text-[14px] text-[#5f6368]">
                    {aba === "minhas-reviews"
                      ? "Escolha um jogo no catálogo e publique sua primeira avaliação."
                      : "Ainda não há reviews publicadas para este filtro."}
                  </p>
                  {!isAdmin && (
                    <button
                      type="button"
                      onClick={() => abrirAvaliarJogo(null)}
                      className="mt-4 rounded-full bg-[#1a73e8] px-5 py-2 text-[13px] font-medium text-white hover:bg-[#1557b0]"
                    >
                      Escrever review
                    </button>
                  )}
                </div>
              ) : (
                <div className="mt-5 grid grid-cols-1 gap-4 md:grid-cols-2">
                  {reviewsFiltradas.map((review) => (
                    <ReviewCard
                      key={review.id}
                      review={review}
                      mostrarJogo={true}
                      podeExcluir={Boolean(
                        usuario && (review.usuario_id === usuario.id || isAdmin)
                      )}
                      excluindo={excluindoReviewId === review.id}
                      onExcluir={aoExcluirReview}
                    />
                  ))}
                </div>
              )}
            </>
          )}
        </main>
      </div>

      {/* Modal Admin: Cadastrar / Editar jogo */}
      {modalJogoAberto && (
        <JogoModal
          key={jogoEmEdicao ? `edit-${jogoEmEdicao.id}` : "novo-jogo"}
          aberto={modalJogoAberto}
          jogoEdicao={jogoEmEdicao}
          onFechar={() => {
            setModalJogoAberto(false);
            setJogoEmEdicao(null);
          }}
          onSalvo={() => {
            setModalJogoAberto(false);
            setJogoEmEdicao(null);
            void carregarDados();
          }}
        />
      )}

      {/* Modal Crítica/Usuário: Nova review */}
      {modalReviewAberto && (
        <NovaReviewModal
          key={`rev-${jogoParaAvaliarId ?? "livre"}`}
          aberto={modalReviewAberto}
          jogos={dados?.jogos || []}
          jogoInicialId={jogoParaAvaliarId}
          onFechar={() => {
            setModalReviewAberto(false);
            setJogoParaAvaliarId(null);
          }}
          onCriada={() => {
            setModalReviewAberto(false);
            setJogoParaAvaliarId(null);
            void carregarDados();
            setRecarregarDetalhesChave((k) => k + 1);
          }}
        />
      )}

      {/* Modal Detalhes do jogo + lista de reviews */}
      <JogoDetalhesModal
        jogoId={detalhesJogoId}
        usuario={usuario}
        excluindoReviewId={excluindoReviewId}
        recarregarChave={recarregarDetalhesChave}
        onFechar={() => setDetalhesJogoId(null)}
        onAvaliar={(jogo) => abrirAvaliarJogo(jogo.id)}
        onExcluirReview={aoExcluirReview}
      />
    </div>
  );
}
