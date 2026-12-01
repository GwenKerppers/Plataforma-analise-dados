# ADR-013: Modelo de datasets, versões e colunas

- Status: Proposto
- Data: 2026-11-30

## Contexto
O ADR-003 define que cada importação gera uma versão imutável e que as linhas ficam em Parquet no armazenamento de objetos, nunca no PostgreSQL. Faltava decidir como representar isso no banco.

## Decisão
- **`datasets`**: identidade lógica (nome) pertencente a um usuário (`owner_id`, `ON DELETE CASCADE`). Nome **único por usuário** (exato, sem distinguir maiúsculas apenas na busca). Datasets criados vazios e preenchidos por importações.
- **`dataset_versions`**: uma importação. Número sequencial por dataset (`version_number >= 1`, único). Estados: `PENDING_CONFIRMATION` → `PROCESSING` → `READY` ou `FAILED`. Guarda nome original (só exibição), hash SHA-256, tamanho, contagens, erro (código + detalhe curto) e as chaves de armazenamento do original e do Parquet.
- **Integridade no banco:** `READY` só é aceito com Parquet, contagem de linhas e de colunas preenchidos (nada fica disponível pela metade); status, tamanho e número de versão validados por `CHECK`; chaves de armazenamento únicas.
- **`dataset_columns`**: esquema de cada versão, com posição, nome normalizado (único na versão), nome original e tipo (`integer`, `float`, `boolean`, `datetime`, `string`). O esquema vive **só aqui**, sem cópia em JSON na versão.
- **Chaves de armazenamento geradas pelo sistema**, sob `datasets/{dataset_id}/...`; nenhum nome vindo do usuário entra numa chave. Excluir um dataset apaga o prefixo inteiro.
- **Isolamento:** todo acesso a dataset passa por `DatasetRepository` e exige o dono. Dataset de outro usuário responde 404, idêntico ao inexistente (mesmo código e mensagem). As respostas não expõem chaves de armazenamento.
- **Exclusão:** o armazenamento é limpo **antes** do banco (a limpeza pode ser repetida). Se o armazenamento falhar, responde 503 e o dataset continua existindo. É recusada com 409 enquanto houver versão em `PROCESSING`.
- **API:** `POST/GET /datasets`, `GET/PATCH/DELETE /datasets/{id}`, `GET /datasets/{id}/versions` e `.../versions/{numero}` (com colunas). Listagem paginada (`page`, `page_size` até 100, `sort` por nome/criação/atualização, `order`) e busca por trecho do nome, com `%` e `_` tratados como texto comum.

## Adiado
- **`dataset_importations`** (detalhes de cada importação: formato, codificação, delimitador, aba, avisos da prévia) nasce na etapa 2.4, quando o upload existir.
- **Auditoria** (`audit_logs`) ainda não existe; por ora criação e exclusão vão para o log estruturado.
- **Limpeza de importações não confirmadas** (expiração) será uma tarefa periódica, prevista para a etapa 2.5.

## Consequências
Apagar um **usuário** remove seus datasets no banco por cascata, mas **não** limpa o armazenamento: quando existir exclusão de conta, ela deverá apagar os prefixos de armazenamento antes. Nome único por usuário simplifica a interface (nova importação escolhe um dataset existente ou cria outro), mas impede dois datasets com o mesmo nome.
