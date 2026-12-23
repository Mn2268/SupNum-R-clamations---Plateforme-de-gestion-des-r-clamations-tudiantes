import { useState } from "react";
import { BookOpen, Pencil, Plus, Trash2 } from "lucide-react";
import { api } from "../../common/api";
import { EnTetePage, Modale, SEMESTRES, Vide, useDonnees, useToast } from "../../common/ui";

export default function Matieres() {
  const matieres = useDonnees(() => api("/scolarite/matieres/"), []);
  const [edition, setEdition] = useState(null); // {} pour création, objet pour modification
  const notifier = useToast();
  const liste = matieres.donnees || [];
  const parSemestre = SEMESTRES.map((s) => [s, liste.filter((m) => m.semestre === s)]).filter(([, l]) => l.length);

  const supprimer = async (m) => {
    if (!confirm(`Supprimer ${m.code} ?`)) return;
    try {
      await api(`/scolarite/matieres/${m.id}/`, { method: "DELETE" });
      notifier("Matière supprimée.");
      matieres.recharger();
    } catch (e) {
      notifier(e.message, "erreur");
    }
  };

  return (
    <div className="page">
      <EnTetePage surtitre="Référentiel" titre="Matières">
        <button className="btn btn-primaire" onClick={() => setEdition({})}><Plus size={16} /> Nouvelle matière</button>
      </EnTetePage>

      {liste.length === 0 && !matieres.chargement && (
        <div className="carte"><Vide icone={BookOpen} titre="Aucune matière" texte="Ajoutez les matières avant de saisir des notes." /></div>
      )}

      {parSemestre.map(([s, l]) => (
        <section key={s} className="bloc-semestre">
          <h3 className="titre-semestre"><span>{s}</span> {l.length} matière(s) · {l.reduce((a, m) => a + m.credits, 0)} crédits</h3>
          <div className="grille-matieres">
            {l.map((m) => (
              <article key={m.id} className="carte-matiere">
                <span className="mono code">{m.code}</span>
                <h4>{m.intitule}</h4>
                <footer>
                  <small className="muted">{m.credits} crédits · {m.nombre_notes} notes</small>
                  <div>
                    <button className="btn-icone" onClick={() => setEdition(m)} title="Modifier"><Pencil size={15} /></button>
                    {m.nombre_notes === 0 && (
                      <button className="btn-icone danger" onClick={() => supprimer(m)} title="Supprimer"><Trash2 size={15} /></button>
                    )}
                  </div>
                </footer>
              </article>
            ))}
          </div>
        </section>
      ))}

      {edition && (
        <ModaleMatiere matiere={edition} onFermer={() => setEdition(null)}
          onFait={() => { setEdition(null); matieres.recharger(); }} />
      )}
    </div>
  );
}

function ModaleMatiere({ matiere, onFermer, onFait }) {
  const [form, setForm] = useState({
    code: matiere.code || "", intitule: matiere.intitule || "",
    semestre: matiere.semestre || "S1", credits: matiere.credits || 3,
  });
  const [erreur, setErreur] = useState("");
  const notifier = useToast();
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const soumettre = async (e) => {
    e.preventDefault();
    try {
      await api(matiere.id ? `/scolarite/matieres/${matiere.id}/` : "/scolarite/matieres/", {
        method: matiere.id ? "PATCH" : "POST",
        body: { ...form, code: form.code.toUpperCase() },
      });
      notifier(matiere.id ? "Matière modifiée." : "Matière ajoutée.");
      onFait();
    } catch (err) {
      setErreur(err.message);
    }
  };

  return (
    <Modale titre={matiere.id ? "Modifier la matière" : "Nouvelle matière"} onFermer={onFermer}>
      <form className="form" onSubmit={soumettre}>
        <div className="form-ligne">
          <label className="champ champ-court"><span>Code</span>
            <input required autoFocus value={form.code} onChange={set("code")} placeholder="DEV110" /></label>
          <label className="champ"><span>Intitulé</span>
            <input required value={form.intitule} onChange={set("intitule")} /></label>
        </div>
        <div className="form-ligne">
          <label className="champ"><span>Semestre</span>
            <select value={form.semestre} onChange={set("semestre")}>{SEMESTRES.map((s) => <option key={s}>{s}</option>)}</select></label>
          <label className="champ"><span>Crédits</span>
            <input type="number" min="1" max="30" value={form.credits} onChange={set("credits")} /></label>
        </div>
        {erreur && <p className="alerte alerte-erreur">{erreur}</p>}
        <footer className="modale-pied">
          <button type="button" className="btn" onClick={onFermer}>Annuler</button>
          <button className="btn btn-primaire">Enregistrer</button>
        </footer>
      </form>
    </Modale>
  );
}
