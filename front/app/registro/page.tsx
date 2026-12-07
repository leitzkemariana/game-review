"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { BrandLogo } from "@/components/BrandLogo";
import { FormField } from "@/components/FormField";
import {
  ApiError,
  obterToken,
  registrarUsuario,
  salvarSessao,
  type TipoUsuario,
} from "@/lib/api";
import {
  analisarSenha,
  validarConfirmarSenha,
  validarEmail,
  validarNome,
  validarUsername,
} from "@/lib/validacoes";

type CampoRegistro = "nome" | "username" | "email" | "senha" | "confirmar_senha";

const OPCOES_PERFIL: Array<{
  valor: TipoUsuario;
  titulo: string;
  descricao: string;
}> = [
  {
    valor: "usuario",
    titulo: "Usuário",
    descricao: "Veja jogos, médias e publique suas reviews",
  },
  {
    valor: "critica",
    titulo: "Crítica",
    descricao: "Avalie com selo de Crítica Especializada",
  },
  {
    valor: "admin",
    titulo: "Admin",
    descricao: "Cadastre e gerencie os jogos do catálogo",
  },
];

export default function RegistroPage() {
  const router = useRouter();

  const [nome, setNome] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [tipo, setTipo] = useState<TipoUsuario>("usuario");
  const [senha, setSenha] = useState("");
  const [confirmarSenha, setConfirmarSenha] = useState("");
  const [mostrarSenhas, setMostrarSenhas] = useState(false);

  const [tocados, setTocados] = useState<Record<string, boolean>>({});
  const [erros, setErros] = useState<Record<string, string>>({});
  const [erroGeral, setErroGeral] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  useEffect(() => {
    if (obterToken()) {
      router.replace("/dashboard");
    }
  }, [router]);

  const analiseSenha = analisarSenha(senha);

  function validarCampo(
    campo: CampoRegistro,
    valorAtual: string,
    senhaRef = senha
  ): string | null {
    switch (campo) {
      case "nome":
        return validarNome(valorAtual);
      case "username":
        return validarUsername(valorAtual);
      case "email":
        return validarEmail(valorAtual);
      case "senha":
        return analisarSenha(valorAtual).erro;
      case "confirmar_senha":
        return validarConfirmarSenha(senhaRef, valorAtual);
    }
  }

  function atualizarErroCampo(campo: CampoRegistro, mensagem: string | null) {
    setErros((prev) => {
      const proximo = { ...prev };
      if (mensagem) proximo[campo] = mensagem;
      else delete proximo[campo];
      return proximo;
    });
  }

  function aoAlterarCampo(campo: CampoRegistro, valor: string) {
    setErroGeral(null);
    if (campo === "nome") setNome(valor);
    if (campo === "username") setUsername(valor.toLowerCase().replace(/\s+/g, ""));
    if (campo === "email") setEmail(valor);
    if (campo === "senha") setSenha(valor);
    if (campo === "confirmar_senha") setConfirmarSenha(valor);

    if (tocados[campo]) {
      const valorNormalizado =
        campo === "username" ? valor.toLowerCase().replace(/\s+/g, "") : valor;
      atualizarErroCampo(
        campo,
        validarCampo(campo, valorNormalizado, campo === "senha" ? valor : senha)
      );
    }

    if (campo === "senha" && tocados.confirmar_senha) {
      atualizarErroCampo("confirmar_senha", validarConfirmarSenha(valor, confirmarSenha));
    }
  }

  function aoSairDoCampo(campo: CampoRegistro, valor: string) {
    setTocados((prev) => ({ ...prev, [campo]: true }));
    atualizarErroCampo(campo, validarCampo(campo, valor));
  }

  async function aoEnviar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setErroGeral(null);
    setTocados({
      nome: true,
      username: true,
      email: true,
      senha: true,
      confirmar_senha: true,
    });

    const novosErros: Record<string, string> = {};
    const validacoes: Array<[CampoRegistro, string | null]> = [
      ["nome", validarNome(nome)],
      ["username", validarUsername(username)],
      ["email", validarEmail(email)],
      ["senha", analiseSenha.erro],
      ["confirmar_senha", validarConfirmarSenha(senha, confirmarSenha)],
    ];

    for (const [campo, msg] of validacoes) {
      if (msg) novosErros[campo] = msg;
    }

    if (Object.keys(novosErros).length > 0) {
      setErros(novosErros);
      return;
    }

    setErros({});
    setEnviando(true);
    try {
      const auth = await registrarUsuario({
        nome: nome.trim(),
        username: username.trim().replace(/^@/, ""),
        email: email.trim().toLowerCase(),
        tipo,
        senha,
        confirmar_senha: confirmarSenha,
      });
      salvarSessao(auth, true);
      router.replace("/dashboard");
    } catch (err) {
      if (err instanceof ApiError) {
        if (Object.keys(err.erros).length > 0) {
          setErros(err.erros);
        }
        setErroGeral(err.message);
      } else {
        setErroGeral("Não foi possível criar sua conta. Tente novamente.");
      }
    } finally {
      setEnviando(false);
    }
  }

  const corForca =
    analiseSenha.pontos <= 1
      ? "bg-[#d93025]"
      : analiseSenha.pontos === 2
      ? "bg-[#f9ab00]"
      : analiseSenha.pontos === 3
      ? "bg-[#fbbc04]"
      : "bg-[#1e8e3e]";

  const itensSenha = [
    { ok: analiseSenha.requisitos.tamanho, texto: "Mínimo de 8 caracteres" },
    { ok: analiseSenha.requisitos.maiuscula, texto: "1 letra maiúscula (A-Z)" },
    { ok: analiseSenha.requisitos.minuscula, texto: "1 letra minúscula (a-z)" },
    { ok: analiseSenha.requisitos.numero, texto: "1 número (0-9)" },
    { ok: analiseSenha.requisitos.especial, texto: "1 caractere especial (!@#$%)" },
  ];

  return (
    <main className="flex flex-1 flex-col items-center justify-center bg-[#f0f4f9] px-4 py-10">
      <div className="w-full max-w-[960px]">
        <section className="rounded-[28px] bg-white p-8 shadow-[0_1px_2px_rgba(60,64,67,0.12),0_2px_6px_rgba(60,64,67,0.06)] sm:p-11">
          <div className="grid grid-cols-1 gap-8 md:grid-cols-12 md:gap-10">
            {/* Coluna esquerda */}
            <div className="flex flex-col justify-between md:col-span-5">
              <div>
                <BrandLogo size="md" />
                <h1 className="mt-6 font-display text-[30px] font-normal leading-tight tracking-[-0.02em] text-[#202124]">
                  Criar sua conta
                </h1>
                <p className="mt-3 text-[15px] leading-6 text-[#5f6368]">
                  Cadastre-se no GameReview para publicar análises, dar notas e montar sua biblioteca pessoal de jogos.
                </p>
              </div>

              <div className="mt-8 rounded-2xl bg-[#f8f9fa] p-4">
                <p className="text-[12px] font-medium text-[#3c4043]">
                  Requisitos da senha
                </p>
                <div className="mt-2.5 flex gap-1.5" aria-hidden="true">
                  {[1, 2, 3, 4, 5].map((nivel) => (
                    <span
                      key={nivel}
                      className={`h-1.5 flex-1 rounded-full transition-colors ${
                        senha.length > 0 && analiseSenha.pontos >= nivel
                          ? corForca
                          : "bg-[#e0e3e7]"
                      }`}
                    />
                  ))}
                </div>
                {senha.length > 0 && (
                  <p className="mt-1.5 text-[12px] text-[#5f6368]">
                    Força: <strong className="font-medium text-[#202124]">{analiseSenha.rotulo}</strong>
                  </p>
                )}
                <ul className="mt-3 space-y-1.5">
                  {itensSenha.map((item) => (
                    <li
                      key={item.texto}
                      className={`flex items-center gap-2 text-[12px] transition-colors ${
                        item.ok ? "text-[#1e8e3e]" : "text-[#5f6368]"
                      }`}
                    >
                      <svg
                        className="h-3.5 w-3.5 shrink-0"
                        viewBox="0 0 20 20"
                        fill="currentColor"
                        aria-hidden="true"
                      >
                        {item.ok ? (
                          <path
                            fillRule="evenodd"
                            d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z"
                            clipRule="evenodd"
                          />
                        ) : (
                          <circle cx="10" cy="10" r="4" opacity="0.35" />
                        )}
                      </svg>
                      <span>{item.texto}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>

            {/* Coluna direita: formulário */}
            <div className="md:col-span-7">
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

              <form onSubmit={aoEnviar} noValidate className="space-y-4">
                <div className="space-y-2">
                  <span className="block text-[13px] font-medium text-[#3c4043]">
                    Tipo de conta
                  </span>
                  <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                    {OPCOES_PERFIL.map((opcao) => {
                      const selecionado = tipo === opcao.valor;
                      return (
                        <button
                          key={opcao.valor}
                          type="button"
                          onClick={() => setTipo(opcao.valor)}
                          disabled={enviando}
                          aria-pressed={selecionado}
                          className={`rounded-xl border p-3 text-left transition-all ${
                            selecionado
                              ? "border-[#1a73e8] bg-[#e8f0fe]/60 ring-1 ring-[#1a73e8]"
                              : "border-[#dadce0] bg-white hover:border-[#bdc1c6] hover:bg-[#f8f9fa]"
                          }`}
                        >
                          <span
                            className={`block text-[13px] font-semibold ${
                              selecionado ? "text-[#1967d2]" : "text-[#202124]"
                            }`}
                          >
                            {opcao.titulo}
                          </span>
                          <span className="mt-0.5 block text-[11px] leading-4 text-[#5f6368]">
                            {opcao.descricao}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <FormField
                    id="nome"
                    name="nome"
                    type="text"
                    label="Nome completo"
                    placeholder="Ex: Ana Silva"
                    autoComplete="name"
                    value={nome}
                    onChange={(e) => aoAlterarCampo("nome", e.target.value)}
                    onBlur={(e) => aoSairDoCampo("nome", e.target.value)}
                    error={erros.nome}
                    disabled={enviando}
                  />

                  <FormField
                    id="username"
                    name="username"
                    type="text"
                    label="Nome de usuário"
                    placeholder="ana.silva"
                    prefixText="@"
                    autoComplete="username"
                    value={username}
                    onChange={(e) => aoAlterarCampo("username", e.target.value)}
                    onBlur={(e) => aoSairDoCampo("username", e.target.value)}
                    error={erros.username}
                    helperText="3 a 30 caracteres (letras, números, . ou _)"
                    disabled={enviando}
                  />
                </div>

                <FormField
                  id="email"
                  name="email"
                  type="email"
                  label="Endereço de e-mail"
                  placeholder="voce@exemplo.com"
                  autoComplete="email"
                  value={email}
                  onChange={(e) => aoAlterarCampo("email", e.target.value)}
                  onBlur={(e) => aoSairDoCampo("email", e.target.value)}
                  error={erros.email}
                  disabled={enviando}
                />

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <FormField
                    id="senha"
                    name="senha"
                    type={mostrarSenhas ? "text" : "password"}
                    label="Senha"
                    placeholder="Crie uma senha forte"
                    autoComplete="new-password"
                    value={senha}
                    onChange={(e) => aoAlterarCampo("senha", e.target.value)}
                    onBlur={(e) => aoSairDoCampo("senha", e.target.value)}
                    error={erros.senha}
                    disabled={enviando}
                  />

                  <FormField
                    id="confirmar_senha"
                    name="confirmar_senha"
                    type={mostrarSenhas ? "text" : "password"}
                    label="Confirmar senha"
                    placeholder="Repita a senha"
                    autoComplete="new-password"
                    value={confirmarSenha}
                    onChange={(e) => aoAlterarCampo("confirmar_senha", e.target.value)}
                    onBlur={(e) => aoSairDoCampo("confirmar_senha", e.target.value)}
                    error={erros.confirmar_senha}
                    disabled={enviando}
                  />
                </div>

                <label className="inline-flex cursor-pointer items-center gap-2.5 pt-1 text-[13px] text-[#3c4043] select-none">
                  <input
                    type="checkbox"
                    checked={mostrarSenhas}
                    onChange={(e) => setMostrarSenhas(e.target.checked)}
                    className="h-4 w-4 rounded border-[#dadce0] accent-[#1a73e8]"
                  />
                  Mostrar senha
                </label>

                <div className="flex flex-col-reverse items-center justify-between gap-4 pt-4 sm:flex-row">
                  <Link
                    href="/login"
                    className="rounded-full px-3 py-2 text-[14px] font-medium text-[#1a73e8] transition-colors hover:bg-[#e8f0fe]"
                  >
                    Já tenho uma conta
                  </Link>

                  <button
                    type="submit"
                    disabled={enviando}
                    className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-[#1a73e8] px-7 py-2.5 text-[14px] font-medium text-white transition-all hover:bg-[#1557b0] hover:shadow-[0_1px_3px_rgba(26,115,232,0.35)] disabled:cursor-not-allowed disabled:opacity-65 sm:w-auto"
                  >
                    {enviando && (
                      <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                    )}
                    {enviando ? "Criando conta..." : "Criar conta"}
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
