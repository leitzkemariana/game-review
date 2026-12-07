"use client";

import { useState, type FormEvent } from "react";
import { FormField } from "@/components/FormField";
import { ApiError, criarReview, type Jogo, type Review } from "@/lib/api";
import { STATUS_JOGO, validarReviewForm } from "@/lib/validacoes";

interface NovaReviewModalProps {
  aberto: boolean;
  jogos: Jogo[];
  jogoInicialId?: number | null;
  onFechar: () => void;
  onCriada: (review: Review) => void;
}

export function NovaReviewModal({
  aberto,
  jogos,
  jogoInicialId = null,
  onFechar,
  onCriada,
}: NovaReviewModalProps) {
  const jogosDisponiveis = jogos.filter((j) => j.minha_review_id === null);
  const padraoId =
    jogoInicialId && jogosDisponiveis.some((j) => j.id === jogoInicialId)
      ? String(jogoInicialId)
      : jogosDisponiveis[0]
      ? String(jogosDisponiveis[0].id)
      : "";

  const [jogoId, setJogoId] = useState(padraoId);
  const [status, setStatus] = useState<string>(STATUS_JOGO[0]);
  const [nota, setNota] = useState("9.0");
  const [resumo, setResumo] = useState("");
  const [comentario, setComentario] = useState("");

  const [erros, setErros] = useState<Record<string, string>>({});
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);

  if (!aberto) return null;

  async function aoEnviar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErroGeral(null);

    const novosErros = validarReviewForm({
      jogo_id: jogoId,
      nota,
      status,
      resumo,
      comentario,
    });

    if (Object.keys(novosErros).length > 0) {
      setErros(novosErros);
      return;
    }

    setErros({});
    setSalvando(true);
    try {
      const nova = await criarReview({
        jogo_id: Number(jogoId),
        status,
        nota: Number(nota.replace(",", ".")),
        resumo: resumo.trim(),
        comentario: comentario.trim(),
      });
      onCriada(nova);
    } catch (err) {
      if (err instanceof ApiError) {
        if (Object.keys(err.erros).length > 0) setErros(err.erros);
        setErroGeral(err.message);
      } else {
        setErroGeral("Não foi possível salvar a review. Tente novamente.");
      }
    } finally {
      setSalvando(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#202124]/40 p-4 backdrop-blur-[2px]"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-nova-review-titulo"
    >
      <div className="max-h-[92vh] w-full max-w-[600px] overflow-y-auto rounded-[28px] bg-white p-6 shadow-[0_8px_28px_rgba(60,64,67,0.22)] sm:p-8">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2
              id="modal-nova-review-titulo"
              className="font-display text-[22px] font-normal text-[#202124]"
            >
              Publicar review
            </h2>
            <p className="mt-1 text-[13px] text-[#5f6368]">
              Escolha um jogo publicado no catálogo e compartilhe sua nota e análise.
            </p>
          </div>
          <button
            type="button"
            onClick={() => !salvando && onFechar()}
            className="rounded-full p-2 text-[#5f6368] hover:bg-[#f1f3f4] hover:text-[#202124]"
            aria-label="Fechar modal"
          >
            <svg className="h-5 w-5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>

        {jogosDisponiveis.length === 0 ? (
          <div className="mt-6 rounded-2xl bg-[#f8f9fa] p-6 text-center">
            <p className="text-[14px] font-medium text-[#202124]">
              {jogos.length === 0
                ? "Ainda não há jogos cadastrados no catálogo."
                : "Você já avaliou todos os jogos disponíveis!"}
            </p>
            <p className="mt-1 text-[13px] text-[#5f6368]">
              {jogos.length === 0
                ? "Peça para um administrador cadastrar jogos para que você possa avaliá-los."
                : "Assim que um administrador publicar novos jogos, eles aparecerão aqui."}
            </p>
            <button
              type="button"
              onClick={onFechar}
              className="mt-4 rounded-full bg-[#1a73e8] px-5 py-2 text-[13px] font-medium text-white hover:bg-[#1557b0]"
            >
              Entendi
            </button>
          </div>
        ) : (
          <>
            {erroGeral && (
              <div
                role="alert"
                className="mt-4 rounded-xl border border-[#fad2cf] bg-[#fce8e6] px-4 py-3 text-[13px] text-[#b3261e]"
              >
                {erroGeral}
              </div>
            )}

            <form onSubmit={aoEnviar} noValidate className="mt-5 space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                <div className="space-y-1.5 sm:col-span-2">
                  <label htmlFor="review_jogo_id" className="block text-[13px] font-medium text-[#3c4043]">
                    Jogo
                  </label>
                  <select
                    id="review_jogo_id"
                    value={jogoId}
                    onChange={(e) => setJogoId(e.target.value)}
                    disabled={salvando}
                    className={`w-full rounded-lg border bg-white px-3 py-2.5 text-[14px] text-[#202124] ${
                      erros.jogo_id
                        ? "border-[#d93025]"
                        : "border-[#dadce0] hover:border-[#bdc1c6] focus:border-[#1a73e8]"
                    }`}
                  >
                    {jogosDisponiveis.map((item) => (
                      <option key={item.id} value={String(item.id)}>
                        {item.titulo} ({item.ano_lancamento})
                      </option>
                    ))}
                  </select>
                  {erros.jogo_id && (
                    <p className="text-[12px] text-[#d93025]">{erros.jogo_id}</p>
                  )}
                </div>

                <div className="space-y-1.5">
                  <label htmlFor="review_status" className="block text-[13px] font-medium text-[#3c4043]">
                    Status
                  </label>
                  <select
                    id="review_status"
                    value={status}
                    onChange={(e) => setStatus(e.target.value)}
                    disabled={salvando}
                    className="w-full rounded-lg border border-[#dadce0] bg-white px-3 py-2.5 text-[14px] text-[#202124] hover:border-[#bdc1c6] focus:border-[#1a73e8]"
                  >
                    {STATUS_JOGO.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="rounded-xl bg-[#f8f9fa] p-4">
                <div className="flex items-center justify-between">
                  <label htmlFor="review_nota" className="text-[13px] font-medium text-[#3c4043]">
                    Sua nota (0 a 10)
                  </label>
                  <span className="rounded-full bg-[#e8f0fe] px-3 py-0.5 text-[14px] font-semibold text-[#1967d2]">
                    {Number(nota.replace(",", ".") || 0).toFixed(1)} / 10
                  </span>
                </div>
                <input
                  id="review_nota"
                  type="range"
                  min="0"
                  max="10"
                  step="0.5"
                  value={nota}
                  onChange={(e) => setNota(e.target.value)}
                  disabled={salvando}
                  className="mt-3 w-full cursor-pointer accent-[#1a73e8]"
                />
                {erros.nota && (
                  <p className="mt-1 text-[12px] text-[#d93025]">{erros.nota}</p>
                )}
              </div>

              <FormField
                id="review_resumo"
                label="Resumo da sua opinião"
                placeholder="Ex: Combate impecável e trilha sonora marcante"
                value={resumo}
                onChange={(e) => setResumo(e.target.value)}
                error={erros.resumo}
                disabled={salvando}
              />

              <div className="space-y-1.5">
                <label htmlFor="review_comentario" className="block text-[13px] font-medium text-[#3c4043]">
                  Análise completa
                </label>
                <textarea
                  id="review_comentario"
                  rows={4}
                  placeholder="Conte o que achou da jogabilidade, história, gráficos e desempenho..."
                  value={comentario}
                  onChange={(e) => setComentario(e.target.value)}
                  disabled={salvando}
                  className={`w-full rounded-lg border bg-white px-3.5 py-2.5 text-[14px] text-[#202124] placeholder:text-[#80868b] focus:outline-none ${
                    erros.comentario
                      ? "border-[#d93025] ring-1 ring-[#d93025]/20"
                      : "border-[#dadce0] hover:border-[#bdc1c6] focus:border-[#1a73e8] focus:ring-2 focus:ring-[#1a73e8]/15"
                  }`}
                />
                {erros.comentario && (
                  <p role="alert" className="text-[12px] text-[#d93025]">
                    {erros.comentario}
                  </p>
                )}
              </div>

              <div className="flex items-center justify-end gap-3 pt-3">
                <button
                  type="button"
                  onClick={() => !salvando && onFechar()}
                  disabled={salvando}
                  className="rounded-full px-5 py-2.5 text-[14px] font-medium text-[#5f6368] hover:bg-[#f1f3f4]"
                >
                  Cancelar
                </button>
                <button
                  type="submit"
                  disabled={salvando}
                  className="inline-flex items-center gap-2 rounded-full bg-[#1a73e8] px-6 py-2.5 text-[14px] font-medium text-white hover:bg-[#1557b0] disabled:opacity-65"
                >
                  {salvando && (
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                  )}
                  {salvando ? "Publicando..." : "Publicar review"}
                </button>
              </div>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
