# ADR-011: Base do frontend e sessão no navegador

- Status: Proposto
- Data: 2026-11-22

## Contexto
O ADR-002 define access token em memória e refresh token em cookie HttpOnly; o ADR-009 avisa que renovações simultâneas com o mesmo refresh token derrubam a sessão (reuso detectado). O frontend precisa respeitar isso.

## Decisão
- **Access token só em memória** (módulo `api/client.ts`). Nunca em `localStorage`/`sessionStorage`. Ao recarregar a página a sessão é restaurada chamando `POST /auth/refresh` com o cookie.
- **Renovação única (single-flight):** `refreshSession()` compartilha uma única promessa em andamento. Isso é obrigatório por causa do `StrictMode` do React em desenvolvimento (que executa efeitos duas vezes) e de requisições paralelas que recebem 401 ao mesmo tempo. Há testes para ambos os cenários.
- **Renovação automática em 401** (uma tentativa, depois repete a requisição). Rotas `/auth/*` não passam por ela. Se a renovação falha, o token é descartado e o `AuthProvider` volta ao estado anônimo.
- **Erros:** toda falha vira `ApiError` (status, código estável, `request_id`, erros por campo), a partir do Problem Details do backend. Falha de rede vira `network_error`.
- **Proteção de rotas** (`ProtectedRoute`) é só conveniência de interface; a autorização real continua no backend.
- **Error Boundary** global, sem exibir detalhes técnicos ao usuário.
- **Tipos da API:** gerados do OpenAPI com `npm run generate:api` (openapi-typescript), conforme o ADR-005. O `schema.d.ts` inicial é um **placeholder escrito à mão** e deve ser substituído pelo arquivo gerado; a verificação automática no CI ainda não existe (etapa 1.7).
- **TanStack Query** configurado (sem repetir erros 4xx), ainda sem consultas de dados; entra em uso a partir da Fase 2. Tailwind e demais bibliotecas previstas entram com as telas (etapa 1.6).

## Consequências
`credentials: "include"` em todas as chamadas exige CORS com credenciais no backend (já configurado). Frontend e API precisam ficar no mesmo site por causa do `SameSite=Strict`. Sem lockfile do npm ainda (etapa 1.7).
