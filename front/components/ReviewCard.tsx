"use client";

import { useState, type FormEvent } from "react";
import {
  alternarVotoReview,
  criarComentarioReview,
  excluirComentarioReview,
  type Review,
  type Usuario,
} from "@/lib/api";

interface ReviewCardProps {
  review: Review;
  usuarioAtual: Usuario | null;
  mostrarJogo?: boolean;
  podeExcluir: boolean;
  excluindo?: boolean;
  onExcluir: (reviewId: number) => void;
  onAtualizar: () => void;
}

function corNota(nota: number): string {
  if (nota >= 8.5) return "bg-[#e6f4ea] text-[#137333] border-[#ceead6]";
  if (nota >= 6.5) return "bg-[#e8f0fe] text-[#1967d2] border-[#d2e3fc]";
  if (nota >= 4.5) return "bg-[#fef7e0] text-[#b06000] border-[#feefc3]";
  return "bg-[#fce8e6] text-[#c5221f] border-[#fad2cf]";
}

function corStatus(status: string): string {
  switch (status) {
    case "Finalizado":
      return "bg-[#e6f4ea] text-[#137333]";
    case "Jogando":
      return "bg-[#e8f0fe] text-[#1967d2]";
    case "Quero jogar":
      return "bg-[#fef7e0] text-[#b06000]";
    default:
      return "bg-[#f1f3f4] text-[#5f6368]";
  }
}

function formatarData(iso: string | null): string {
  if (!iso) return "";
  const data = new Date(iso);
  if (Number.isNaN(data.getTime())) return "";
  return new Intl.DateTimeFormat("pt-BR", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(data);
}

export function ReviewCard({
  review,
  usuarioAtual,
  mostrarJogo = true,
  podeExcluir,
  excluindo = false,
  onExcluir,
  onAtualizar,
}: ReviewCardProps) {
  const [expandido, setExpandido] = useState(false);
  const [comentariosAbertos, setComentariosAbertos] = useState(false);
  const [novoComentario, setNovoComentario] = useState("");
  const [enviandoComentario, setEnviandoComentario] = useState(false);
  const [erroComentario, setErroComentario] = useState<string | null>(null);
  const [votando, setVotando] = useState(false);
  const [excluindoComId, setExcluindoComId] = useState<number | null>(null);

  const autorNome = review.autor?.nome || "Usuário";
  const autorHandle = review.autor?.username ? `@${review.autor.username}` : "";
  const isCritica = review.autor?.tipo === "critica";
  const isAdmin = usuarioAtual?.tipo === "admin";
  const iniciais = autorNome
    .split(" ")
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("");

  async function aoAlternarVoto() {
    setVotando(true);
    try {
      await alternarVotoReview(review.id);
      onAtualizar();
    } finally {
      setVotando(false);
    }
  }

  async function aoEnviarComentario(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErroComentario(null);
    const limpo = novoComentario.trim();
    if (limpo.length < 2) {
      setErroComentario("Escreva pelo menos 2 caracteres.");
      return;
    }

    setEnviandoComentario(true);
    try {
      await criarComentarioReview(review.id, limpo);
      setNovoComentario("");
      onAtualizar();
    } catch (err) {
      setErroComentario(
        err instanceof Error ? err.message : "Erro ao enviar comentário."
      );
    } finally {
      setEnviandoComentario(false);
    }
  }

  async function aoExcluirComentario(comentarioId: number) {
    setExcluindoComId(comentarioId);
    try {
      await excluirComentarioReview(comentarioId);
      onAtualizar();
    } finally {
      setExcluindoComId(null);
    }
  }

  return (
    <article
      className={`flex flex-col justify-between rounded-2xl border p-5 transition-all hover:shadow-[0_1px_3px_rgba(60,64,67,0.12)] ${
        isCritica
          ? "border-[#c2e7ff] bg-[#f8fbff]"
          : "border-[#dadce0] bg-white"
      }`}
    >
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            {mostrarJogo && review.jogo && (
              <h3 className="truncate font-display text-[16px] font-medium text-[#202124]">
                {review.jogo.titulo}
              </h3>
            )}

            <div className={`${mostrarJogo && review.jogo ? "mt-1.5" : ""} flex flex-wrap items-center gap-1.5`}>
              {isCritica ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#1a73e8] px-2.5 py-0.5 text-[11px] font-medium text-white">
                  <svg className="h-3 w-3" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
                    <path
                      fillRule="evenodd"
                      d="M6.267 3.455a3.066 3.066 0 001.745-.723 3.066 3.066 0 013.976 0 3.066 3.066 0 001.745.723 3.066 3.066 0 012.812 2.812c.051.643.304 1.254.723 1.745a3.066 3.066 0 010 3.976 3.066 3.066 0 00-.723 1.745 3.066 3.066 0 01-2.812 2.812 3.066 3.066 0 00-1.745.723 3.066 3.066 0 01-3.976 0 3.066 3.066 0 00-1.745-.723 3.066 3.066 0 01-2.812-2.812 3.066 3.066 0 00-.723-1.745 3.066 3.066 0 010-3.976 3.066 3.066 0 00.723-1.745 3.066 3.066 0 012.812-2.812zm7.44 5.252a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                      clipRule="evenodd"
                    />
                  </svg>
                  Crítica Especializada
                </span>
              ) : (
                <span className="rounded-full bg-[#f1f3f4] px-2.5 py-0.5 text-[11px] font-medium text-[#5f6368]">
                  Usuário
                </span>
              )}

              {mostrarJogo &&
                review.jogo &&
                review.jogo.generos.slice(0, 2).map((g) => (
                  <span
                    key={g}
                    className="rounded-full bg-[#e8f0fe] px-2.5 py-0.5 text-[11px] font-medium text-[#1967d2]"
                  >
                    {g}
                  </span>
                ))}

              <span
                className={`rounded-full px-2.5 py-0.5 text-[11px] font-medium ${corStatus(
                  review.status
                )}`}
              >
                {review.status}
              </span>
            </div>
          </div>

          <div
            className={`inline-flex shrink-0 items-center gap-1 rounded-xl border px-2.5 py-1.5 text-[14px] font-semibold ${corNota(
              review.nota
            )}`}
            title={`Nota ${review.nota.toFixed(1)} de 10`}
          >
            <svg className="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
              <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
            </svg>
            <span>{review.nota.toFixed(1)}</span>
          </div>
        </div>

        <p className="mt-3 text-[14px] font-medium leading-5 text-[#202124]">
          {review.resumo}
        </p>

        <p
          className={`mt-1.5 text-[13px] leading-5 text-[#5f6368] whitespace-pre-line ${
            expandido ? "" : "line-clamp-3"
          }`}
        >
          {review.comentario}
        </p>

        {review.comentario.length > 150 && (
          <button
            type="button"
            onClick={() => setExpandido((prev) => !prev)}
            className="mt-1.5 text-[12px] font-medium text-[#1a73e8] hover:underline"
          >
            {expandido ? "Mostrar menos" : "Ler análise completa"}
          </button>
        )}
      </div>

      {/* Barra de interações: Voto Útil (VotoReview) e Comentários (ComentarioReview) */}
      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#e8eaed] pt-3">
        <div className="flex min-w-0 items-center gap-2.5">
          <div
            className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold ${
              isCritica
                ? "bg-[#1a73e8] text-white"
                : "bg-[#e8f0fe] text-[#1967d2]"
            }`}
          >
            {iniciais || "U"}
          </div>
          <div className="min-w-0">
            <p className="truncate text-[12px] font-medium text-[#3c4043]">
              {autorNome}{" "}
              {autorHandle && (
                <span className="font-normal text-[#5f6368]">{autorHandle}</span>
              )}
            </p>
            {review.criado_em && (
              <p className="text-[11px] text-[#80868b]">{formatarData(review.criado_em)}</p>
            )}
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => void aoAlternarVoto()}
            disabled={votando}
            className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-medium transition-colors ${
              review.usuario_votou_util
                ? "border-[#d2e3fc] bg-[#e8f0fe] text-[#1967d2]"
                : "border-[#dadce0] bg-white text-[#5f6368] hover:bg-[#f1f3f4]"
            }`}
          >
            <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M14 9V5a3 3 0 00-3-3l-4 9v11h11.28a2 2 0 002-1.7l1.38-9a2 2 0 00-2-2.3H14z" />
              <path d="M7 22H4a2 2 0 01-2-2v-7a2 2 0 012-2h3" />
            </svg>
            Útil ({review.votos_uteis})
          </button>

          <button
            type="button"
            onClick={() => setComentariosAbertos((prev) => !prev)}
            className="inline-flex items-center gap-1 rounded-full border border-[#dadce0] bg-white px-2.5 py-1 text-[11px] font-medium text-[#5f6368] transition-colors hover:bg-[#f1f3f4]"
          >
            <svg className="h-3.5 w-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <path d="M21 15a2 2 0 01-2 2H7l-4 4V5a2 2 0 012-2h14a2 2 0 012 2z" />
            </svg>
            {review.total_comentarios}
          </button>

          {podeExcluir && (
            <button
              type="button"
              onClick={() => onExcluir(review.id)}
              disabled={excluindo}
              className="rounded-full px-2.5 py-1 text-[11px] font-medium text-[#5f6368] transition-colors hover:bg-[#fce8e6] hover:text-[#c5221f] disabled:opacity-50"
            >
              {excluindo ? "..." : "Excluir"}
            </button>
          )}
        </div>
      </div>

      {/* Seção expansível de comentários */}
      {comentariosAbertos && (
        <div className="mt-3 space-y-2.5 border-t border-[#e8eaed] pt-3">
          {review.comentarios.length === 0 ? (
            <p className="text-[12px] text-[#5f6368]">
              Nenhum comentário ainda. Participe da discussão!
            </p>
          ) : (
            <div className="space-y-2">
              {review.comentarios.map((com) => {
                const podeDelCom = Boolean(
                  usuarioAtual && (com.usuario_id === usuarioAtual.id || isAdmin)
                );
                return (
                  <div
                    key={com.id}
                    className="rounded-xl bg-[#f8f9fa] px-3 py-2 text-[12px]"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-medium text-[#202124]">
                        {com.autor?.nome || "Usuário"}{" "}
                        {com.autor?.username && (
                          <span className="font-normal text-[#5f6368]">
                            @{com.autor.username}
                          </span>
                        )}
                      </span>
                      {podeDelCom && (
                        <button
                          type="button"
                          onClick={() => void aoExcluirComentario(com.id)}
                          disabled={excluindoComId === com.id}
                          className="text-[11px] text-[#5f6368] hover:text-[#c5221f]"
                        >
                          {excluindoComId === com.id ? "..." : "Remover"}
                        </button>
                      )}
                    </div>
                    <p className="mt-1 text-[#3c4043]">{com.conteudo}</p>
                  </div>
                );
              })}
            </div>
          )}

          <form onSubmit={aoEnviarComentario} className="flex gap-2 pt-1">
            <input
              type="text"
              value={novoComentario}
              onChange={(e) => setNovoComentario(e.target.value)}
              placeholder="Escreva um comentário..."
              disabled={enviandoComentario}
              className="flex-1 rounded-full border border-[#dadce0] bg-white px-3.5 py-1.5 text-[12px] text-[#202124] placeholder:text-[#80868b] focus:border-[#1a73e8] focus:outline-none"
            />
            <button
              type="submit"
              disabled={enviandoComentario}
              className="rounded-full bg-[#1a73e8] px-3.5 py-1.5 text-[12px] font-medium text-white hover:bg-[#1557b0] disabled:opacity-60"
            >
              {enviandoComentario ? "..." : "Enviar"}
            </button>
          </form>
          {erroComentario && (
            <p className="text-[11px] text-[#d93025]">{erroComentario}</p>
          )}
        </div>
      )}
    </article>
  );
}
