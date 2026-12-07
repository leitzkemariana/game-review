"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BrandLogo } from "@/components/BrandLogo";
import { FormField } from "@/components/FormField";
import { ApiError, fazerLogin, obterToken, salvarSessao } from "@/lib/api";
import { validarIdentificadorLogin } from "@/lib/validacoes";

export default function LoginPage() {
  const router = useRouter();

  const [identificador, setIdentificador] = useState("");
  const [senha, setSenha] = useState("");
  const [mostrarSenha, setMostrarSenha] = useState(false);
  const [manterConectado, setManterConectado] = useState(true);

  const [tocados, setTocados] = useState<Record<string, boolean>>({});
  const [erros, setErros] = useState<Record<string, string>>({});
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    if (obterToken()) {
      router.replace("/dashboard");
    }
  }, [router]);

  function validarCampo(campo: "identificador" | "senha", valor: string): string | null {
    if (campo === "identificador") {
      return validarIdentificadorLogin(valor);
    }
    if (!valor) {
      return "Informe sua senha.";
    }
    return null;
  }

  function aoAlterarCampo(campo: "identificador" | "senha", valor: string) {
    if (campo === "identificador") setIdentificador(valor);
    else setSenha(valor);

    setErroGeral(null);
    if (tocados[campo]) {
      const msg = validarCampo(campo, valor);
      setErros((prev) => {
        const proximo = { ...prev };
        if (msg) proximo[campo] = msg;
        else delete proximo[campo];
        return proximo;
      });
    }
  }

  function aoSairDoCampo(campo: "identificador" | "senha", valor: string) {
    setTocados((prev) => ({ ...prev, [campo]: true }));
    const msg = validarCampo(campo, valor);
    setErros((prev) => {
      const proximo = { ...prev };
      if (msg) proximo[campo] = msg;
      else delete proximo[campo];
      return proximo;
    });
  }

  async function aoEnviar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErroGeral(null);
    setTocados({ identificador: true, senha: true });

    const novosErros: Record<string, string> = {};
    const erroId = validarCampo("identificador", identificador);
    const erroSenha = validarCampo("senha", senha);
    if (erroId) novosErros.identificador = erroId;
    if (erroSenha) novosErros.senha = erroSenha;

    if (Object.keys(novosErros).length > 0) {
      setErros(novosErros);
      return;
    }

    setErros({});
    setEnviando(true);
    try {
      const auth = await fazerLogin({
        identificador: identificador.trim(),
        senha,
      });
      salvarSessao(auth, manterConectado);
      router.replace("/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        if (Object.keys(err.erros).length > 0) {
          setErros(err.erros);
        }
        setErroGeral(err.message);
      } else {
        setErroGeral("Não foi possível concluir o login. Tente novamente.");
      }
    } finally {
      setEnviando(false);
    }
  }

  return (
    <main className="flex flex-1 flex-col items-center justify-center bg-[#f0f4f9] px-4 py-10">
      <div className="w-full max-w-[900px]">
        <section className="rounded-[28px] bg-white p-8 shadow-[0_1px_2px_rgba(60,64,67,0.12),0_2px_6px_rgba(60,64,67,0.06)] sm:p-11">
          <div className="grid grid-cols-1 gap-8 md:grid-cols-12 md:gap-10">
            {/* Coluna esquerda estilo Google Account */}
            <div className="flex flex-col justify-between md:col-span-5">
              <div>
                <BrandLogo size="md" />
                <h1 className="mt-6 font-display text-[30px] font-normal leading-tight tracking-[-0.02em] text-[#202124]">
                  Fazer login
                </h1>
                <p className="mt-3 text-[15px] leading-6 text-[#5f6368]">
                  Use sua conta do GameReview para acessar seu painel, avaliar jogos e acompanhar notas da comunidade.
                </p>
              </div>

              <div className="mt-8 hidden rounded-2xl bg-[#f8f9fa] p-4 md:block">
                <p className="text-[12px] font-medium uppercase tracking-wider text-[#5f6368]">
                  Por que usar o GameReview?
                </p>
                <ul className="mt-2.5 space-y-2 text-[13px] text-[#3c4043]">
                  <li className="flex items-center gap-2">
                    <span className="h-1.5 w-1.5 rounded-full bg-[#4285F4]" />
                    Organize jogos finalizados, em andamento e wishlist
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="h-1.5 w-1.5 rounded-full bg-[#34A853]" />
                    Dê notas de 0 a 10 e escreva análises completas
                  </li>
                  <li className="flex items-center gap-2">
                    <span className="h-1.5 w-1.5 rounded-full bg-[#FBBC04]" />
                    Descubra reviews da comunidade com busca instantânea
                  </li>
                </ul>
              </div>
            </div>

            {/* Coluna direita: formulário */}
            <div className="md:col-span-7 md:pt-8">
              {erroGeral && (
                <div
                  role="alert"
                  className="mb-5 flex items-start gap-2.5 rounded-xl border border-[#fad2cf] bg-[#fce8e6] px-4 py-3 text-[13px] text-[#b3261e]"
                >
                  <svg
                    className="mt-0.5 h-4 w-4 shrink-0"
                    viewBox="0 0 20 20"
                    fill="currentColor"
                    aria-hidden="true"
                  >
                    <path
                      fillRule="evenodd"
                      d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z"
                      clipRule="evenodd"
                    />
                  </svg>
                  <span>{erroGeral}</span>
                </div>
              )}

              <form onSubmit={aoEnviar} noValidate className="space-y-5">
                <FormField
                  id="identificador"
                  name="identificador"
                  type="text"
                  label="E-mail ou nome de usuário"
                  placeholder="voce@exemplo.com ou @usuario"
                  autoComplete="username"
                  value={identificador}
                  onChange={(e) => aoAlterarCampo("identificador", e.target.value)}
                  onBlur={(e) => aoSairDoCampo("identificador", e.target.value)}
                  error={erros.identificador}
                  disabled={enviando}
                />

                <FormField
                  id="senha"
                  name="senha"
                  type={mostrarSenha ? "text" : "password"}
                  label="Senha"
                  placeholder="Digite sua senha"
                  autoComplete="current-password"
                  value={senha}
                  onChange={(e) => aoAlterarCampo("senha", e.target.value)}
                  onBlur={(e) => aoSairDoCampo("senha", e.target.value)}
                  error={erros.senha}
                  disabled={enviando}
                  rightAdornment={
                    <button
                      type="button"
                      onClick={() => setMostrarSenha((prev) => !prev)}
                      className="rounded-full p-1.5 text-[#5f6368] transition-colors hover:bg-[#f1f3f4] hover:text-[#202124]"
                      aria-label={mostrarSenha ? "Ocultar senha" : "Mostrar senha"}
                    >
                      {mostrarSenha ? (
                        <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <path d="M17.94 17.94A10.07 10.07 0 0112 20c-7 0-11-8-11-8a18.45 18.45 0 015.06-5.94M9.9 4.24A9.12 9.12 0 0112 4c7 0 11 8 11 8a18.5 18.5 0 01-2.16 3.19m-6.72-1.07a3 3 0 11-4.24-4.24" />
                          <line x1="1" y1="1" x2="23" y2="23" />
                        </svg>
                      ) : (
                        <svg className="h-4 w-4" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                          <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
                          <circle cx="12" cy="12" r="3" />
                        </svg>
                      )}
                    </button>
                  }
                />

                <div className="flex items-center justify-between pt-1">
                  <label className="inline-flex cursor-pointer items-center gap-2.5 text-[13px] text-[#3c4043] select-none">
                    <input
                      type="checkbox"
                      checked={manterConectado}
                      onChange={(e) => setManterConectado(e.target.checked)}
                      className="h-4 w-4 rounded border-[#dadce0] accent-[#1a73e8]"
                    />
                    Manter conectado neste dispositivo
                  </label>
                </div>

                <div className="flex flex-col-reverse items-center justify-between gap-4 pt-4 sm:flex-row">
                  <Link
                    href="/registro"
                    className="rounded-full px-3 py-2 text-[14px] font-medium text-[#1a73e8] transition-colors hover:bg-[#e8f0fe]"
                  >
                    Criar conta
                  </Link>

                  <button
                    type="submit"
                    disabled={enviando}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#1a73e8] px-7 py-2.5 text-[14px] font-medium text-white transition-all hover:bg-[#1557b0] hover:shadow-[0_1px_3px_rgba(26,115,232,0.35)] disabled:cursor-not-allowed disabled:opacity-65 sm:w-auto"
                  >
                    {enviando && (
                      <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                    )}
                    {enviando ? "Entrando..." : "Entrar"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </section>

        <footer className="mt-5 flex flex-wrap items-center justify-between px-3 text-[12px] text-[#5f6368]">
          <span>Português (Brasil)</span>
          <span>GameReview • Sistema de Reviews de Jogos</span>
        </footer>
      </div>
    </main>
  );
}
