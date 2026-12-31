"use client";

import { useState, type ReactNode } from "react";
import { QueryCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Shell } from "@/components/shell";
import { ApiError } from "@/lib/api/fetcher";
import { setConnection } from "@/lib/connection";
import { retry } from "@/lib/data";
import { SettingsProvider } from "@/lib/settings";

function makeClient() {
  return new QueryClient({
    // Every request feeds the header's connection indicator.
    queryCache: new QueryCache({
      onSuccess: () => setConnection({ ok: true, message: "" }),
      onError: (error) => {
        // A server-side error still means we reached the API.
        const unavailable = error instanceof ApiError && error.unavailable;
        setConnection({ ok: !unavailable, message: error.message });
      },
    }),
    defaultOptions: {
      queries: { staleTime: 15_000, retry, refetchOnWindowFocus: true },
    },
  });
}

export function Providers({ children }: { children: ReactNode }) {
  const [client] = useState(makeClient);
  return (
    <QueryClientProvider client={client}>
      <SettingsProvider>
        <Shell>{children}</Shell>
      </SettingsProvider>
    </QueryClientProvider>
  );
}
