// 👉 Espace étudiant — à développer par le coéquipier « étudiant ».
// Réutiliser api() et useAuth() depuis src/common/.
import { useAuth } from "../../common/AuthContext";

export default function AccueilEtudiant() {
  const { utilisateur, deconnexion } = useAuth();
  return (
    <div className="ecran-chargement" style={{ flexDirection: "column", gap: 16 }}>
      <h1 className="serif">Bonjour {utilisateur.first_name}</h1>
      <p className="muted">L'espace étudiant est en cours de construction.</p>
      <button className="btn" onClick={deconnexion}>Se déconnecter</button>
    </div>
  );
}
