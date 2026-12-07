"use client";

import { useState, type FormEvent } from "react";
import { FormField } from "@/components/FormField";
import {
  ApiError,
  atualizarJogo,
  criarJogo,
  type Desenvolvedora,
  type Genero,
  type Jogo,
  type Plataforma,
} from "@/lib/api";
import { validarJogoForm } from "@/lib/validacoes";

interface JogoModalProps {
  aberto: boolean;
  jogoEdicao: Jogo | null;
  desenvolvedoras: Desenvolvedora[];
  generos: Genero[];
  plataformas: Plataforma[];
  onFechar: () => void;
  onSalvo: () => void;
}

export function JogoModal({
  aberto,
  jogoEdicao,
  desenvolvedoras,
  generos,
  plataformas,
  onFechar,
  onSalvo,
}: JogoModalProps) {
  const [titulo, setTitulo] = useState(jogoEdicao?.titulo ?? "");
  const [desenvolvedora, setDesenvolvedora] = useState(
    jogoEdicao?.desenvolvedora?.nome ?? ""
  );
  const [anoLancamento, setAnoLancamento] = useState(
    jogoEdicao ? String(jogoEdicao.ano_lancamento) : String(new Date().getFullYear())
  );
  const [generoIds, setGeneroIds] = useState<number[]>(
    jogoEdicao
      ? jogoEdicao.generos.map((g) => g.id)
      : generos[0]
      ? [generos[0].id]
      : []
  );
  const [plataformaIds, setPlataformaIds] = useState<number[]>(
    jogoEdicao
      ? jogoEdicao.plataformas.map((p) => p.id)
      : plataformas[0]
      ? [plataformas[0].id]
      : []
  );
  const [sinopse, setSinopse] = useState(jogoEdicao?.sinopse ?? "");
  const [capaUrl, setCapaUrl] = useState(jogoEdicao?.capa_url ?? "");

  const [erros, setErros] = useState<Record<string, string>>({});
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);

  if (!aberto) return null;

  function alternarItem(lista: number[], id: number, setter: (v: number[]) => void) {
    if (lista.includes(id)) {
      setter(lista.filter((item) => item !== id));
    } else {
      setter([...lista, id]);
    }
  }

  async function aoEnviar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErroGeral(null);

    const novosErros = validarJogoForm({
      titulo,
      desenvolvedora,
      ano_lancamento: anoLancamento,
      genero_ids: generoIds,
      plataforma_ids: plataformaIds,
      sinopse,
      capa_url: capaUrl,
    });

    if (Object.keys(novosErros).length > 0) {
      setErros(novosErros);
      return;
    }

    setErros({});
    setSalvando(true);
    try {
      const payload = {
        titulo: titulo.trim(),
        desenvolvedora: desenvolvedora.trim(),
        ano_lancamento: Number(anoLancamento),
        genero_ids: generoIds,
        plataforma_ids: plataformaIds,
        sinopse: sinopse.trim(),
        capa_url: capaUrl.trim() || undefined,
      };
      if (jogoEdicao) {
        await atualizarJogo(jogoEdicao.id, payload);
      } else {
        await criarJogo(payload);
      }
      onSalvo();
    } catch (err) {
      if (err instanceof ApiError) {
        if (Object.keys(err.erros).length > 0) setErros(err.erros);
        setErroGeral(err.message);
      } else {
        setErroGeral("Não foi possível salvar o jogo. Tente novamente.");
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
      aria-labelledby="modal-jogo-titulo"
    >
      <div className="max-h-[92vh] w-full max-w-[650px] overflow-y-auto rounded-[28px] bg-white p-6 shadow-[0_8px_28px_rgba(60,64,67,0.22)] sm:p-8">
        <div className="flex items-start justify-between gap-4">
          <div>
            <h2
              id="modal-jogo-titulo"
              className="font-display text-[22px] font-normal text-[#202124]"
            >
              {jogoEdicao ? "Editar jogo" : "Cadastrar novo jogo"}
            </h2>
            <p className="mt-1 text-[13px] text-[#5f6368]">
              Selecione a desenvolvedora, um ou mais gêneros e plataformas para publicar no catálogo.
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

        {erroGeral && (
          <div
            role="alert"
            className="mt-4 rounded-xl border border-[#fad2cf] bg-[#fce8e6] px-4 py-3 text-[13px] text-[#b3261e]"
          >
            {erroGeral}
          </div>
        )}

        <form onSubmit={aoEnviar} noValidate className="mt-5 space-y-4">
          <FormField
            id="jogo_titulo"
            label="Título do jogo"
            placeholder="Ex: Elden Ring, Baldur's Gate 3, Hades II"
            value={titulo}
            onChange={(e) => setTitulo(e.target.value)}
            error={erros.titulo}
            disabled={salvando}
          />

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <FormField
                id="jogo_desenvolvedora"
                label="Desenvolvedora"
                list="lista-desenvolvedoras"
                placeholder="Escolha ou digite uma nova..."
                value={desenvolvedora}
                onChange={(e) => setDesenvolvedora(e.target.value)}
                error={erros.desenvolvedora}
                helperText="Se não existir, será cadastrada automaticamente."
                disabled={salvando}
              />
              <datalist id="lista-desenvolvedoras">
                {desenvolvedoras.map((d) => (
                  <option key={d.id} value={d.nome} />
                ))}
              </datalist>
            </div>

            <FormField
              id="jogo_ano"
              type="number"
              label="Ano de lançamento"
              placeholder="2025"
              value={anoLancamento}
              onChange={(e) => setAnoLancamento(e.target.value)}
              error={erros.ano_lancamento}
              disabled={salvando}
            />
          </div>

          {/* Multi-seleção de Gêneros (N:N) */}
          <div className="space-y-1.5">
            <span className="block text-[13px] font-medium text-[#3c4043]">
              Gêneros ({generoIds.length} selecionado{generoIds.length === 1 ? "" : "s"})
            </span>
            <div className="flex flex-wrap gap-1.5 rounded-xl border border-[#dadce0] bg-[#f8f9fa] p-3">
              {generos.map((g) => {
                const ativo = generoIds.includes(g.id);
                return (
                  <button
                    key={g.id}
                    type="button"
                    disabled={salvando}
                    onClick={() => alternarItem(generoIds, g.id, setGeneroIds)}
                    className={`rounded-full px-3 py-1 text-[12px] font-medium transition-colors ${
                      ativo
                        ? "bg-[#1a73e8] text-white"
                        : "border border-[#dadce0] bg-white text-[#3c4043] hover:bg-[#e8f0fe]"
                    }`}
                  >
                    {g.nome}
                  </button>
                );
              })}
            </div>
            {erros.generos && (
              <p role="alert" className="text-[12px] text-[#d93025]">
                {erros.generos}
              </p>
            )}
          </div>

          {/* Multi-seleção de Plataformas (N:N) */}
          <div className="space-y-1.5">
            <span className="block text-[13px] font-medium text-[#3c4043]">
              Plataformas ({plataformaIds.length} selecionada{plataformaIds.length === 1 ? "" : "s"})
            </span>
            <div className="flex flex-wrap gap-1.5 rounded-xl border border-[#dadce0] bg-[#f8f9fa] p-3">
              {plataformas.map((p) => {
                const ativo = plataformaIds.includes(p.id);
                return (
                  <button
                    key={p.id}
                    type="button"
                    disabled={salvando}
                    onClick={() => alternarItem(plataformaIds, p.id, setPlataformaIds)}
                    className={`rounded-full px-3 py-1 text-[12px] font-medium transition-colors ${
                      ativo
                        ? "bg-[#1e8e3e] text-white"
                        : "border border-[#dadce0] bg-white text-[#3c4043] hover:bg-[#e6f4ea]"
                    }`}
                  >
                    {p.nome}
                  </button>
                );
              })}
            </div>
            {erros.plataformas && (
              <p role="alert" className="text-[12px] text-[#d93025]">
                {erros.plataformas}
              </p>
            )}
          </div>

          <FormField
            id="jogo_capa"
            type="url"
            label="URL da capa (opcional)"
            placeholder="https://exemplo.com/capa.jpg"
            value={capaUrl}
            onChange={(e) => setCapaUrl(e.target.value)}
            error={erros.capa_url}
            helperText="Deixe em branco para usar a capa minimalista padrão."
            disabled={salvando}
          />

          <div className="space-y-1.5">
            <label htmlFor="jogo_sinopse" className="block text-[13px] font-medium text-[#3c4043]">
              Sinopse
            </label>
            <textarea
              id="jogo_sinopse"
              rows={4}
              placeholder="Descreva a proposta, história e destaques do jogo..."
              value={sinopse}
              onChange={(e) => setSinopse(e.target.value)}
              disabled={salvando}
              className={`w-full rounded-lg border bg-white px-3.5 py-2.5 text-[14px] text-[#202124] placeholder:text-[#80868b] focus:outline-none ${
                erros.sinopse
                  ? "border-[#d93025] ring-1 ring-[#d93025]/20"
                  : "border-[#dadce0] hover:border-[#bdc1c6] focus:border-[#1a73e8] focus:ring-2 focus:ring-[#1a73e8]/15"
              }`}
            />
            {erros.sinopse && (
              <p role="alert" className="text-[12px] text-[#d93025]">
                {erros.sinopse}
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
              {salvando
                ? "Salvando..."
                : jogoEdicao
                ? "Salvar alterações"
                : "Publicar jogo"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
