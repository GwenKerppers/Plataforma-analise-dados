# ADR-012: Recuperação de senha

- Status: Proposto
- Data: 2026-11-28

## Contexto
O sistema precisa permitir redefinir a senha sem expor se uma conta existe e sem criar um caminho fácil de tomada de conta. Ainda não há provedor de e-mail.

## Decisão
- **Pedido** (`POST /auth/password-reset/request`): resposta `202` idêntica exista o e-mail ou não. Só gera token para usuário existente e ativo. Falha no envio é registrada no log e **não** altera a resposta.
- **Token:** 32 bytes aleatórios, guardado só como SHA-256 (`password_reset_tokens`), **validade de 30 minutos** (configurável), **uso único**. Um novo pedido invalida o anterior, então só o link mais recente vale.
- **Link:** `FRONTEND_BASE_URL/reset-password#token=...`. O token vai no **fragmento** (`#`), que o navegador não envia ao servidor nem no cabeçalho `Referer`; a página o lê uma vez e o remove da barra de endereço, e o `index.html` usa `referrer: no-referrer`.
- **Confirmação** (`POST /auth/password-reset/confirm`): token inválido, expirado, já usado ou de usuário inativo respondem o mesmo `400 invalid_reset_token`. A senha nova segue a mesma regra do cadastro (12 a 128 caracteres). Um `422` por senha fraca **não consome** o token. Ao concluir, **todas as sessões do usuário são revogadas** (motivo `logout`, para não alterar a restrição do banco) e os demais tokens pendentes são invalidados.
- **Rate limiting:** pedido 10/hora por IP e 3/hora por e-mail; confirmação 20/hora por IP.
- **Envio de e-mail por interface** (`EmailSender`). O único adaptador, `LogEmailSender`, **não envia nada**: grava o link no log, e é **recusado fora de `ENVIRONMENT=development`** (a aplicação não sobe). Assim nada em produção finge enviar e-mail. Antes de qualquer uso real é preciso implementar um adaptador SMTP ou de serviço de e-mail.
- **Efeito colateral aceito:** o log de desenvolvimento contém o link com o token, o que contraria a regra geral de não registrar tokens; por isso o adaptador é restrito ao desenvolvimento.
- Nesta mesma etapa: `PATCH /users/me` (só `full_name`; campos extras, como e-mail, são rejeitados com 422).

## Consequências
Troca de e-mail e verificação de e-mail ficam fora desta fase. Como o pedido responde sempre igual, o usuário não sabe se o e-mail foi enviado; a mensagem da tela é genérica de propósito. Sem e-mail real, a recuperação só funciona em desenvolvimento (o link aparece em `docker compose logs backend`).
