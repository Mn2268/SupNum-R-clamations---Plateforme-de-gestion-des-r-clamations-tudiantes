import { useState } from "react";
import { useOutletContext } from "react-router-dom";
import { CalendarClock, Lock, LockOpen, Plus, Trash2 } from "lucide-react";
import { api } from "../../common/api";
import { EnTetePage, Modale, SEMESTRES, Tampon, Vide, depuis, formatDate, useDonnees, useToast } from "../../common/ui";

export default function Periodes() {
  const periodes = useDonnees(() => api("/scolarite/periodes/"), []);
  const { rafraichirResume } = useOutletContext();
  const [creation, setCreation] = useState(false);
  const notifier = useToast();
  const liste = periodes.donnees || [];
  const active = liste.find((p) => p.est_ouverte);

  const agir = async (p, action) => {
    if (action === "fermer" && !confirm(`Fermer « ${p.libelle} » ? Les étudiants ne pourront plus déposer de réclamation.`)) return;
    try {
      if (action === "supprimer") await api(`/scolarite/periodes/${p.id}/`, { method: "DELETE" });
      else await api(`/scolarite/periodes/${p.id}/${action}/`, { method: "POST" });
      notifier({ ouvrir: "Période ouverte : les étudiants peuvent réclamer.", fermer: "Période fermée.", supprimer: "Période supprimée." }[action]);
      periodes.recharger();
      rafraichirResume();
    } catch (e) {
      notifier(e.message, "erreur");
    }
  };

  return (
    <div className="page">
      <EnTetePage surtitre="Calendrier" titre="Périodes de réclamation">
        <button className="btn btn-primaire" onClick={() => setCreation(true)}><Plus size={16} /> Nouvelle période</button>
      </EnTetePage>

      <section className={`interrupteur-periode ${active ? "ouverte" : ""}`}>
        <div>
          <p className="surtitre">{active ? "En cours" : "État actuel"}</p>
          <h2>{active ? active.libelle : "Aucune période ouverte"}</h2>
          <p className="muted">
            {active
              ? `Ouverte ${depuis(active.ouverte_le)}${active.date_fin_prevue ? ` · fin prévue le ${formatDate(active.date_fin_prevue, false)}` : ""} · ${active.nombre_reclamations} réclamation(s), dont ${active.en_attente} en attente`
              : "Une seule période peut être ouverte à la fois. Ouvrez-en une ci-dessous."}
          </p>
        </div>
        {active && (
          <button className="interrupteur on" onClick={() => agir(active, "fermer")} aria-label="Fermer la période">
            <span><Lock size={14} /></span> Fermer
          </button>
        )}
      </section>

      <div className="carte">
        {liste.length === 0 && !periodes.chargement ? (
          <Vide icone={CalendarClock} titre="Aucune période" texte="Créez la première période de réclamation." />
        ) : (
          <ul className="frise">
            {liste.map((p) => (
              <li key={p.id} className={p.est_ouverte ? "ouverte" : ""}>
                <span className="frise-point" />
                <div className="frise-corps">
                  <div className="frise-titre">
                    <strong>{p.libelle}</strong>
                    {p.semestre && <span className="mono code">{p.semestre}</span>}
                    <Tampon statut={p.est_ouverte ? "OUVERTE" : "FERMEE"} petit />
                  </div>
                  <small className="muted">
                    {p.ouverte_le ? `Ouverte le ${formatDate(p.ouverte_le)}` : "Jamais ouverte"}
                    {p.fermee_le && ` · fermée le ${formatDate(p.fermee_le)}`}
                    {` · ${p.nombre_reclamations} réclamation(s)`}
                    {p.en_attente > 0 && ` · ${p.en_attente} en attente`}
                  </small>
                </div>
                <div className="frise-actions">
                  {p.est_ouverte ? (
                    <button className="btn" onClick={() => agir(p, "fermer")}><Lock size={15} /> Fermer</button>
                  ) : (
                    <button className="btn" disabled={Boolean(active)} title={active ? "Fermez d'abord la période en cours" : ""}
                      onClick={() => agir(p, "ouvrir")}><LockOpen size={15} /> {p.ouverte_le ? "Rouvrir" : "Ouvrir"}</button>
                  )}
                  {!p.est_ouverte && p.nombre_reclamations === 0 && (
                    <button className="btn-icone danger" title="Supprimer" onClick={() => agir(p, "supprimer")}><Trash2 size={15} /></button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>

      {creation && <ModaleCreation onFermer={() => setCreation(false)} onFait={() => { setCreation(false); periodes.recharger(); }} />}
    </div>
  );
}

function ModaleCreation({ onFermer, onFait }) {
  const [form, setForm] = useState({ libelle: "", semestre: "", date_fin_prevue: "" });
  const [erreur, setErreur] = useState("");
  const notifier = useToast();

  const soumettre = async (e) => {
    e.preventDefault();
    try {
      await api("/scolarite/periodes/", {
        method: "POST",
        body: { ...form, date_fin_prevue: form.date_fin_prevue ? new Date(form.date_fin_prevue).toISOString() : null },
      });
      notifier("Période créée. Ouvrez-la quand vous êtes prêt.");
      onFait();
    } catch (err) {
      setErreur(err.message);
    }
  };

  return (
    <Modale titre="Nouvelle période" sousTitre="Elle est créée fermée." onFermer={onFermer}>
      <form className="form" onSubmit={soumettre}>
        <label className="champ">
          <span>Libellé</span>
          <input required autoFocus placeholder="ex. Session normale S3" value={form.libelle}
            onChange={(e) => setForm({ ...form, libelle: e.target.value })} />
        </label>
        <div className="form-ligne">
          <label className="champ">
            <span>Semestre concerné</span>
            <select value={form.semestre} onChange={(e) => setForm({ ...form, semestre: e.target.value })}>
              <option value="">Tous les semestres</option>
              {SEMESTRES.map((s) => <option key={s}>{s}</option>)}
            </select>
          </label>
          <label className="champ">
            <span>Fin prévue (indicative)</span>
            <input type="datetime-local" value={form.date_fin_prevue}
              onChange={(e) => setForm({ ...form, date_fin_prevue: e.target.value })} />
          </label>
        </div>
        {erreur && <p className="alerte alerte-erreur">{erreur}</p>}
        <footer className="modale-pied">
          <button type="button" className="btn" onClick={onFermer}>Annuler</button>
          <button className="btn btn-primaire">Créer</button>
        </footer>
      </form>
    </Modale>
  );
}
