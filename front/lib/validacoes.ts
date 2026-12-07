const NOME_REGEX = /^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ'\- ]*[A-Za-zÀ-ÖØ-öø-ÿ]$/;
const USERNAME_REGEX = /^[a-z0-9](?:[a-z0-9._]{1,28}[a-z0-9])$/;
const EMAIL_REGEX = /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/;
const URL_REGEX = /^https?:\/\/[^\s]+$/i;

export const PLATAFORMAS = [
  "PC",
  "PS5",
  "PS4",
  "Xbox Series",
  "Nintendo Switch",
  "Mobile",
  "Multiplataforma",
  "Outro",
] as const;

export const GENEROS = [
  "RPG",
  "Ação",
  "Aventura",
  "FPS",
  "Indie",
  "Estratégia",
  "Esportes",
  "Terror",
  "Simulação",
  "Corrida",
  "Outro",
] as const;

export const STATUS_JOGO = [
  "Finalizado",
  "Jogando",
  "Quero jogar",
  "Pausado",
] as const;

export interface AnaliseSenha {
  valida: boolean;
  erro: string | null;
  pontos: number;
  rotulo: "Muito fraca" | "Fraca" | "Média" | "Forte" | "Excelente";
  requisitos: {
    tamanho: boolean;
    maiuscula: boolean;
    minuscula: boolean;
    numero: boolean;
    especial: boolean;
    semEspacosExtremos: boolean;
  };
}

export function validarNome(valor: string): string | null {
  const limpo = valor.trim().replace(/\s+/g, " ");
  if (!limpo) return "Informe seu nome completo.";
  if (limpo.length < 2) return "O nome deve ter pelo menos 2 caracteres.";
  if (limpo.length > 120) return "O nome deve ter no máximo 120 caracteres.";
  if (!NOME_REGEX.test(limpo)) {
    return "Use apenas letras, espaços, hífen ou apóstrofo no nome.";
  }
  return null;
}

export function validarUsername(valor: string): string | null {
  const limpo = valor.trim().toLowerCase().replace(/^@/, "");
  if (!limpo) return "Escolha um nome de usuário.";
  if (limpo.length < 3 || limpo.length > 30) {
    return "O nome de usuário deve ter entre 3 e 30 caracteres.";
  }
  if (limpo.includes("..") || !USERNAME_REGEX.test(limpo)) {
    return "Use apenas letras minúsculas, números, ponto ou underline (sem pontos seguidos).";
  }
  return null;
}

export function validarEmail(valor: string): string | null {
  const limpo = valor.trim().toLowerCase();
  if (!limpo) return "Informe seu endereço de e-mail.";
  if (limpo.length > 255 || !EMAIL_REGEX.test(limpo)) {
    return "Informe um endereço de e-mail válido.";
  }
  return null;
}

export function analisarSenha(valor: string): AnaliseSenha {
  const requisitos = {
    tamanho: valor.length >= 8 && valor.length <= 128,
    maiuscula: /[A-Z]/.test(valor),
    minuscula: /[a-z]/.test(valor),
    numero: /[0-9]/.test(valor),
    especial: /[^A-Za-z0-9\s]/.test(valor),
    semEspacosExtremos: valor.length > 0 && valor === valor.trim(),
  };

  let erro: string | null = null;
  if (!valor) {
    erro = "Crie uma senha.";
  } else if (!requisitos.semEspacosExtremos) {
    erro = "A senha não pode começar nem terminar com espaços.";
  } else if (valor.length < 8) {
    erro = "A senha deve ter no mínimo 8 caracteres.";
  } else if (valor.length > 128) {
    erro = "A senha deve ter no máximo 128 caracteres.";
  } else if (!requisitos.maiuscula) {
    erro = "Adicione pelo menos uma letra maiúscula.";
  } else if (!requisitos.minuscula) {
    erro = "Adicione pelo menos uma letra minúscula.";
  } else if (!requisitos.numero) {
    erro = "Adicione pelo menos um número.";
  } else if (!requisitos.especial) {
    erro = "Adicione pelo menos um caractere especial (ex: !@#$%).";
  }

  const criterios = [
    requisitos.tamanho,
    requisitos.maiuscula,
    requisitos.minuscula,
    requisitos.numero,
    requisitos.especial,
  ].filter(Boolean).length;

  const pontos = valor.length === 0 ? 0 : Math.min(5, criterios);

  let rotulo: AnaliseSenha["rotulo"] = "Muito fraca";
  if (criterios <= 1) rotulo = "Muito fraca";
  else if (criterios === 2) rotulo = "Fraca";
  else if (criterios === 3 || criterios === 4) rotulo = "Média";
  else if (valor.length >= 12) rotulo = "Excelente";
  else rotulo = "Forte";

  return {
    valida: erro === null,
    erro,
    pontos,
    rotulo,
    requisitos,
  };
}

export function validarConfirmarSenha(senha: string, confirmar: string): string | null {
  if (!confirmar) return "Confirme sua senha.";
  if (senha !== confirmar) return "As senhas não coincidem.";
  return null;
}

export function validarIdentificadorLogin(valor: string): string | null {
  const limpo = valor.trim();
  if (!limpo) return "Informe seu e-mail ou nome de usuário.";
  if (limpo.includes("@") && !limpo.startsWith("@")) {
    return validarEmail(limpo);
  }
  const semArroba = limpo.replace(/^@/, "");
  if (semArroba.length < 3) {
    return "Informe um e-mail ou nome de usuário válido.";
  }
  return null;
}

export function validarJogoForm(dados: {
  titulo: string;
  desenvolvedora: string;
  ano_lancamento: string;
  plataforma: string;
  genero: string;
  sinopse: string;
  capa_url: string;
}): Record<string, string> {
  const erros: Record<string, string> = {};

  const titulo = dados.titulo.trim();
  if (titulo.length < 2 || titulo.length > 160) {
    erros.titulo = "Informe o título do jogo (entre 2 e 160 caracteres).";
  }

  const dev = dados.desenvolvedora.trim();
  if (dev.length < 2 || dev.length > 120) {
    erros.desenvolvedora = "Informe a desenvolvedora (entre 2 e 120 caracteres).";
  }

  const ano = Number(dados.ano_lancamento);
  if (
    !dados.ano_lancamento.trim() ||
    !Number.isInteger(ano) ||
    ano < 1970 ||
    ano > 2035
  ) {
    erros.ano_lancamento = "Informe um ano válido entre 1970 e 2035.";
  }

  if (!dados.plataforma) {
    erros.plataforma = "Selecione uma plataforma.";
  }

  if (!dados.genero) {
    erros.genero = "Selecione um gênero.";
  }

  const sinopse = dados.sinopse.trim();
  if (sinopse.length < 10 || sinopse.length > 2000) {
    erros.sinopse = "Escreva uma sinopse entre 10 e 2000 caracteres.";
  }

  const capa = dados.capa_url.trim();
  if (capa && (capa.length > 500 || !URL_REGEX.test(capa))) {
    erros.capa_url = "Informe uma URL válida começando com http:// ou https://.";
  }

  return erros;
}

export function validarReviewForm(dados: {
  jogo_id: string;
  nota: string;
  status: string;
  resumo: string;
  comentario: string;
}): Record<string, string> {
  const erros: Record<string, string> = {};

  const jogoId = Number(dados.jogo_id);
  if (!dados.jogo_id || !Number.isInteger(jogoId) || jogoId <= 0) {
    erros.jogo_id = "Selecione um jogo publicado para avaliar.";
  }

  const notaNum = Number(dados.nota.replace(",", "."));
  if (dados.nota.trim() === "" || Number.isNaN(notaNum) || notaNum < 0 || notaNum > 10) {
    erros.nota = "Informe uma nota entre 0 e 10.";
  }

  const resumo = dados.resumo.trim();
  if (resumo.length < 5 || resumo.length > 240) {
    erros.resumo = "Escreva um resumo entre 5 e 240 caracteres.";
  }

  const comentario = dados.comentario.trim();
  if (comentario.length < 10 || comentario.length > 3000) {
    erros.comentario = "Escreva sua análise com pelo menos 10 caracteres.";
  }

  return erros;
}
