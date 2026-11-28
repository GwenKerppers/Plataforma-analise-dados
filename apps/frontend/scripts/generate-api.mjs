// Gera os tipos TypeScript a partir do OpenAPI do backend (ADR-005).
// Uso: com o backend no ar, `npm run generate:api` (OPENAPI_URL sobrescreve o endereço).
import { spawnSync } from "node:child_process";

const url = process.env.OPENAPI_URL ?? "http://localhost:8000/openapi.json";
const result = spawnSync("npx", ["openapi-typescript", url, "-o", "src/api/schema.d.ts"], {
  stdio: "inherit",
  shell: true,
});
process.exit(result.status ?? 1);
