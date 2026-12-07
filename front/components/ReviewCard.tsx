"use client";

import { useState } from "react";
import type { Review } from "@/lib/api";

interface ReviewCardProps {
  review: Review;
  mostrarJogo?: boolean;
  podeExcluir: boolean;
  excluindo?: boolean;
  onExcluir: (reviewId: number) => void;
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
  mostrarJogo = true,
  podeExcluir,
  excluindo = false,
  onExcluir,
}: ReviewCardProps) {
  const [expandido, setExpandido] = useState(false);

  const autorNome = review.autor?.nome || "Usuário";
  const autorHandle = review.autor?.username ? `@${review.autor.username}` : "";
  const isCritica = review.autor?.tipo === "critica";
  const iniciais = autorNome
    .split(" ")
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase() || "")
    .join("");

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

              {mostrarJogo && review.jogo && (
                <>
                  <span className="rounded-full bg-[#f1f3f4] px-2.5 py-0.5 text-[11px] font-medium text-[#3c4043]">
                    {review.jogo.plataforma}
                  </span>
                  <span className="rounded-full bg-[#f1f3f4] px-2.5 py-0.5 text-[11px] font-medium text-[#3c4043]">
                    {review.jogo.genero}
                  </span>
                </>
              )}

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

      <div className="mt-4 flex items-center justify-between gap-2 border-t border-[#e8eaed] pt-3">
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

        {podeExcluir && (
          <button
            type="button"
            onClick={() => onExcluir(review.id)}
            disabled={excluindo}
            className="rounded-full px-2.5 py-1 text-[12px] font-medium text-[#5f6368] transition-colors hover:bg-[#fce8e6] hover:text-[#c5221f] disabled:opacity-50"
          >
            {excluindo ? "Excluindo..." : "Excluir"}
          </button>
        )}
      </div>
    </article>
  );
}
