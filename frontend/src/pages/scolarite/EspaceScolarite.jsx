import { useEffect, useState } from "react";
import api, { messageErreur } from "../../services/api";

export default function EspaceScolarite() {
  const [recs, setRecs] = useState([]);
  const [notes, setNotes] = useState({});
  const [fin, setFin] = useState("");
  const [periode, setPeriode] = useState({});
  const [message, setMessage] = useState("");

  const charger = async () => {
    try {
      const [r, p] = await Promise.all([api.get("/reclamations/"), api.get("/periodes/")]);
      setRecs(r.data);
      setPeriode(p.data);
    } catch (e) {
      setMessage(messageErreur(e));
    }
  };
  useEffect(() => { charger(); }, []);

  const agir = async (action, succes) => {
    try {
      await action();
      setMessage(succes);
      charger();
    } catch (e) {
      setMessage(messageErreur(e));
    }
  };

  const ouvrirPeriode = (e) => {
    e.preventDefault();
    agir(() => api.post("/periodes/", {
      date_debut: new Date().toISOString(),
      date_fin: new Date(fin).toISOString(),
    }), "Période ouverte.");
  };

  return (
    <main>
      {message && <p className="message" role="status">{message}</p>}
      <h2>Période de réclamation</h2>
      {periode.ouverte ? (
        <p>Ouverte jusqu’au {new Date(periode.date_fin).toLocaleString("fr-FR")}.</p>
      ) : (
        <form onSubmit={ouvrirPeriode}>
          <label>Date de fin
            <input type="datetime-local" required value={fin} onChange={(e) => setFin(e.target.value)} />
          </label>
          <button>Ouvrir la période</button>
        </form>
      )}

      <h2>Réclamations</h2>
      {recs.length === 0 && <p>Aucune réclamation reçue.</p>}
      {recs.map((r) => (
        <article key={r.id}>
          <h3>{r.etudiant}, {r.module} ({r.type.replace("_", " ").toLowerCase()})</h3>
          <p>{r.description}</p>
          {r.photo && <details><summary>Voir / masquer la photo</summary><img src={r.photo} alt="Copie jointe" style={{ maxWidth: "100%" }} /></details>}
          <p>Note actuelle : {r.note_actuelle}</p>
          {r.statut === "TRAITEE" ? <strong>Traitée</strong> : (
            <form onSubmit={(e) => {
              e.preventDefault();
              agir(() => api.patch(`/reclamations/${r.id}/`, { nouvelle_note: notes[r.id] || "" }), "Réclamation traitée.");
            }}>
              <label>Nouvelle note (vide si inchangée)
                <input type="number" min="0" max="20" step="0.25" value={notes[r.id] || ""}
                  onChange={(e) => setNotes({ ...notes, [r.id]: e.target.value })} />
              </label>
              <button>Marquer traitée</button>
            </form>
          )}
        </article>
      ))}
    </main>
  );
}
