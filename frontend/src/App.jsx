import { Navigate, Route, Routes } from "react-router-dom";
import { RouteProtegee, accueilPourRole, useAuth } from "./common/AuthContext";
import Inscription from "./pages/auth/Inscription";
import AccueilEtudiant from "./pages/etudiant/AccueilEtudiant";
import LayoutScolarite from "./pages/scolarite/LayoutScolarite";
import TableauDeBord from "./pages/scolarite/TableauDeBord";
import Notes from "./pages/scolarite/Notes";
import Matieres from "./pages/scolarite/Matieres";
import Periodes from "./pages/scolarite/Periodes";
import Reclamations from "./pages/scolarite/Reclamations";
import Publication from "./pages/scolarite/Publication";
import Comptes from "./pages/scolarite/Comptes";
import InitialiserPeriode from "./pages/scolarite/InitialiserPeriode";

function Racine() {
  const { utilisateur, chargement } = useAuth();
  if (chargement) return null;
  return <Navigate to={utilisateur ? accueilPourRole(utilisateur.role) : "/inscription"} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Racine />} />
      <Route path="/inscription" element={<Inscription />} />
      {/* Anciennes adresses → page d'inscription */}
      <Route path="/connexion" element={<Navigate to="/inscription" replace />} />
      <Route path="/premiere-connexion" element={<Navigate to="/inscription" replace />} />

      {/* Juste après l'inscription : page plein écran, sans barre latérale */}
      <Route
        path="/scolarite/initialiser-periode"
        element={<RouteProtegee role="SCOLARITE"><InitialiserPeriode /></RouteProtegee>}
      />

      <Route
        path="/scolarite"
        element={<RouteProtegee role="SCOLARITE"><LayoutScolarite /></RouteProtegee>}
      >
        <Route index element={<TableauDeBord />} />
        <Route path="notes" element={<Notes />} />
        <Route path="matieres" element={<Matieres />} />
        <Route path="periodes" element={<Periodes />} />
        <Route path="reclamations" element={<Reclamations />} />
        <Route path="publication" element={<Publication />} />
        <Route path="comptes" element={<Comptes />} />
      </Route>

      {/* Partie étudiant : gérée par le coéquipier concerné */}
      <Route
        path="/etudiant/*"
        element={<RouteProtegee role="ETUDIANT"><AccueilEtudiant /></RouteProtegee>}
      />
      <Route path="*" element={<Racine />} />
    </Routes>
  );
}
