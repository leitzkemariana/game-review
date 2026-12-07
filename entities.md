# Entidades e Modelo de Dados — GameReview

Especificação das **8 entidades persistentes** (e 2 tabelas associativas `N:N`, totalizando **10 tabelas** no banco de dados **MySQL**) mapeadas via **SQLAlchemy 2.x** em [api/src/modelos.py](./api/src/modelos.py).

## Resumo das 8 entidades

1. **`Usuario` (`usuarios`)** — Contas do sistema (`admin`, `critica` e `usuario`).
2. **`Desenvolvedora` (`desenvolvedoras`)** — Estúdios e desenvolvedoras responsáveis pelos jogos.
3. **`Genero` (`generos`)** — Gêneros de jogos associados em relação `N:N` com `Jogo`.
4. **`Plataforma` (`plataformas`)** — Plataformas de execução associadas em relação `N:N` com `Jogo`.
5. **`Jogo` (`jogos`)** — Catálogo oficial de jogos publicados por administradores.
6. **`Review` (`reviews`)** — Avaliações de jogos feitas por usuários comuns ou crítica especializada.
7. **`ComentarioReview` (`comentarios_review`)** — Comentários de discussão vinculados a uma review.
8. **`VotoReview` (`votos_review`)** — Votos de utilidade ("Útil") atribuídos por usuários às reviews.

## Diagrama Entidade-Relacionamento (DER)

```mermaid
erDiagram
    USUARIOS ||--o{ JOGOS : "cadastra (admin)"
    DESENVOLVEDORAS ||--o{ JOGOS : "desenvolve"
    JOGOS ||--o{ JOGO_GENEROS : "possui"
    GENEROS ||--o{ JOGO_GENEROS : "classifica"
    JOGOS ||--o{ JOGO_PLATAFORMAS : "disponivel_em"
    PLATAFORMAS ||--o{ JOGO_PLATAFORMAS : "suporta"
    JOGOS ||--o{ REVIEWS : "recebe"
    USUARIOS ||--o{ REVIEWS : "publica"
    REVIEWS ||--o{ COMENTARIOS_REVIEW : "tem"
    USUARIOS ||--o{ COMENTARIOS_REVIEW : "escreve"
    REVIEWS ||--o{ VOTOS_REVIEW : "recebe"
    USUARIOS ||--o{ VOTOS_REVIEW : "vota"

    USUARIOS {
        int id PK
        varchar nome
        varchar username UK
        varchar email UK
        varchar tipo
        varchar senha_hash
        datetime criado_em
    }

    DESENVOLVEDORAS {
        int id PK
        varchar nome UK
        varchar pais
        varchar site_url
        datetime criado_em
    }

    GENEROS {
        int id PK
        varchar nome UK
        varchar descricao
    }

    PLATAFORMAS {
        int id PK
        varchar nome UK
        varchar fabricante
    }

    JOGOS {
        int id PK
        varchar titulo UK
        int ano_lancamento
        text sinopse
        varchar capa_url
        int desenvolvedora_id FK
        int admin_id FK
        datetime criado_em
    }

    JOGO_GENEROS {
        int jogo_id PK,FK
        int genero_id PK,FK
    }

    JOGO_PLATAFORMAS {
        int jogo_id PK,FK
        int plataforma_id PK,FK
    }

    REVIEWS {
        int id PK
        int jogo_id FK
        int usuario_id FK
        float nota
        varchar status
        varchar resumo
        text comentario
        datetime criado_em
    }

    COMENTARIOS_REVIEW {
        int id PK
        int review_id FK
        int usuario_id FK
        text conteudo
        datetime criado_em
    }

    VOTOS_REVIEW {
        int id PK
        int review_id FK
        int usuario_id FK
        boolean util
        datetime criado_em
    }
```

---

## 1. `usuarios` (`Usuario`)

Armazena todas as contas cadastradas no sistema, diferenciadas pelo papel no campo `tipo`.

| Campo        | Tipo SQL / ORM          | Restrições                               | Descrição                                                         |
| ------------ | ----------------------- | ---------------------------------------- | ----------------------------------------------------------------- |
| `id`         | `INT` (`int`)           | `PK`, `AUTO_INCREMENT`                   | Identificador único do usuário.                                   |
| `nome`       | `VARCHAR(120)` (`str`)  | `NOT NULL`                               | Nome completo (2 a 120 caracteres).                               |
| `username`   | `VARCHAR(40)` (`str`)   | `NOT NULL`, `UNIQUE`, `INDEX`            | Handle público único em minúsculas (3 a 30 caracteres).           |
| `email`      | `VARCHAR(255)` (`str`)  | `NOT NULL`, `UNIQUE`, `INDEX`            | Endereço de e-mail único em minúsculas.                           |
| `tipo`       | `VARCHAR(20)` (`str`)   | `NOT NULL`, `INDEX`, default `'usuario'` | Papel do usuário: `'usuario'`, `'critica'` ou `'admin'`.          |
| `senha_hash` | `VARCHAR(255)` (`str`)  | `NOT NULL`                               | Hash criptográfico da senha (`werkzeug.security`), nunca exposto. |
| `criado_em`  | `DATETIME` (`datetime`) | `NOT NULL`, default UTC                  | Data e hora de criação da conta.                                  |

- **Relacionamentos**: `jogos_cadastrados` (`1:N` com `Jogo`), `reviews` (`1:N` com `Review`), `comentarios` (`1:N` com `ComentarioReview`), `votos` (`1:N` com `VotoReview`).

---

## 2. `desenvolvedoras` (`Desenvolvedora`)

Armazena os estúdios e desenvolvedoras dos jogos cadastrados no catálogo.

| Campo       | Tipo SQL / ORM          | Restrições                    | Descrição                                                   |
| ----------- | ----------------------- | ----------------------------- | ----------------------------------------------------------- |
| `id`        | `INT` (`int`)           | `PK`, `AUTO_INCREMENT`        | Identificador único da desenvolvedora.                      |
| `nome`      | `VARCHAR(120)` (`str`)  | `NOT NULL`, `UNIQUE`, `INDEX` | Nome único do estúdio (ex.: `FromSoftware`, `Team Cherry`). |
| `pais`      | `VARCHAR(80)` (`str`)   | `NULL`                        | País de origem (opcional).                                  |
| `site_url`  | `VARCHAR(255)` (`str`)  | `NULL`                        | Site oficial (opcional, `http://` ou `https://`).           |
| `criado_em` | `DATETIME` (`datetime`) | `NOT NULL`, default UTC       | Data e hora de cadastro.                                    |

- **Relacionamentos**: `jogos` (`1:N` com `Jogo`).

---

## 3. `generos` (`Genero`)

Armazena os gêneros utilizados para classificar os jogos (pré-populados no banco e expansíveis por administradores).

| Campo       | Tipo SQL / ORM         | Restrições                    | Descrição                                            |
| ----------- | ---------------------- | ----------------------------- | ---------------------------------------------------- |
| `id`        | `INT` (`int`)          | `PK`, `AUTO_INCREMENT`        | Identificador único do gênero.                       |
| `nome`      | `VARCHAR(60)` (`str`)  | `NOT NULL`, `UNIQUE`, `INDEX` | Nome do gênero (ex.: `RPG`, `Ação`, `Indie`, `FPS`). |
| `descricao` | `VARCHAR(240)` (`str`) | `NULL`                        | Breve descrição do gênero (opcional).                |

- **Relacionamentos**: `jogos` (`N:N` com `Jogo` via tabela associativa `jogo_generos`).

---

## 4. `plataformas` (`Plataforma`)

Armazena as plataformas em que os jogos estão disponíveis (pré-populadas no banco e expansíveis por administradores).

| Campo        | Tipo SQL / ORM        | Restrições                    | Descrição                                                                |
| ------------ | --------------------- | ----------------------------- | ------------------------------------------------------------------------ |
| `id`         | `INT` (`int`)         | `PK`, `AUTO_INCREMENT`        | Identificador único da plataforma.                                       |
| `nome`       | `VARCHAR(60)` (`str`) | `NOT NULL`, `UNIQUE`, `INDEX` | Nome da plataforma (ex.: `PC`, `PS5`, `Xbox Series`, `Nintendo Switch`). |
| `fabricante` | `VARCHAR(80)` (`str`) | `NULL`                        | Fabricante/mantenedor (ex.: `Sony`, `Nintendo`, `Microsoft`).            |

- **Relacionamentos**: `jogos` (`N:N` com `Jogo` via tabela associativa `jogo_plataformas`).

---

## 5. `jogos` (`Jogo`)

Representa os jogos publicados no catálogo oficial (gerenciados exclusivamente por administradores).

| Campo               | Tipo SQL / ORM          | Restrições                                                            | Descrição                                  |
| ------------------- | ----------------------- | --------------------------------------------------------------------- | ------------------------------------------ |
| `id`                | `INT` (`int`)           | `PK`, `AUTO_INCREMENT`                                                | Identificador único do jogo.               |
| `titulo`            | `VARCHAR(160)` (`str`)  | `NOT NULL`, `UNIQUE`, `INDEX`                                         | Título único do jogo (2 a 160 caracteres). |
| `ano_lancamento`    | `INT` (`int`)           | `NOT NULL`                                                            | Ano de lançamento (`1970` a `2035`).       |
| `sinopse`           | `TEXT` (`str`)          | `NOT NULL`                                                            | Sinopse descritiva (10 a 2000 caracteres). |
| `capa_url`          | `VARCHAR(500)` (`str`)  | `NULL`                                                                | URL opcional da imagem de capa.            |
| `desenvolvedora_id` | `INT` (`int`)           | `NOT NULL`, `FK -> desenvolvedoras.id`, `ON DELETE RESTRICT`, `INDEX` | Estúdio responsável pelo jogo.             |
| `admin_id`          | `INT` (`int \| None`)   | `NULL`, `FK -> usuarios.id`, `ON DELETE SET NULL`, `INDEX`            | Administrador que cadastrou o jogo.        |
| `criado_em`         | `DATETIME` (`datetime`) | `NOT NULL`, default UTC                                               | Data e hora de publicação no catálogo.     |

- **Relacionamentos**: `desenvolvedora` (`N:1`), `admin` (`N:1`), `generos` (`N:N` via `jogo_generos`), `plataformas` (`N:N` via `jogo_plataformas`), `reviews` (`1:N`, `cascade="all, delete-orphan"`).
- **Atributos derivados (calculados dinamicamente em `Jogo.to_dict()`)**: `nota_media`, `nota_media_critica`, `nota_media_usuarios`, `total_reviews`, `total_reviews_critica`, `total_reviews_usuarios`, `minha_review_id`.

---

## 6. `reviews` (`Review`)

Armazena as avaliações publicadas por usuários comuns (`usuario`) e pela crítica especializada (`critica`).

| Campo        | Tipo SQL / ORM          | Restrições                                                    | Descrição                                                 |
| ------------ | ----------------------- | ------------------------------------------------------------- | --------------------------------------------------------- |
| `id`         | `INT` (`int`)           | `PK`, `AUTO_INCREMENT`                                        | Identificador único da review.                            |
| `jogo_id`    | `INT` (`int`)           | `NOT NULL`, `FK -> jogos.id`, `ON DELETE CASCADE`, `INDEX`    | Jogo avaliado.                                            |
| `usuario_id` | `INT` (`int`)           | `NOT NULL`, `FK -> usuarios.id`, `ON DELETE CASCADE`, `INDEX` | Autor da review (`usuario` ou `critica`).                 |
| `nota`       | `FLOAT` (`float`)       | `NOT NULL`                                                    | Nota de `0.0` a `10.0` (arredondada para 1 casa decimal). |
| `status`     | `VARCHAR(30)` (`str`)   | `NOT NULL`, default `'Finalizado'`                            | `Finalizado`, `Jogando`, `Quero jogar` ou `Pausado`.      |
| `resumo`     | `VARCHAR(240)` (`str`)  | `NOT NULL`                                                    | Frase curta resumindo a avaliação (5 a 240 caracteres).   |
| `comentario` | `TEXT` (`str`)          | `NOT NULL`                                                    | Texto completo da análise (10 a 3000 caracteres).         |
| `criado_em`  | `DATETIME` (`datetime`) | `NOT NULL`, default UTC                                       | Data e hora da publicação.                                |

- **Restrição composta**: `UNIQUE (jogo_id, usuario_id)` (`uq_review_jogo_usuario`) — no máximo 1 review por usuário em cada jogo.
- **Relacionamentos**: `jogo` (`N:1`), `usuario` (`N:1`), `comentarios` (`1:N`, cascade), `votos` (`1:N`, cascade).
- **Atributos derivados**: `votos_uteis`, `usuario_votou_util`, `total_comentarios`.

---

## 7. `comentarios_review` (`ComentarioReview`)

Permite que usuários, crítica especializada e administradores comentem e discutam em cima de uma review publicada.

| Campo        | Tipo SQL / ORM          | Restrições                                                    | Descrição                                  |
| ------------ | ----------------------- | ------------------------------------------------------------- | ------------------------------------------ |
| `id`         | `INT` (`int`)           | `PK`, `AUTO_INCREMENT`                                        | Identificador único do comentário.         |
| `review_id`  | `INT` (`int`)           | `NOT NULL`, `FK -> reviews.id`, `ON DELETE CASCADE`, `INDEX`  | Review à qual o comentário pertence.       |
| `usuario_id` | `INT` (`int`)           | `NOT NULL`, `FK -> usuarios.id`, `ON DELETE CASCADE`, `INDEX` | Autor do comentário.                       |
| `conteudo`   | `TEXT` (`str`)          | `NOT NULL`                                                    | Texto do comentário (2 a 1000 caracteres). |
| `criado_em`  | `DATETIME` (`datetime`) | `NOT NULL`, default UTC                                       | Data e hora da publicação.                 |

- **Permissões**: qualquer usuário autenticado pode comentar; apenas o autor do comentário ou um `admin` pode excluí-lo.

---

## 8. `votos_review` (`VotoReview`)

Registra votos de utilidade ("Útil") dados por usuários autenticados às reviews.

| Campo        | Tipo SQL / ORM          | Restrições                                                    | Descrição                                      |
| ------------ | ----------------------- | ------------------------------------------------------------- | ---------------------------------------------- |
| `id`         | `INT` (`int`)           | `PK`, `AUTO_INCREMENT`                                        | Identificador único do voto.                   |
| `review_id`  | `INT` (`int`)           | `NOT NULL`, `FK -> reviews.id`, `ON DELETE CASCADE`, `INDEX`  | Review votada.                                 |
| `usuario_id` | `INT` (`int`)           | `NOT NULL`, `FK -> usuarios.id`, `ON DELETE CASCADE`, `INDEX` | Usuário que registrou o voto.                  |
| `util`       | `BOOLEAN` (`bool`)      | `NOT NULL`, default `TRUE`                                    | Indica que o usuário considerou a review útil. |
| `criado_em`  | `DATETIME` (`datetime`) | `NOT NULL`, default UTC                                       | Data e hora do voto.                           |

- **Restrição composta**: `UNIQUE (review_id, usuario_id)` (`uq_voto_review_usuario`) — cada usuário pode votar uma única vez por review (alternável via `POST /reviews/<id>/voto`).

---

## Tabelas associativas (`N:N`)

- **`jogo_generos`**: chave primária composta `(jogo_id, genero_id)`, ambas com `ON DELETE CASCADE`.
- **`jogo_plataformas`**: chave primária composta `(jogo_id, plataforma_id)`, ambas com `ON DELETE CASCADE`.
