import { defineConfig } from "orval";

// Regenerate with `bun run api:generate` (reads the committed openapi.json).
// Refresh that snapshot from a running API with `bun run api:fetch`.
export default defineConfig({
  postTracer: {
    input: { target: "./openapi.json" },
    output: {
      mode: "tags-split",
      target: "lib/api/generated",
      schemas: "lib/api/generated/model",
      client: "react-query",
      httpClient: "fetch",
      clean: true,
      override: {
        // FastAPI ids look like `list_campaigns_api_v1_campaigns__get`; keep the verb + noun.
        operationName: (operation) =>
          (operation.operationId ?? "").split("_api_v1")[0].replace(/_([a-z])/g, (_, c: string) => c.toUpperCase()),
        mutator: { path: "lib/api/fetcher.ts", name: "apiFetch" },
        query: { signal: true },
        // Return the payload itself; apiFetch throws ApiError for non-2xx responses.
        fetch: { includeHttpResponseReturnType: false },
      },
    },
  },
});
