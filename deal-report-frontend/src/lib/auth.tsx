import { createContext, useContext, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { api, ApiError } from "../api/client";
import type { Me } from "../api/types";

interface AuthCtx {
  me: Me | null;
  loading: boolean;
  loginHref: string;
  logout: () => Promise<void>;
}

const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        setMe(await api.me());
      } catch (e) {
        if (e instanceof ApiError && e.status === 401) {
          setMe(null);
        } else {
          throw e;
        }
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const value: AuthCtx = {
    me,
    loading,
    loginHref: api.loginUrl(window.location.href),
    logout: async () => {
      await api.logout();
      setMe(null);
    },
  };

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth(): AuthCtx {
  const v = useContext(Ctx);
  if (!v) throw new Error("AuthProvider missing");
  return v;
}
