import { useEffect, useState } from "react";
import api, { messageErreur } from "../../services/api";

const CHAMPS = { matricule: "Matricule", prenom: "Prénom", nom: "Nom", email: "E-mail", nni: "NNI" };

export default function GestionScolarite() {
  const [data, setData] = useState({ etudiants: [], matieres: [] });
  const [etu, setEtu] = useState({ niveau: "L3", filiere: "DSI" });
  const [note, setNote] = useState({ type: "EXAMEN" });
  const [message, setMessage] = useState("");

  const charger = () => api.get("/etudiants/").then((r) => setData(r.data))
    .catch((e) => setMessage(messageErreur(e)));
  useEffect(() => { charger(); }, []);

  const envoyer = (url, corps, vider) => async (e) => {
    e.preventDefault();
    try {
      const r = await api.post(url, corps);
      setMessage(r.data.detail);
      vider();
      charger();
    } catch (err) {
      setMessage(messageErreur(err));
    }
  };
  const fermer = async () => {
    await api.post("/periodes/fermer/");
    window.location.reload();
  };
  const liste = (objet, set, cle, texte, options) => (
    <label>{texte}
      <select required value={objet[cle] || ""} onChange={(e) => set({ ...objet, [cle]: e.target.value })}>
        <option value="">Choisir</option>
        {options.map(([v, t]) => <option key={v} value={v}>{t}</option>)}
      </select>
    </label>
  );
  const memes = (l) => l.map((x) => [x, x]);

  return (
    <main>
      <button onClick={fermer}>Fermer la période de réclamation</button>
      {message && <p className="message" role="status">{message}</p>}
      <h2>Ajouter un étudiant</h2>
      <form onSubmit={envoyer("/etudiants/", etu, () => setEtu({ niveau: "L3", filiere: "DSI" }))}>
        {Object.entries(CHAMPS).map(([cle, texte]) => (
          <label key={cle}>{texte}
            <input required type={cle === "email" ? "email" : "text"} value={etu[cle] || ""}
              onChange={(e) => setEtu({ ...etu, [cle]: e.target.value })} />
          </label>
        ))}
        {liste(etu, setEtu, "niveau", "Niveau", memes(["L1", "L2", "L3", "M1", "M2"]))}
        {liste(etu, setEtu, "filiere", "Filière", memes(["DSI", "RSS", "DWM", "IDS", "ISCA", "CS", "DEML"]))}
        <button>Ajouter l’étudiant</button>
      </form>
      <h2>Saisir une note</h2>
      <form onSubmit={envoyer("/saisie-note/", note, () => setNote({ type: "EXAMEN" }))}>
        {liste(note, setNote, "etudiant", "Étudiant", data.etudiants.map((x) => [x.id, `${x.matricule} (${x.niveau} ${x.filiere})`]))}
        {liste(note, setNote, "matiere", "Matière", data.matieres.map((x) => [x.id, `${x.code} ${x.nom}`]))}
        {liste(note, setNote, "type", "Évaluation", [["DEVOIR_ECRIT", "Devoir écrit"], ["DEVOIR_PRATIQUE", "Devoir pratique"], ["EXAMEN", "Examen"]])}
        <label>Note sur 20
          <input required type="number" min="0" max="20" step="0.25" value={note.valeur || ""}
            onChange={(e) => setNote({ ...note, valeur: e.target.value })} />
        </label>
        <button>Enregistrer la note</button>
      </form>
    </main>
  );
}
