import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import { useAuth } from "./context/useAuth";
import Login from "./pages/auth/Login";
import EspaceEtudiant from "./pages/etudiant/EspaceEtudiant";
import EspaceScolarite from "./pages/scolarite/EspaceScolarite";
import GestionScolarite from "./pages/scolarite/GestionScolarite";
import MotDePasse from "./pages/auth/MotDePasse";
import "./espaces.css";

function Accueil() {
  const { user, logout } = useAuth();
  return (
    <div className="espace">
      <header>
        <strong>SupNum Réclamations</strong>
        <span>{user?.prenom} {user?.nom}</span>
        <button onClick={logout}>Se déconnecter</button>
      </header>
      {user && <MotDePasse />}
      {user?.role === "etudiant" && <EspaceEtudiant />}
      {user?.role === "scolarite" && <><EspaceScolarite /><GestionScolarite /></>}
      {!["etudiant", "scolarite"].includes(user?.role) && <p>Ce compte n’a pas d’espace.</p>}
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route element={<ProtectedRoute />}>
            <Route path="/session" element={<Accueil />} />
          </Route>
          <Route path="*" element={<Navigate to="/session" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
