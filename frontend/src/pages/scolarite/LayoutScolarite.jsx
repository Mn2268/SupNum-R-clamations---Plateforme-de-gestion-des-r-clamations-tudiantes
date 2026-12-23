import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  BookOpen, CalendarClock, ClipboardList, LayoutDashboard, LogOut, MessageSquareWarning, Send, Users,
} from "lucide-react";
import { api } from "../../common/api";
import { useAuth } from "../../common/AuthContext";
import { Logo } from "../../common/ui";

const MENU = [
  { to: "/scolarite", label: "Tableau de bord", icone: LayoutDashboard, fin: true },
  { to: "/scolarite/reclamations", label: "Réclamations", icone: MessageSquareWarning, compteur: true },
  { to: "/scolarite/notes", label: "Notes", icone: ClipboardList },
  { to: "/scolarite/matieres", label: "Matières", icone: BookOpen },
  { to: "/scolarite/periodes", label: "Périodes", icone: CalendarClock },
  { to: "/scolarite/publication", label: "Notes finales", icone: Send },
  { to: "/scolarite/comptes", label: "Administrateurs", icone: Users },
];

export default function LayoutScolarite() {
  const { utilisateur, deconnexion } = useAuth();
  const location = useLocation();
  const [resume, setResume] = useState(null);

  // Rafraîchit le compteur et l'état de la période à chaque navigation.
  useEffect(() => {
    api("/scolarite/tableau-de-bord/").then(setResume).catch(() => {});
  }, [location.pathname, location.search]);

  const enAttente = resume?.reclamations.en_attente ?? 0;
  const periode = resume?.periode_active;

  return (
    <div className="app">
      <aside className="barre">
        <div className="barre-marque">
          <Logo taille={76} />
          <div>
            <strong>SupNum Réclamations</strong>
            <small>Espace scolarité</small>
          </div>
        </div>

        <div className={`barre-periode ${periode ? "ouverte" : ""}`}>
          <span className="pastille" />
          <div>
            <small>Réclamations</small>
            <strong>{periode ? "Période ouverte" : "Période fermée"}</strong>
            {periode && <em>{periode.libelle}</em>}
          </div>
        </div>

        <nav>
          {MENU.map(({ to, label, icone: Icone, fin, compteur }) => (
            <NavLink key={to} to={to} end={fin} className="barre-lien">
              <Icone size={18} strokeWidth={1.8} />
              <span>{label}</span>
              {compteur && enAttente > 0 && <b className="compteur">{enAttente}</b>}
            </NavLink>
          ))}
        </nav>

        <div className="barre-pied">
          <div className="barre-user">
            <strong>{utilisateur.nom_complet}</strong>
            <small>{utilisateur.email}</small>
          </div>
          <button className="btn-icone" onClick={deconnexion} title="Se déconnecter">
            <LogOut size={17} />
          </button>
        </div>
      </aside>

      <main className="contenu">
        <Outlet context={{ resume, rafraichirResume: () => api("/scolarite/tableau-de-bord/").then(setResume) }} />
      </main>
    </div>
  );
}
