# ADR-007: Servidor S3 compatível para desenvolvimento

- Status: Aceito (RustFS)
- Data: 2026-11-30

## Contexto
O ADR-003 previa MinIO. Na validação da Fase 0 as imagens `minio/minio` deixaram de ser baixáveis e o repositório do MinIO foi arquivado em 2026. Foi preciso escolher outro servidor S3 para o desenvolvimento.

## Alternativas avaliadas
- **RustFS** (Apache 2.0): mesmas portas do MinIO (API 9000, console 9001), configuração por variáveis de ambiente, simples de subir. Projeto jovem (versão 1.0 em 2026).
- **SeaweedFS** (Apache 2.0): mais maduro e testado, mas com arquitetura própria e credenciais por arquivo de configuração.
- **Garage** (AGPLv3): lacunas de compatibilidade (sem políticas de bucket, ACLs nem versionamento de bucket) e topologia a configurar. Descartado.

## Decisão
**RustFS** em desenvolvimento, em um serviço `rustfs` do Compose: API S3 só na rede interna (`http://rustfs:9000`), console web só em `127.0.0.1:9001`, dados no volume `rustfs_data`, credenciais em `S3_ACCESS_KEY`/`S3_SECRET_KEY`.

- A aplicação fala com a interface `ObjectStorage` (`infrastructure/storage.py`), implementada sobre boto3 com endereçamento por caminho e checksums só quando o protocolo exige. Trocar de servidor (outro S3, Amazon S3) é mudança de configuração.
- **O bucket é criado pela própria aplicação** na inicialização (API S3 padrão), sem depender de utilitários de linha de comando do servidor. A API sobe mesmo se o storage estiver fora; `/health/ready` mostra `storage: error`.
- **Imagem:** `rustfs/rustfs:latest` por padrão, configurável em `S3_IMAGE`. As fontes consultadas divergem sobre o número de versão (1.0.1 contra v2.3.1 na documentação oficial), então a versão não foi cravada; após o primeiro sucesso, travar pelo digest (`docker image inspect rustfs/rustfs:latest --format "{{index .RepoDigests 0}}"`).
- Operações em lote do S3 (`DeleteObjects`) não são usadas: a remoção por prefixo apaga um objeto por vez, pois a compatibilidade dessa operação varia entre servidores.

## Consequências
Os testes de armazenamento rodam contra um servidor real (bucket `<bucket>-test`), inclusive um envio multipart de 12 MB. O CI sobe um serviço RustFS; ele ainda não foi executado e pode exigir ajuste. O RustFS é jovem: se aparecer incompatibilidade, a troca por SeaweedFS fica restrita ao Compose e ao CI. Nada disto é para produção: lá, usar um S3 gerenciado ou um servidor operado com credenciais próprias.
