import { useEffect, useState } from "react";
import { useOutletContext, useSearchParams } from "react-router-dom";
import { CheckCheck, Inbox, Minus, Plus, Quote, Search, X } from "lucide-react";
import { api } from "../../common/api";
import {
  ChiffreNote, EnTetePage, SEMESTRES, Tampon, Vide, depuis, formatDate, formatNote, useDonnees, useToast,
} from "../../common/ui";

const ONGLETS = [
  ["EN_ATTENTE", "En attente"],
  ["TRAITEE", "Traitées"],
  ["", "Toutes"],
];

export default function Reclamations() {
  const [params, setParams] = useSearchParams();
  const statut = params.has("statut") ? params.get("statut") : "EN_ATTENTE";
  const q = params.get("q") || "";
  const semestre = params.get("semestre") || "";
  const idSel = Number(params.get("id")) || null;
  const { rafraichirResume } = useOutletContext();

  const maj = (changes) => {
    const p = new URLSearchParams(params);
    Object.entries(changes).forEach(([k, v]) => (v === null ? p.delete(k) : p.set(k, v)));
    setParams(p, { replace: true });
  };

  const liste = useDonnees(
    () => api("/scolarite/reclamations/", { params: { statut, q, semestre } }),
    [statut, q, semestre]
  );
  const items = liste.donnees || [];
  const selection = items.find((r) => r.id === idSel) || null;

  // Sélectionne automatiquement la première réclamation si aucune n'est choisie.
  useEffect(() => {
    if (!idSel && items.length && window.innerWidth > 1000) maj({ id: items[0].id });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [items, idSel]);

  const apresTraitement = async (rec) => {
    await liste.recharger();
    rafraichirResume();
    // Passe à la suivante en attente.
    const suivante = items.find((r) => r.id !== rec.id && r.statut === "EN_ATTENTE");
    if (statut === "EN_ATTENTE") maj({ id: suivante ? suivante.id : null });
  };

  return (
    <div className="page page-pleine">
      <EnTetePage surtitre="Traitement" titre="Réclamations" />

      <div className="barre-outils">
        <div className="segments">
          {ONGLETS.map(([v, l]) => (
            <button key={v} className={statut === v ? "actif" : ""} onClick={() => maj({ statut: v, id: null })}>{l}</button>
          ))}
        </div>
        <label className="recherche">
          <Search size={16} />
          <input placeholder="Étudiant, matricule, matière…" defaultValue={q}
            onChange={(e) => maj({ q: e.target.value || null })} />
        </label>
        <select value={semestre} onChange={(e) => maj({ semestre: e.target.value || null })}>
          <option value="">Tous les semestres</option>
          {SEMESTRES.map((s) => <option key={s}>{s}</option>)}
        </select>
      </div>

      <div className="partage">
        <section className="carte liste-recl">
          {liste.chargement && !liste.donnees ? (
            <div className="squelette-page"><span className="loader" /></div>
          ) : items.length === 0 ? (
            <Vide icone={statut === "EN_ATTENTE" ? CheckCheck : Inbox}
              titre={statut === "EN_ATTENTE" ? "Tout est traité" : "Aucune réclamation"}
              texte={statut === "EN_ATTENTE" ? "Aucune réclamation n'attend de réponse." : "Aucun résultat pour ces filtres."} />
          ) : (
            <ul>
              {items.map((r) => (
                <li key={r.id}>
                  <button className={`recl-item ${r.id === idSel ? "actif" : ""}`} onClick={() => maj({ id: r.id })}>
                    <div className="recl-haut">
                      <strong>{r.etudiant.nom_complet}</strong>
                      <small className="muted">{depuis(r.creee_le)}</small>
                    </div>
                    <div className="recl-bas">
                      <span className="mono code">{r.note.matiere_detail.code}</span>
                      <span className="mono muted">{r.etudiant.matricule}</span>
                      <span className="recl-note">{formatNote(r.note_avant)}
                        {r.note_apres && r.note_apres !== r.note_avant && <> → <b>{formatNote(r.note_apres)}</b></>}
                      </span>
                      <Tampon statut={r.statut} petit />
                    </div>
                    <p className="recl-extrait">{r.motif}</p>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="carte detail-recl">
          {selection ? (
            <Detail key={selection.id} rec={selection} onTraitee={apresTraitement} onFermer={() => maj({ id: null })} />
          ) : (
            <Vide icone={Inbox} titre="Sélectionnez une réclamation" texte="Son détail et le formulaire de traitement s'afficheront ici." />
          )}
        </section>
      </div>
    </div>
  );
}

function Detail({ rec, onTraitee, onFermer }) {
  const notifier = useToast();
  const [decision, setDecision] = useState("ACCEPTEE");
  const [valeur, setValeur] = useState(Number(rec.note_avant));
  const [reponse, setReponse] = useState("");
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState("");

  const ecart = Number(valeur) - Number(rec.note_avant);
  const ajuster = (d) => setValeur((v) => Math.min(20, Math.max(0, Math.round((Number(v) + d) * 4) / 4)));

  const traiter = async (e) => {
    e.preventDefault();
    setErreur("");
    setEnvoi(true);
    try {
      await api(`/scolarite/reclamations/${rec.id}/traiter/`, {
        method: "POST",
        body: { decision, reponse, ...(decision === "ACCEPTEE" ? { nouvelle_valeur: String(valeur) } : {}) },
      });
      notifier(decision === "ACCEPTEE" ? "Note modifiée — réclamation traitée." : "Réclamation rejetée et marquée traitée.");
      onTraitee(rec);
    } catch (err) {
      setErreur(err.message);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <article className="detail">
      <header className="detail-entete">
        <div>
          <p className="surtitre">Réclamation n° {rec.id} · {rec.periode}</p>
          <h2>{rec.etudiant.nom_complet}</h2>
          <p className="muted"><span className="mono">{rec.etudiant.matricule}</span> · {rec.etudiant.filiere || "—"} · déposée le {formatDate(rec.creee_le)}</p>
        </div>
        <button className="btn-icone fermer-mobile" onClick={onFermer}><X size={18} /></button>
      </header>

      <div className="detail-matiere">
        <div>
          <small className="muted">Matière</small>
          <strong><span className="mono code">{rec.note.matiere_detail.code}</span> {rec.note.matiere_detail.intitule}</strong>
          <small className="muted">{rec.note.matiere_detail.semestre} · {rec.note.matiere_detail.credits} crédits</small>
        </div>
        <ChiffreNote valeur={rec.note_avant} taille="l" />
      </div>

      <blockquote className="motif">
        <Quote size={20} />
        <p>{rec.motif}</p>
      </blockquote>

      {rec.statut === "EN_ATTENTE" ? (
        <form className="traitement" onSubmit={traiter}>
          <h3>Décision</h3>
          <div className="choix-decision">
            <button type="button" className={decision === "ACCEPTEE" ? "actif vert" : ""} onClick={() => setDecision("ACCEPTEE")}>
              <strong>Fondée</strong><small>Modifier la note</small>
            </button>
            <button type="button" className={decision === "REJETEE" ? "actif rouge" : ""} onClick={() => setDecision("REJETEE")}>
              <strong>Non fondée</strong><small>Conserver la note</small>
            </button>
          </div>

          {decision === "ACCEPTEE" && (
            <div className="nouvelle-note">
              <span className="muted">Nouvelle note</span>
              <div className="stepper">
                <button type="button" onClick={() => ajuster(-0.25)}><Minus size={16} /></button>
                <input type="number" min="0" max="20" step="0.25" value={valeur} onChange={(e) => setValeur(e.target.value)} />
                <button type="button" onClick={() => ajuster(0.25)}><Plus size={16} /></button>
              </div>
              <span className={`ecart ${ecart > 0 ? "plus" : ecart < 0 ? "moins" : ""}`}>
                {formatNote(rec.note_avant)} → {formatNote(valeur)}
                {ecart !== 0 && ` (${ecart > 0 ? "+" : ""}${formatNote(ecart)})`}
              </span>
            </div>
          )}

          <label className="champ">
            <span>Réponse à l'étudiant {decision === "REJETEE" ? "(obligatoire)" : "(facultative)"}</span>
            <textarea rows={3} value={reponse} onChange={(e) => setReponse(e.target.value)}
              placeholder={decision === "REJETEE" ? "Après vérification de la copie, la note est confirmée…" : "Erreur de report corrigée…"} />
          </label>

          {erreur && <p className="alerte alerte-erreur">{erreur}</p>}
          <button className={`btn btn-large ${decision === "REJETEE" ? "btn-rouge" : "btn-primaire"}`} disabled={envoi}>
            <CheckCheck size={18} /> {envoi ? "Enregistrement…" : "Marquer comme traitée"}
          </button>
        </form>
      ) : (
        <div className="resultat">
          <Tampon statut={rec.statut} />
          <div className="resultat-notes">
            <ChiffreNote valeur={rec.note_avant} taille="s" />
            <span>→</span>
            <ChiffreNote valeur={rec.note_apres} taille="m" />
          </div>
          {rec.reponse && <p className="reponse">« {rec.reponse} »</p>}
          <small className="muted">Traitée par {rec.traitee_par || "—"} le {formatDate(rec.traitee_le)}</small>
        </div>
      )}
    </article>
  );
}
