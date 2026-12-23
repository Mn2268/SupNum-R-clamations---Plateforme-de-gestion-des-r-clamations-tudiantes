import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { LockOpen } from "lucide-react";
import { api } from "../../common/api";
import { useAuth } from "../../common/AuthContext";
import { Filigrane, Logo, SEMESTRES, depuis, useDonnees, useToast } from "../../common/ui";

/**
 * Affichée juste après l'inscription : ouvrir la période pendant laquelle
 * les étudiants pourront déposer leurs réclamations.
 */
export default function InitialiserPeriode() {
  const { utilisateur } = useAuth();
  const navigate = useNavigate();
  const notifier = useToast();
  const periodes = useDonnees(() => api("/scolarite/periodes/"), []);
  const active = (periodes.donnees || []).find((p) => p.est_ouverte);
  const [remplacer, setRemplacer] = useState(false);
  const [form, setForm] = useState({ libelle: "", semestre: "", date_fin_prevue: "" });
  const [erreur, setErreur] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const ouvrir = async (e) => {
    e.preventDefault();
    setErreur("");
    setEnvoi(true);
    try {
      if (active) await api(`/scolarite/periodes/${active.id}/fermer/`, { method: "POST" });
      const p = await api("/scolarite/periodes/", {
        method: "POST",
        body: {
          libelle: form.libelle.trim(),
          semestre: form.semestre,
          // Fin de journée de la date choisie.
          date_fin_prevue: form.date_fin_prevue ? new Date(`${form.date_fin_prevue}T23:59`).toISOString() : null,
        },
      });
      await api(`/scolarite/periodes/${p.id}/ouvrir/`, { method: "POST" });
      notifier(`Période « ${p.libelle} » ouverte : les étudiants peuvent réclamer.`);
      navigate("/scolarite", { replace: true });
    } catch (err) {
      setErreur(err.message);
      setEnvoi(false);
    }
  };

  const formulaire = !active || remplacer;

  return (
    <div className="auth">
      <Filigrane />
      <div className="auth-carte carte-init">
        <Logo taille={96} className="logo-medaillon" />
        <div className="auth-entete">
          <p className="auth-institut">Bienvenue {utilisateur.first_name || utilisateur.email}</p>
          <h1>Initialiser la période de réclamation</h1>
        </div>

        {periodes.chargement && !periodes.donnees ? (
          <div className="squelette-page"><span className="loader" /></div>
        ) : formulaire ? (
          <form className="auth-form" onSubmit={ouvrir}>
            {active && (
              <p className="alerte">« {active.libelle} » sera fermée et remplacée par la nouvelle période.</p>
            )}
            <label className="champ">
              <span>Nom de la période</span>
              <input autoFocus required placeholder="ex. Session normale S1 — 2026" value={form.libelle} onChange={set("libelle")} />
            </label>
            <div className="form-ligne">
              <label className="champ">
                <span>Semestre concerné</span>
                <select value={form.semestre} onChange={set("semestre")}>
                  <option value="">Tous les semestres</option>
                  {SEMESTRES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </label>
              <label className="champ">
                <span>Date de fin prévue</span>
                <input type="date" min={new Date().toISOString().slice(0, 10)}
                  value={form.date_fin_prevue} onChange={set("date_fin_prevue")} />
              </label>
            </div>

            {erreur && <p className="alerte">{erreur}</p>}

            <button className="btn btn-primaire btn-large" disabled={envoi}>
              <LockOpen size={17} /> {envoi ? "Ouverture…" : "Ouvrir la période"}
            </button>
            <p className="auth-pied">
              {active
                ? <button type="button" className="btn-lien" onClick={() => setRemplacer(false)}>Annuler</button>
                : <Link to="/scolarite">Plus tard</Link>}
            </p>
          </form>
        ) : (
          <div className="auth-form">
            <div className="periode-en-cours">
              <span className="pastille-noire" />
              <div>
                <strong>{active.libelle}</strong>
                <small className="muted">
                  Déjà ouverte {depuis(active.ouverte_le)} · {active.nombre_reclamations} réclamation(s) reçue(s)
                </small>
              </div>
            </div>
            <Link className="btn btn-primaire btn-large" to="/scolarite" replace>Continuer avec cette période</Link>
            <button className="btn btn-large" onClick={() => setRemplacer(true)}>Fermer et ouvrir une nouvelle période</button>
          </div>
        )}
      </div>
    </div>
  );
}
