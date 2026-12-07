"use client";

import { useEffect, useState } from "react";
import { ReviewCard } from "@/components/ReviewCard";
import { buscarJogo, type JogoDetalhe, type Usuario } from "@/lib/api";

interface JogoDetalhesModalProps {
  jogoId: number | null;
  usuario: Usuario | null;
  excluindoReviewId: number | null;
  recarregarChave: number;
  onFechar: () => void;
  onAvaliar: (jogo: JogoDetalhe) => void;
  onExcluirReview: (reviewId: number) => void;
  onAtualizar: () => void;
}

type FiltroAutor = "todas" | "critica" | "usuario";

export function JogoDetalhesModal({
  jogoId,
  usuario,
  excluindoReviewId,
  recarregarChave,
  onFechar,
  onAvaliar,
  onExcluirReview,
  onAtualizar,
}: JogoDetalhesModalProps) {
  const [estado, setEstado] = useState<{
    chave: string;
    jogo: JogoDetalhe | null;
    erro: string | null;
  }>({ chave: "", jogo: null, erro: null });
  const [filtroAutor, setFiltroAutor] = useState<FiltroAutor>("todas");

  const chaveAtual = jogoId ? `${jogoId}-${recarregarChave}` : "";

  useEffect(() => {
    if (!jogoId) return;
    let cancelado = false;
    const alvoId = jogoId;
    const chave = `${alvoId}-${recarregarChave}`;

    async function carregar() {
      try {
        const detalhe = await buscarJogo(alvoId);
        if (!cancelado) {
          setEstado({ chave, jogo: detalhe, erro: null });
        }
      } catch (err) {
        if (!cancelado) {
          setEstado({
            chave,
            jogo: null,
            erro:
              err instanceof Error
                ? err.message
                : "Não foi possível carregar os detalhes do jogo.",
          });
        }
      }
    }

    void carregar();
    return () => {
      cancelado = true;
    };
  }, [jogoId, recarregarChave]);

  if (!jogoId) return null;

  const carregando = estado.chave !== chaveAtual && estado.jogo?.id !== jogoId;
  const jogo = estado.jogo?.id === jogoId ? estado.jogo : null;
  const erro = estado.chave === chaveAtual ? estado.erro : null;

  const isAdmin = usuario?.tipo === "admin";
  const reviewsFiltradas = (jogo?.reviews || []).filter((r) => {
    if (filtroAutor === "todas") return true;
    return r.autor?.tipo === filtroAutor;
  });

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#202124]/45 p-4 backdrop-blur-[2px]"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-detalhes-jogo-titulo"
    >
      <div className="max-h-[92vh] w-full max-w-[780px] overflow-y-auto rounded-[28px] bg-white p-6 shadow-[0_8px_28px_rgba(60,64,67,0.22)] sm:p-8">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <h2
              id="modal-detalhes-jogo-titulo"
              className="font-display text-[24px] font-medium text-[#202124]"
            >
              {jogo ? jogo.titulo : "Carregando jogo..."}
            </h2>
            {jogo && (
              <p className="mt-1 text-[13px] text-[#5f6368]">
                {jogo.desenvolvedora?.nome} • {jogo.ano_lancamento} •{" "}
                {jogo.plataformas.map((p) => p.nome).join(", ")}
              </p>
            )}
          </div>
          <button
            type="button"
            onClick={onFechar}
            className="rounded-full p-2 text-[#5f6368] hover:bg-[#f1f3f4] hover:text-[#202124]"
            aria-label="Fechar detalhes"
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {carregando ? (
          <div className="py-16 text-center text-[14px] text-[#5f6368]">
            Carregando avaliações...
          </div>
        ) : erro ? (
          <div className="mt-4 rounded-xl border border-[#fad2cf] bg-[#fce8e6] px-4 py-3 text-[13px] text-[#b3261e]">
            {erro}
          </div>
        ) : jogo ? (
          <>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {jogo.generos.map((g) => (
                <span
                  key={g.id}
                  className="rounded-full bg-[#e8f0fe] px-2.5 py-0.5 text-[11px] font-medium text-[#1967d2]"
                >
                  {g.nome}
                </span>
              ))}
              {jogo.plataformas.map((p) => (
                <span
                  key={p.id}
                  className="rounded-full bg-[#f1f3f4] px-2.5 py-0.5 text-[11px] font-medium text-[#3c4043]"
                >
                  {p.nome}
                </span>
              ))}
            </div>

            <p className="mt-4 text-[14px] leading-6 text-[#3c4043]">{jogo.sinopse}</p>

            {/* Painel de médias */}
            <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-2xl border border-[#e8eaed] bg-[#f8f9fa] p-4">
                <span className="text-[12px] font-medium text-[#5f6368]">Nota média geral</span>
                <p className="mt-1 font-display text-[26px] font-semibold text-[#202124]">
                  {jogo.nota_media !== null ? jogo.nota_media.toFixed(1) : "—"}
                  <span className="text-[13px] font-normal text-[#5f6368]"> / 10</span>
                </p>
                <span className="text-[11px] text-[#5f6368]">
                  {jogo.total_reviews} {jogo.total_reviews === 1 ? "review" : "reviews"}
                </span>
              </div>

              <div className="rounded-2xl border border-[#d2e3fc] bg-[#f8fbff] p-4">
                <span className="text-[12px] font-medium text-[#1967d2]">Crítica Especializada</span>
                <p className="mt-1 font-display text-[26px] font-semibold text-[#1967d2]">
                  {jogo.nota_media_critica !== null ? jogo.nota_media_critica.toFixed(1) : "—"}
                  <span className="text-[13px] font-normal text-[#5f6368]"> / 10</span>
                </p>
                <span className="text-[11px] text-[#5f6368]">
                  {jogo.total_reviews_critica} {jogo.total_reviews_critica === 1 ? "análise" : "análises"}
                </span>
              </div>

              <div className="rounded-2xl border border-[#ceead6] bg-[#f6fbf7] p-4">
                <span className="text-[12px] font-medium text-[#137333]">Usuários</span>
                <p className="mt-1 font-display text-[26px] font-semibold text-[#137333]">
                  {jogo.nota_media_usuarios !== null ? jogo.nota_media_usuarios.toFixed(1) : "—"}
                  <span className="text-[13px] font-normal text-[#5f6368]"> / 10</span>
                </p>
                <span className="text-[11px] text-[#5f6368]">
                  {jogo.total_reviews_usuarios} {jogo.total_reviews_usuarios === 1 ? "avaliação" : "avaliações"}
                </span>
              </div>
            </div>

            {/* Filtro + CTA */}
            <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-b border-[#e8eaed] pb-3">
              <div className="flex flex-wrap gap-1.5">
                {[
                  { id: "todas" as const, rotulo: `Todas (${jogo.total_reviews})` },
                  { id: "critica" as const, rotulo: `Crítica (${jogo.total_reviews_critica})` },
                  { id: "usuario" as const, rotulo: `Usuários (${jogo.total_reviews_usuarios})` },
                ].map((tab) => (
                  <button
                    key={tab.id}
                    type="button"
                    onClick={() => setFiltroAutor(tab.id)}
                    className={`rounded-full px-3.5 py-1.5 text-[12px] font-medium transition-colors ${
                      filtroAutor === tab.id
                        ? "bg-[#e8f0fe] text-[#1967d2]"
                        : "bg-[#f1f3f4] text-[#5f6368] hover:bg-[#e8eaed]"
                    }`}
                  >
                    {tab.rotulo}
                  </button>
                ))}
              </div>

              {!isAdmin && jogo.minha_review_id === null && (
                <button
                  type="button"
                  onClick={() => onAvaliar(jogo)}
                  className="rounded-full bg-[#1a73e8] px-4 py-1.5 text-[12px] font-medium text-white hover:bg-[#1557b0]"
                >
                  Avaliar este jogo
                </button>
              )}
            </div>

            {reviewsFiltradas.length === 0 ? (
              <div className="mt-6 rounded-2xl border border-dashed border-[#dadce0] bg-[#f8f9fa] p-8 text-center">
                <p className="text-[14px] font-medium text-[#202124]">
                  Nenhuma review nesta categoria ainda.
                </p>
                <p className="mt-1 text-[13px] text-[#5f6368]">
                  {isAdmin
                    ? "Aguarde avaliações da crítica especializada e dos usuários."
                    : "Seja o primeiro a compartilhar sua nota e opinião sobre este jogo!"}
                </p>
              </div>
            ) : (
              <div className="mt-4 space-y-3">
                {reviewsFiltradas.map((review) => (
                  <ReviewCard
                    key={review.id}
                    review={review}
                    usuarioAtual={usuario}
                    mostrarJogo={false}
                    podeExcluir={Boolean(
                      usuario && (review.usuario_id === usuario.id || usuario.tipo === "admin")
                    )}
                    excluindo={excluindoReviewId === review.id}
                    onExcluir={onExcluirReview}
                    onAtualizar={onAtualizar}
                  />
                ))}
              </div>
            )}
          </>
        ) : null}
      </div>
    </div>
  );
}
