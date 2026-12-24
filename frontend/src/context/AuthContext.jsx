import { useState } from "react";
import AuthContext from "./AuthContextBase";

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const savedUser = localStorage.getItem("auth_user");

    try {
      return savedUser ? JSON.parse(savedUser) : null;
    } catch {
      localStorage.removeItem("auth_user");
      return null;
    }
  });

  const [accessToken, setAccessToken] = useState(
    () => localStorage.getItem("access_token")
  );

  const login = (session) => {
    const { access, refresh, user } = session;

    if (!access) {
      throw new Error("Token d'accès manquant.");
    }

    localStorage.setItem("access_token", access);

    if (refresh) {
      localStorage.setItem("refresh_token", refresh);
    }

    if (user) {
      localStorage.setItem("auth_user", JSON.stringify(user));
    }

    setAccessToken(access);
    setUser(user || null);
  };

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    localStorage.removeItem("auth_user");

    setAccessToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        accessToken,
        isAuthenticated: Boolean(accessToken),
        login,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
