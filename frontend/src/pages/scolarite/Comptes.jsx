import { useState } from "react";
import { Plus, Users } from "lucide-react";
import { api } from "../../common/api";
import { useAuth } from "../../common/AuthContext";
import { EnTetePage, Modale, Vide, formatDate, useDonnees, useToast } from "../../common/ui";

// Administrateurs de la scolarité : liste et ajout par email.
export default function Comptes() {
  const { utilisateur } = useAuth();
  const comptes = useDonnees(() => api("/scolarite/comptes/"), []);
  const [ajout, setAjout] = useState(false);
  const liste = comptes.donnees || [];

  return (
    <div className="page">
      <EnTetePage surtitre="Scolarité" titre="Administrateurs">
        <button className="btn btn-primaire" onClick={() => setAjout(true)}><Plus size={16} /> Ajouter un administrateur</button>
      </EnTetePage>

      <p className="muted">
        Un administrateur ajouté s'inscrit sur la page d'inscription avec son email, puis crée et confirme son mot de passe.
      </p>

      <div className="carte carte-table">
        {liste.length === 0 && !comptes.chargement ? (
          <Vide icone={Users} titre="Aucun administrateur" />
        ) : (
          <table className="table">
            <thead>
              <tr><th>Nom</th><th>Email</th><th>État du compte</th><th>Ajouté le</th></tr>
            </thead>
            <tbody>
              {liste.map((c) => (
                <tr key={c.id}>
                  <td><strong>{c.nom_complet}</strong>{c.id === utilisateur.id && <span className="muted"> (vous)</span>}</td>
                  <td>{c.email}</td>
                  <td>
                    <span className={`badge ${c.mot_de_passe_defini ? "" : "badge-plein"}`}>
                      {c.mot_de_passe_defini ? "Actif" : "Inscription en attente"}
                    </span>
                  </td>
                  <td className="muted">{formatDate(c.date_joined, false)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {ajout && <ModaleAjout onFermer={() => setAjout(false)} onFait={() => { setAjout(false); comptes.recharger(); }} />}
    </div>
  );
}

function ModaleAjout({ onFermer, onFait }) {
  const [form, setForm] = useState({ email: "", first_name: "", last_name: "" });
  const [erreur, setErreur] = useState("");
  const notifier = useToast();
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const soumettre = async (e) => {
    e.preventDefault();
    setErreur("");
    try {
      await api("/scolarite/comptes/", { method: "POST", body: form });
      notifier(`Administrateur ajouté : ${form.email.trim().toLowerCase()}`);
      onFait();
    } catch (err) {
      setErreur(err.message);
    }
  };

  return (
    <Modale titre="Ajouter un administrateur" sousTitre="Il créera lui-même son mot de passe sur la page d'inscription." onFermer={onFermer}>
      <form className="form" onSubmit={soumettre}>
        <label className="champ">
          <span>Email</span>
          <input autoFocus required type="email" placeholder="prenom.nom@supnum.mr" value={form.email} onChange={set("email")} />
        </label>
        <div className="form-ligne">
          <label className="champ"><span>Prénom</span><input value={form.first_name} onChange={set("first_name")} /></label>
          <label className="champ"><span>Nom</span><input value={form.last_name} onChange={set("last_name")} /></label>
        </div>
        {erreur && <p className="alerte">{erreur}</p>}
        <footer className="modale-pied">
          <button type="button" className="btn" onClick={onFermer}>Annuler</button>
          <button className="btn btn-primaire">Ajouter</button>
        </footer>
      </form>
    </Modale>
  );
}
