import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { aDesJetons, api, enregistrerJetons, quandDeconnecte } from "./api";
import { Logo } from "./ui";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [utilisateur, setUtilisateur] = useState(null);
  const [chargement, setChargement] = useState(aDesJetons());

  const deconnexion = useCallback(() => {
    enregistrerJetons(null);
    setUtilisateur(null);
  }, []);

  useEffect(() => {
    quandDeconnecte(() => setUtilisateur(null));
    if (!aDesJetons()) return;
    api("/auth/moi/")
      .then(setUtilisateur)
      .catch(deconnexion)
      .finally(() => setChargement(false));
  }, [deconnexion]);

  const connexion = async (username, password) => {
    const d = await api("/auth/connexion/", { method: "POST", body: { username, password } });
    enregistrerJetons({ access: d.access, refresh: d.refresh });
    setUtilisateur(d.utilisateur);
    return d.utilisateur;
  };

  // Première connexion : définit le mot de passe puis connecte directement.
  const definirMotDePasse = async (email, mot_de_passe, confirmation) => {
    const d = await api("/auth/definir-mot-de-passe/", {
      method: "POST",
      body: { email, mot_de_passe, confirmation },
    });
    enregistrerJetons({ access: d.access, refresh: d.refresh });
    setUtilisateur(d.utilisateur);
    return d.utilisateur;
  };

  return (
    <AuthContext.Provider value={{ utilisateur, chargement, connexion, definirMotDePasse, deconnexion }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);

export const accueilPourRole = (role) => (role === "SCOLARITE" ? "/scolarite" : "/etudiant");

/** Protège une route : connecté + rôle attendu. */
export function RouteProtegee({ role, children }) {
  const { utilisateur, chargement } = useAuth();
  const location = useLocation();
  if (chargement) return <div className="ecran-chargement"><Logo taille={72} className="logo-pulse" /></div>;
  if (!utilisateur) return <Navigate to="/inscription" replace state={{ depuis: location.pathname }} />;
  if (role && utilisateur.role !== role) return <Navigate to={accueilPourRole(utilisateur.role)} replace />;
  return children;
}
