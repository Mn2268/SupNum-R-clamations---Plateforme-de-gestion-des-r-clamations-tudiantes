import { useEffect, useState } from "react";
import api, { messageErreur } from "../../services/api";

const TYPES = { DEVOIR_ECRIT: "Devoir écrit", DEVOIR_PRATIQUE: "Devoir pratique", EXAMEN: "Examen" };
const STATUTS = { EN_COURS: "En cours", TRAITEE: "Traitée" };

export default function EspaceEtudiant() {
  const [d, setD] = useState({ notes: [], recs: [], notifs: [], periode: {} });
  const [choix, setChoix] = useState(null);
  const [description, setDescription] = useState("");
  const [photo, setPhoto] = useState(null);
  const [message, setMessage] = useState("");

  const charger = async () => {
    try {
      const [n, r, m, p] = await Promise.all(
        ["/notes/", "/reclamations/", "/notifications/", "/periodes/"].map((u) => api.get(u))
      );
      setD({ notes: n.data, recs: r.data, notifs: m.data, periode: p.data });
    } catch (e) {
      setMessage(messageErreur(e));
    }
  };
  useEffect(() => { charger(); }, []);

  const ouvrir = (note) => { setChoix(note); setDescription(""); setPhoto(null); setMessage(""); };

  const envoyer = async (e) => {
    e.preventDefault();
    const corps = new FormData();
    corps.append("note", choix.id);
    corps.append("description", description);
    if (photo) corps.append("photo", photo);
    try {
      await api.post("/reclamations/", corps);
      setChoix(null);
      setMessage("Réclamation envoyée.");
      charger();
    } catch (err) {
      setMessage(messageErreur(err));
    }
  };

  return (
    <main>
      {message && <p className="message" role="status">{message}</p>}
      <h2>Mes notes</h2>
      <p>{d.periode.ouverte ? "La période de réclamation est ouverte." : "La période de réclamation est fermée."}</p>
      <div className="table">
        <table>
          <thead><tr><th>Module</th><th>Matière</th><th>Évaluation</th><th>Note</th><th>Réclamation</th></tr></thead>
          <tbody>
            {d.notes.map((n) => (
              <tr key={n.id}>
                <td>{n.module}</td>
                <td>{n.code_matiere} {n.matiere}</td>
                <td>{TYPES[n.type]}</td>
                <td>{n.valeur}</td>
                <td>
                  {n.reclamation_statut ? STATUTS[n.reclamation_statut]
                    : d.periode.ouverte && <button onClick={() => ouvrir(n)}>Réclamer</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {choix && (
        <form onSubmit={envoyer}>
          <h3>Réclamer : {choix.matiere}, {TYPES[choix.type].toLowerCase()}</h3>
          <label>Description
            <textarea required value={description} onChange={(e) => setDescription(e.target.value)} />
          </label>
          {choix.type.startsWith("DEVOIR") && (
            <label>Photo de la note
              <input type="file" accept="image/*" required onChange={(e) => setPhoto(e.target.files[0])} />
            </label>
          )}
          <button>Envoyer la réclamation</button>
          <button type="button" onClick={() => setChoix(null)}>Annuler</button>
        </form>
      )}

      <h2>Mes réclamations</h2>
      {d.recs.length === 0 && <p>Aucune réclamation.</p>}
      <ul>{d.recs.map((r) => <li key={r.id}>{r.module}, {TYPES[r.type]} : <strong>{STATUTS[r.statut]}</strong></li>)}</ul>

      <h2>Notifications</h2>
      <ul>{d.notifs.map((n) => <li key={n.id}>{n.message}</li>)}</ul>
    </main>
  );
}
