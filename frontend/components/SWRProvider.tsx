"use client";

import { SWRConfig } from "swr";

export default function SWRProvider({ children }: { children: React.ReactNode }) {
  return (
    <SWRConfig
      value={{
        revalidateOnFocus: true,
        revalidateOnReconnect: true,
        errorRetryCount: 5,
        errorRetryInterval: 3000,
        dedupingInterval: 10000,
      }}
    >
      {children}
    </SWRConfig>
  );
}
