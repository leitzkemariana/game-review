# Descrição do minimundo — GameReview

O **GameReview** é um sistema web para catalogação e avaliação (reviews) de jogos digitais, com interface limpa e minimalista inspirada no padrão visual do Google. Seu objetivo é centralizar jogos publicados em um catálogo único e permitir que tanto a **Crítica Especializada** quanto **Usuários comuns** consultem todos os jogos, comparem suas médias de avaliação e registrem suas próprias análises.

No sistema, existem **três tipos de usuário**: **Administrador (`admin`)**, **Crítica Especializada (`critica`)** e **Usuário normal (`usuario`)**. O administrador é o único perfil autorizado a cadastrar, editar e remover jogos no catálogo, além de atuar na moderação de reviews publicadas. Já a crítica especializada e os usuários comuns podem visualizar todos os jogos cadastrados, consultar a nota média geral e as médias separadas (média da crítica e média dos usuários), ler todas as análises publicadas e deixar sua própria review para cada jogo.

Cada jogo pertence a um gênero (por exemplo: `RPG`, `Ação`, `Indie`, `FPS`) e a uma plataforma (por exemplo: `PC`, `PS5`, `Xbox Series`, `Nintendo Switch`, `Multiplataforma`), possuindo informações descritivas como título, desenvolvedora, ano de lançamento, sinopse e uma imagem de capa opcional. Ao receber avaliações, o sistema calcula dinamicamente a **nota média geral**, a **nota média da crítica especializada** e a **nota média dos usuários**, permitindo ao leitor comparar facilmente a recepção especializada com a opinião do público.

Para acessar o sistema, qualquer pessoa pode realizar auto-cadastro informando nome completo, nome de usuário único (`@username`), endereço de e-mail, tipo de conta e uma senha forte validada segundo critérios de segurança. O login pode ser feito tanto pelo e-mail quanto pelo `@username`, gerando uma sessão autenticada por token assinado com prazo de expiração. As análises da crítica especializada recebem destaque visual com selo verificador e aparecem priorizadas na listagem de detalhes de cada jogo.

# Principais recursos

1. **Cadastro e autenticação com validações completas** (e-mail, `@username`, força de senha em tempo real e sessão via token Bearer assinado).
2. **Controle de acesso baseado em papéis (RBAC)** com três perfis distintos: `admin`, `critica` e `usuario`.
3. **Catálogo centralizado de jogos** gerenciado exclusivamente por administradores (criação, edição e remoção).
4. **Sistema de reviews com selo diferenciado** para a Crítica Especializada e avaliação única por usuário em cada jogo.
5. **Cálculo automático de três métricas de nota por jogo**: Nota Média Geral, Nota da Crítica Especializada e Nota dos Usuários.
6. **Dashboard com busca instantânea e filtros** por título, desenvolvedora, gênero, plataforma e tipo de avaliador (Crítica vs. Usuários).
7. **Moderação de conteúdo**, permitindo que administradores removam reviews inadequadas.

# Descrição das entidades

## Um usuário (`Usuario`) possui:

- um identificador único (`id`);
- um nome completo (`nome`);
- um nome de usuário único (`username`, exibido como `@username`);
- um endereço de e-mail único (`email`);
- o tipo/papel do usuário no sistema (`tipo`: `usuario`, `critica` ou `admin`);
- o hash criptográfico da senha (`senha_hash`);
- a data e hora de criação da conta no sistema (`criado_em`);
- **RELACIONAMENTO**: uma lista reversa de jogos cadastrados pelo usuário (quando for `admin`);
- **RELACIONAMENTO**: uma lista reversa de reviews publicadas pelo usuário (quando for `critica` ou `usuario`).

### Regras de negócio — Usuário

- **RN001**: o `email` e o `username` são atributos de valor único no sistema (garantidos por restrição `UNIQUE` no banco de dados) e são armazenados sempre em letras minúsculas.
- **RN002**: o `nome` deve conter entre 2 e 120 caracteres, aceitando apenas letras (incluindo acentos), espaços, hífen e apóstrofo.
- **RN003**: o `username` deve conter entre 3 e 30 caracteres, composto apenas por letras minúsculas, números, ponto (`.`) ou underline (`_`), não podendo iniciar nem terminar com ponto ou conter pontos consecutivos (`..`).
- **RN004**: a senha informada no cadastro deve ter entre 8 e 128 caracteres, sem espaços nas extremidades, contendo obrigatoriamente ao menos: 1 letra maiúscula, 1 letra minúscula, 1 número e 1 caractere especial.
- **RN005**: a senha nunca é armazenada em texto puro (deve ser persistida apenas como hash criptográfico seguro) e o campo `senha_hash` nunca pode ser retornado em nenhuma resposta da API ou exibição de tela.
- **RN006**: o campo `tipo` aceita estritamente os valores `usuario`, `critica` ou `admin` (sendo `usuario` o padrão quando não informado).
- **RN007**: o login pode ser realizado informando o `email` ou o `username` (com ou sem `@` inicial) acompanhado da senha; em caso de erro, o sistema retorna mensagem genérica (`"E-mail/usuário ou senha incorretos."`) para não expor quais contas existem.
- **RN008**: a autenticação nas rotas protegidas ocorre via token assinado com tempo de expiração; sessões expiradas ou tokens inválidos resultam em rejeição (`HTTP 401`) e redirecionamento para a tela de login.

## Um jogo (`Jogo`) possui:

- um identificador único (`id`);
- um título único (`titulo`);
- o nome da desenvolvedora ou estúdio (`desenvolvedora`);
- o ano de lançamento (`ano_lancamento`);
- a plataforma principal ou indicação de multiplataforma (`plataforma`);
- o gênero do jogo (`genero`);
- uma sinopse descritiva (`sinopse`);
- uma URL opcional da imagem de capa (`capa_url`);
- o identificador do administrador que cadastrou o jogo (`admin_id`, chave estrangeira para `Usuario`, permitindo valor nulo caso o administrador seja removido);
- a data e hora de publicação no catálogo (`criado_em`);
- **RELACIONAMENTO**: o usuário administrador responsável pelo cadastro (`admin`);
- **RELACIONAMENTO**: a lista de reviews vinculadas ao jogo (`reviews`).

### Atributos derivados (calculados na exibição do jogo):

- `nota_media`: média aritmética de todas as reviews do jogo (ou `null` quando não houver reviews);
- `nota_media_critica`: média aritmética apenas das reviews cujo autor possui `tipo = 'critica'` (ou `null`);
- `nota_media_usuarios`: média aritmética apenas das reviews cujo autor possui `tipo = 'usuario'` (ou `null`);
- `total_reviews`, `total_reviews_critica` e `total_reviews_usuarios`: contadores respectivos de avaliações;
- `minha_review_id`: identificador da review do usuário autenticado para aquele jogo, caso já tenha avaliado.

### Regras de negócio — Jogo

- **RN009**: apenas usuários com perfil `admin` podem cadastrar (`POST`), editar (`PUT`) ou excluir (`DELETE`) jogos no catálogo. Tentativas de usuários `critica` ou `usuario` devem ser bloqueadas (`HTTP 403`).
- **RN010**: todos os usuários autenticados (`admin`, `critica` e `usuario`) podem visualizar o catálogo completo de jogos publicados, seus detalhes e suas notas médias.
- **RN011**: o `titulo` do jogo deve ser único no catálogo (comparação insensível a maiúsculas/minúsculas) e possuir entre 2 e 160 caracteres.
- **RN012**: o `ano_lancamento` deve ser um número inteiro válido entre `1970` e `2035` (pode ser garantido por `CHECK (ano_lancamento BETWEEN 1970 AND 2035)` no banco).
- **RN013**: a `desenvolvedora` deve ter entre 2 e 120 caracteres, e a `sinopse` entre 10 e 2000 caracteres.
- **RN014**: o campo `capa_url` é opcional; quando informado, deve ser uma URL válida iniciada por `http://` ou `https://` com até 500 caracteres. Quando omitido, a interface exibe uma capa minimalista padrão.
- **RN015**: a exclusão de um jogo remove em cascata (`ON DELETE CASCADE`) todas as reviews associadas a ele.
- **RN016**: se o usuário administrador que cadastrou um jogo for removido do sistema, o jogo permanece publicado no catálogo com `admin_id = NULL` (`ON DELETE SET NULL`).

## Uma review (`Review`) possui:

- um identificador único (`id`);
- o jogo avaliado (`jogo_id`, chave estrangeira obrigatória para `Jogo`);
- o autor da review (`usuario_id`, chave estrangeira obrigatória para `Usuario`);
- a nota atribuída ao jogo (`nota`, número decimal entre `0.0` e `10.0`);
- o status de experiência do avaliador com o jogo (`status`: `Finalizado`, `Jogando`, `Quero jogar` ou `Pausado`);
- um resumo curto da opinião (`resumo`);
- o texto completo da análise (`comentario`);
- a data e hora de publicação (`criado_em`);
- **RELACIONAMENTO**: referência ao `Jogo` avaliado;
- **RELACIONAMENTO**: referência ao `Usuario` autor da avaliação.

### Regras de negócio — Review

- **RN017**: apenas usuários com perfil `critica` ou `usuario` podem publicar reviews. Administradores (`admin`) não podem publicar reviews (`HTTP 403`), mantendo separação entre gestão do catálogo e avaliação.
- **RN018**: uma review deve estar obrigatoriamente vinculada a um jogo existente e publicado no catálogo.
- **RN019**: cada usuário (seja `critica` ou `usuario`) pode publicar no máximo **uma review por jogo**. Essa regra deve ser garantida no banco de dados por chave única composta `UNIQUE (jogo_id, usuario_id)`; tentativas duplicadas retornam conflito (`HTTP 409`).
- **RN020**: a `nota` deve estar obrigatoriamente no intervalo de `0.0` a `10.0`, arredondada para 1 casa decimal (`CHECK (nota >= 0 AND nota <= 10)`).
- **RN021**: o campo `resumo` deve conter entre 5 e 240 caracteres, e o `comentario` deve conter entre 10 e 3000 caracteres.
- **RN022**: o campo `status` deve pertencer ao conjunto controlado: `Finalizado`, `Jogando`, `Quero jogar` ou `Pausado`.
- **RN023**: ao exibir uma review, são expostos apenas os dados públicos do autor (`id`, `nome`, `username` e `tipo`) e um resumo do jogo, nunca dados sensíveis como `email` ou `senha_hash`.
- **RN024**: reviews publicadas por usuários do tipo `critica` recebem o selo visual **Crítica Especializada**, são listadas prioritariamente na tela de detalhes do jogo e compõem tanto a `nota_media_critica` quanto a `nota_media` geral.
- **RN025**: reviews publicadas por usuários do tipo `usuario` compõem tanto a `nota_media_usuarios` quanto a `nota_media` geral.
- **RN026**: a exclusão de uma review pode ser realizada apenas pelo próprio autor da review ou por um usuário `admin` (para fins de moderação). Qualquer outra tentativa retorna `HTTP 403`.
- **RN027**: ao excluir ou criar uma review, todas as médias do jogo (`nota_media`, `nota_media_critica` e `nota_media_usuarios`) e os indicadores do dashboard são recalculados imediatamente.

## Domínios controlados (Plataforma, Gênero e Status)

- **Plataformas permitidas**: `PC`, `PS5`, `PS4`, `Xbox Series`, `Nintendo Switch`, `Mobile`, `Multiplataforma`, `Outro`.
- **Gêneros permitidos**: `RPG`, `Ação`, `Aventura`, `FPS`, `Indie`, `Estratégia`, `Esportes`, `Terror`, `Simulação`, `Corrida`, `Outro`.
- **Status permitidos**: `Finalizado`, `Jogando`, `Quero jogar`, `Pausado`.
- **RN028**: a validação dos valores de plataforma, gênero e status é aplicada tanto no frontend (para experiência imediata do usuário) quanto no backend (como fonte de verdade antes da persistência no MySQL).

# Exemplos de dados

**Usuários:**
- `Helena Admin` (`@helena.adm` — `helena@gamereview.com`, tipo: `admin`) => cadastra e gerencia os jogos do catálogo.
- `Carlos Crítico` (`@carlos.crit` — `carlos@revistagames.com`, tipo: `critica`) => avalia jogos com selo **Crítica Especializada**.
- `Ana Jogadora` (`@ana.play` — `ana@email.com`, tipo: `usuario`) => visualiza o catálogo, compara notas e publica suas reviews.

**Jogos:**
- `Elden Ring` — FromSoftware (`2022`), `Multiplataforma`, `RPG` => cadastrado por `@helena.adm`.
- `Hollow Knight` — Team Cherry (`2017`), `PC`, `Indie` => cadastrado por `@helena.adm`.

**Reviews (para `Elden Ring`):**
- `@carlos.crit` (`critica`) => Nota `9.5`, Status `Finalizado`, Resumo: *"Direção de arte e combate em nível excepcional."*
- `@ana.play` (`usuario`) => Nota `8.5`, Status `Jogando`, Resumo: *"Desafiador e viciante desde as primeiras horas."*
- **Médias resultantes de `Elden Ring`**: Nota Média Geral `9.0` | Crítica Especializada `9.5` | Usuários `8.5`.
