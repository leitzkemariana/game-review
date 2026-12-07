"use client";

import type { Jogo, TipoUsuario } from "@/lib/api";

interface JogoCardProps {
  jogo: Jogo;
  tipoUsuario: TipoUsuario;
  excluindo?: boolean;
  onVerDetalhes: (jogo: Jogo) => void;
  onAvaliar: (jogo: Jogo) => void;
  onEditar: (jogo: Jogo) => void;
  onExcluir: (jogo: Jogo) => void;
}

function corNota(nota: number | null): string {
  if (nota === null) return "bg-[#f1f3f4] text-[#5f6368] border-[#e0e3e7]";
  if (nota >= 8.5) return "bg-[#e6f4ea] text-[#137333] border-[#ceead6]";
  if (nota >= 6.5) return "bg-[#e8f0fe] text-[#1967d2] border-[#d2e3fc]";
  if (nota >= 4.5) return "bg-[#fef7e0] text-[#b06000] border-[#feefc3]";
  return "bg-[#fce8e6] text-[#c5221f] border-[#fad2cf]";
}

export function JogoCard({
  jogo,
  tipoUsuario,
  excluindo = false,
  onVerDetalhes,
  onAvaliar,
  onEditar,
  onExcluir,
}: JogoCardProps) {
  const isAdmin = tipoUsuario === "admin";
  const jaAvaliou = jogo.minha_review_id !== null;
  const nomeDev = jogo.desenvolvedora?.nome || "Desenvolvedora não informada";

  return (
    <article className="flex flex-col justify-between overflow-hidden rounded-2xl border border-[#dadce0] bg-white transition-all hover:border-[#bdc1c6] hover:shadow-[0_1px_3px_rgba(60,64,67,0.12),0_4px_10px_rgba(60,64,67,0.06)]">
      <div>
        {jogo.capa_url ? (
          <div className="relative h-36 w-full overflow-hidden bg-[#f1f3f4]">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img
              src={jogo.capa_url}
              alt={`Capa de ${jogo.titulo}`}
              className="h-full w-full object-cover"
            />
          </div>
        ) : (
          <div className="flex h-20 items-center justify-between bg-gradient-to-r from-[#f0f4f9] via-[#e8f0fe] to-[#f8f9fa] px-5">
            <span className="font-display text-[28px] font-semibold tracking-tight text-[#1a73e8]/30 select-none">
              {jogo.titulo.slice(0, 2).toUpperCase()}
            </span>
            <span className="rounded-full bg-white/90 px-2.5 py-0.5 text-[11px] font-medium text-[#5f6368] shadow-xs">
              {jogo.ano_lancamento}
            </span>
          </div>
        )}

        <div className="p-5">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <button
                type="button"
                onClick={() => onVerDetalhes(jogo)}
                className="block max-w-full truncate text-left font-display text-[17px] font-medium text-[#202124] hover:text-[#1a73e8]"
              >
                {jogo.titulo}
              </button>
              <p className="mt-0.5 truncate text-[12px] text-[#5f6368]">
                {nomeDev} • {jogo.ano_lancamento}
              </p>
            </div>

            <div
              className={`inline-flex shrink-0 items-center gap-1 rounded-xl border px-2.5 py-1.5 text-[14px] font-semibold ${corNota(
                jogo.nota_media
              )}`}
              title="Nota média geral"
            >
              <svg className="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true">
                <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
              </svg>
              <span>{jogo.nota_media !== null ? jogo.nota_media.toFixed(1) : "—"}</span>
            </div>
          </div>

          {/* Chips de múltiplos gêneros e plataformas */}
          <div className="mt-2.5 flex flex-wrap gap-1.5">
            {jogo.generos.map((g) => (
              <span
                key={`g-${g.id}`}
                className="rounded-full bg-[#e8f0fe] px-2.5 py-0.5 text-[11px] font-medium text-[#1967d2]"
              >
                {g.nome}
              </span>
            ))}
            {jogo.plataformas.map((p) => (
              <span
                key={`p-${p.id}`}
                className="rounded-full bg-[#f1f3f4] px-2.5 py-0.5 text-[11px] font-medium text-[#3c4043]"
              >
                {p.nome}
              </span>
            ))}
          </div>

          <p className="mt-3 line-clamp-2 text-[13px] leading-5 text-[#5f6368]">
            {jogo.sinopse}
          </p>

          <div className="mt-4 grid grid-cols-2 gap-2 rounded-xl bg-[#f8f9fa] p-2.5 text-[12px]">
            <div className="flex items-center justify-between rounded-lg bg-white px-2.5 py-1.5">
              <span className="text-[#5f6368]">Crítica</span>
              <span className="font-semibold text-[#1967d2]">
                {jogo.nota_media_critica !== null
                  ? jogo.nota_media_critica.toFixed(1)
                  : "—"}
              </span>
            </div>
            <div className="flex items-center justify-between rounded-lg bg-white px-2.5 py-1.5">
              <span className="text-[#5f6368]">Usuários</span>
              <span className="font-semibold text-[#137333]">
                {jogo.nota_media_usuarios !== null
                  ? jogo.nota_media_usuarios.toFixed(1)
                  : "—"}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between gap-2 border-t border-[#f1f3f4] px-5 py-3">
        <button
          type="button"
          onClick={() => onVerDetalhes(jogo)}
          className="rounded-full px-3 py-1.5 text-[12px] font-medium text-[#1a73e8] transition-colors hover:bg-[#e8f0fe]"
        >
          Ver reviews ({jogo.total_reviews})
        </button>

        {isAdmin ? (
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => onEditar(jogo)}
              className="rounded-full px-3 py-1.5 text-[12px] font-medium text-[#3c4043] transition-colors hover:bg-[#f1f3f4]"
            >
              Editar
            </button>
            <button
              type="button"
              onClick={() => onExcluir(jogo)}
              disabled={excluindo}
              className="rounded-full px-3 py-1.5 text-[12px] font-medium text-[#5f6368] transition-colors hover:bg-[#fce8e6] hover:text-[#c5221f] disabled:opacity-50"
            >
              {excluindo ? "Excluindo..." : "Excluir"}
            </button>
          </div>
        ) : jaAvaliou ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-[#e6f4ea] px-3 py-1 text-[12px] font-medium text-[#137333]">
            <svg className="h-3.5 w-3.5" viewBox="0 0 20 20" fill="currentColor">
              <path
                fillRule="evenodd"
                d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z"
                clipRule="evenodd"
              />
            </svg>
            Avaliado
          </span>
        ) : (
          <button
            type="button"
            onClick={() => onAvaliar(jogo)}
            className="rounded-full bg-[#1a73e8] px-4 py-1.5 text-[12px] font-medium text-white transition-colors hover:bg-[#1557b0]"
          >
            Avaliar
          </button>
        )}
      </div>
    </article>
  );
}
