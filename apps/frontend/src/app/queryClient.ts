import { QueryClient } from "@tanstack/react-query";

import { ApiError } from "../api/errors";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Erros 4xx não melhoram ao repetir; só repete falhas de rede/servidor, no máximo 2 vezes.
      retry: (failureCount, error) =>
        !(error instanceof ApiError && error.status >= 400 && error.status < 500) &&
        failureCount < 2,
      refetchOnWindowFocus: false,
    },
  },
});
