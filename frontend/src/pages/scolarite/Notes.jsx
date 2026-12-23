import { useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Check, ClipboardList, FileSpreadsheet, History, Lock, Pencil, Plus, Search, Trash2, Upload, X,
} from "lucide-react";
import { api } from "../../common/api";
import {
  ChiffreNote, EnTetePage, Modale, SEMESTRES, Tampon, Vide, formatDate, formatNote, useDonnees, useToast,
} from "../../common/ui";

export default function Notes() {
  const [params, setParams] = useSearchParams();
  const filtres = {
    q: params.get("q") || "",
    semestre: params.get("semestre") || "",
    matiere: params.get("matiere") || "",
    statut: params.get("statut") || "",
  };
  const setFiltre = (k, v) => {
    const p = new URLSearchParams(params);
    v ? p.set(k, v) : p.delete(k);
    setParams(p, { replace: true });
  };

  const notes = useDonnees(() => api("/scolarite/notes/", { params: filtres }), [params.toString()]);
  const matieres = useDonnees(() => api("/scolarite/matieres/"), []);
  const [modale, setModale] = useState(null); // "ajout" | "import" | {historique: note}
  const [edition, setEdition] = useState(null); // {id, valeur}
  const notifier = useToast();

  const liste = notes.donnees || [];
  const stats = useMemo(() => {
    if (!liste.length) return null;
    const vals = liste.map((n) => Number(n.valeur));
    const moy = vals.reduce((a, b) => a + b, 0) / vals.length;
    return { moy, sous10: vals.filter((v) => v < 10).length, n: vals.length };
  }, [liste]);

  const enregistrer = async () => {
    try {
      await api(`/scolarite/notes/${edition.id}/`, {
        method: "PATCH",
        body: { valeur: String(edition.valeur).replace(",", ".") },
      });
      notifier("Note modifiée et historisée.");
      setEdition(null);
      notes.recharger();
    } catch (e) {
      notifier(e.message, "erreur");
    }
  };

  const supprimer = async (n) => {
    if (!confirm(`Supprimer la note de ${n.etudiant_detail.nom_complet} en ${n.matiere_detail.code} ?`)) return;
    try {
      await api(`/scolarite/notes/${n.id}/`, { method: "DELETE" });
      notifier("Note supprimée.");
      notes.recharger();
    } catch (e) {
      notifier(e.message, "erreur");
    }
  };

  const matieresFiltrees = (matieres.donnees || []).filter((m) => !filtres.semestre || m.semestre === filtres.semestre);

  return (
    <div className="page">
      <EnTetePage surtitre="Gestion des notes" titre="Registre des notes">
        <button className="btn" onClick={() => setModale("import")}><Upload size={16} /> Importer un CSV</button>
        <button className="btn btn-primaire" onClick={() => setModale("ajout")}><Plus size={16} /> Nouvelle note</button>
      </EnTetePage>

      <div className="barre-outils">
        <label className="recherche">
          <Search size={16} />
          <input placeholder="Matricule, nom, code matière…" defaultValue={filtres.q}
            onChange={(e) => setFiltre("q", e.target.value)} />
        </label>
        <select value={filtres.semestre} onChange={(e) => { setFiltre("semestre", e.target.value); }}>
          <option value="">Tous les semestres</option>
          {SEMESTRES.map((s) => <option key={s}>{s}</option>)}
        </select>
        <select value={filtres.matiere} onChange={(e) => setFiltre("matiere", e.target.value)}>
          <option value="">Toutes les matières</option>
          {matieresFiltrees.map((m) => <option key={m.id} value={m.id}>{m.code} — {m.intitule}</option>)}
        </select>
        <div className="segments">
          {[["", "Toutes"], ["PROVISOIRE", "Provisoires"], ["FINALE", "Finales"]].map(([v, l]) => (
            <button key={v} className={filtres.statut === v ? "actif" : ""} onClick={() => setFiltre("statut", v)}>{l}</button>
          ))}
        </div>
      </div>

      {stats && (
        <div className="resume-ligne">
          <span><b>{stats.n}</b> notes</span>
          <span>Moyenne <b>{formatNote(stats.moy)}</b></span>
          <span><b>{stats.sous10}</b> sous la moyenne ({Math.round((stats.sous10 / stats.n) * 100)} %)</span>
        </div>
      )}

      <div className="carte carte-table">
        {notes.chargement && !notes.donnees ? (
          <div className="squelette-page"><span className="loader" /></div>
        ) : liste.length === 0 ? (
          <Vide icone={ClipboardList} titre="Aucune note" texte="Ajoutez une note ou importez un fichier CSV." />
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Matricule</th><th>Étudiant</th><th>Matière</th><th>Sem.</th>
                <th className="droite">Note</th><th>Statut</th><th />
              </tr>
            </thead>
            <tbody>
              {liste.map((n) => {
                const enEdition = edition?.id === n.id;
                return (
                  <tr key={n.id} className={enEdition ? "ligne-active" : ""}>
                    <td className="mono">{n.etudiant_detail.matricule}</td>
                    <td><strong>{n.etudiant_detail.nom_complet}</strong></td>
                    <td>
                      <span className="mono code">{n.matiere_detail.code}</span>{" "}
                      <span className="muted">{n.matiere_detail.intitule}</span>
                    </td>
                    <td>{n.matiere_detail.semestre}</td>
                    <td className="droite">
                      {enEdition ? (
                        <input
                          className="input-note" autoFocus type="number" min="0" max="20" step="0.25"
                          value={edition.valeur}
                          onChange={(e) => setEdition({ ...edition, valeur: e.target.value })}
                          onKeyDown={(e) => { if (e.key === "Enter") enregistrer(); if (e.key === "Escape") setEdition(null); }}
                        />
                      ) : (
                        <ChiffreNote valeur={n.valeur} taille="s" />
                      )}
                    </td>
                    <td>
                      <Tampon statut={n.statut} petit />
                      {n.reclamations_en_attente > 0 && <span className="pastille-or" title="Réclamation en attente">réclamée</span>}
                    </td>
                    <td className="actions">
                      {enEdition ? (
                        <>
                          <button className="btn-icone vert" onClick={enregistrer} title="Enregistrer"><Check size={16} /></button>
                          <button className="btn-icone" onClick={() => setEdition(null)} title="Annuler"><X size={16} /></button>
                        </>
                      ) : (
                        <>
                          {n.statut === "FINALE" ? (
                            <span className="btn-icone desactive" title="Note finale verrouillée"><Lock size={15} /></span>
                          ) : (
                            <button className="btn-icone" title="Modifier"
                              onClick={() => setEdition({ id: n.id, valeur: Number(n.valeur) })}><Pencil size={15} /></button>
                          )}
                          <button className="btn-icone" title="Historique" onClick={() => setModale({ historique: n })}>
                            <History size={15} />
                          </button>
                          {n.statut !== "FINALE" && (
                            <button className="btn-icone danger" title="Supprimer" onClick={() => supprimer(n)}><Trash2 size={15} /></button>
                          )}
                        </>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </div>

      {modale === "ajout" && (
        <ModaleAjout matieres={matieres.donnees || []} onFermer={() => setModale(null)}
          onFait={() => { setModale(null); notes.recharger(); }} />
      )}
      {modale === "import" && (
        <ModaleImport onFermer={() => setModale(null)} onFait={() => notes.recharger()} />
      )}
      {modale?.historique && <ModaleHistorique note={modale.historique} onFermer={() => setModale(null)} />}
    </div>
  );
}

function ModaleAjout({ matieres, onFermer, onFait }) {
  const [q, setQ] = useState("");
  const etudiants = useDonnees(() => api("/scolarite/etudiants/", { params: { q } }), [q]);
  const [form, setForm] = useState({ etudiant: "", matiere: "", valeur: "" });
  const [erreur, setErreur] = useState("");
  const notifier = useToast();

  const soumettre = async (e) => {
    e.preventDefault();
    try {
      await api("/scolarite/notes/", { method: "POST", body: { ...form, valeur: form.valeur.replace(",", ".") } });
      notifier("Note ajoutée.");
      onFait();
    } catch (err) {
      setErreur(err.message);
    }
  };

  return (
    <Modale titre="Nouvelle note" sousTitre="La note est créée comme provisoire." onFermer={onFermer}>
      <form className="form" onSubmit={soumettre}>
        <label className="champ">
          <span>Étudiant</span>
          <input placeholder="Rechercher par nom ou matricule" value={q} onChange={(e) => setQ(e.target.value)} />
          <select required size={5} value={form.etudiant} onChange={(e) => setForm({ ...form, etudiant: e.target.value })}>
            {(etudiants.donnees || []).map((u) => (
              <option key={u.id} value={u.id}>{u.matricule} — {u.nom_complet}</option>
            ))}
          </select>
        </label>
        <div className="form-ligne">
          <label className="champ">
            <span>Matière</span>
            <select required value={form.matiere} onChange={(e) => setForm({ ...form, matiere: e.target.value })}>
              <option value="">Choisir…</option>
              {matieres.map((m) => <option key={m.id} value={m.id}>{m.semestre} · {m.code} — {m.intitule}</option>)}
            </select>
          </label>
          <label className="champ champ-court">
            <span>Note /20</span>
            <input required inputMode="decimal" placeholder="12,5" value={form.valeur}
              onChange={(e) => setForm({ ...form, valeur: e.target.value })} />
          </label>
        </div>
        {erreur && <p className="alerte alerte-erreur">{erreur}</p>}
        <footer className="modale-pied">
          <button type="button" className="btn" onClick={onFermer}>Annuler</button>
          <button className="btn btn-primaire">Ajouter</button>
        </footer>
      </form>
    </Modale>
  );
}

function ModaleImport({ onFermer, onFait }) {
  const [fichier, setFichier] = useState(null);
  const [survol, setSurvol] = useState(false);
  const [rapport, setRapport] = useState(null);
  const [envoi, setEnvoi] = useState(false);
  const [erreur, setErreur] = useState("");
  const input = useRef();

  const envoyer = async () => {
    const form = new FormData();
    form.append("fichier", fichier);
    setEnvoi(true);
    setErreur("");
    try {
      const r = await api("/scolarite/notes/importer/", { method: "POST", form });
      setRapport(r);
      onFait();
    } catch (e) {
      setErreur(e.message);
    } finally {
      setEnvoi(false);
    }
  };

  return (
    <Modale titre="Importer des notes" sousTitre="Les notes existantes (provisoires) sont mises à jour et historisées." onFermer={onFermer}>
      {rapport ? (
        <div className="form">
          <div className="rapport">
            <div><strong>{rapport.crees}</strong><small>créées</small></div>
            <div><strong>{rapport.modifiees}</strong><small>modifiées</small></div>
            <div className={rapport.erreurs.length ? "rouge" : ""}><strong>{rapport.erreurs.length}</strong><small>erreurs</small></div>
          </div>
          {rapport.erreurs.length > 0 && (
            <ul className="liste-erreurs">
              {rapport.erreurs.map((e, i) => <li key={i}><b>Ligne {e.ligne}</b> — {e.erreur}</li>)}
            </ul>
          )}
          <footer className="modale-pied"><button className="btn btn-primaire" onClick={onFermer}>Terminer</button></footer>
        </div>
      ) : (
        <div className="form">
          <div
            className={`depot ${survol ? "survol" : ""} ${fichier ? "rempli" : ""}`}
            onClick={() => input.current.click()}
            onDragOver={(e) => { e.preventDefault(); setSurvol(true); }}
            onDragLeave={() => setSurvol(false)}
            onDrop={(e) => { e.preventDefault(); setSurvol(false); setFichier(e.dataTransfer.files[0]); }}
          >
            <FileSpreadsheet size={32} strokeWidth={1.4} />
            {fichier ? <strong>{fichier.name}</strong> : <span>Glissez un fichier .csv ici ou <u>parcourez</u></span>}
            <input ref={input} type="file" accept=".csv,text/csv" hidden onChange={(e) => setFichier(e.target.files[0])} />
          </div>
          <pre className="exemple-csv">matricule;code_matiere;note{"\n"}24001;DEV110;14,5{"\n"}24002;DEV110;9</pre>
          {erreur && <p className="alerte alerte-erreur">{erreur}</p>}
          <footer className="modale-pied">
            <button className="btn" onClick={onFermer}>Annuler</button>
            <button className="btn btn-primaire" disabled={!fichier || envoi} onClick={envoyer}>
              <Upload size={16} /> {envoi ? "Import…" : "Importer"}
            </button>
          </footer>
        </div>
      )}
    </Modale>
  );
}

function ModaleHistorique({ note, onFermer }) {
  const h = useDonnees(() => api(`/scolarite/notes/${note.id}/historique/`), [note.id]);
  return (
    <Modale titre="Historique de la note"
      sousTitre={`${note.etudiant_detail.nom_complet} · ${note.matiere_detail.code}`} onFermer={onFermer}>
      <div className="form">
        {h.donnees?.length === 0 && <p className="muted">Cette note n'a jamais été modifiée.</p>}
        <ol className="chronologie">
          {(h.donnees || []).map((e) => (
            <li key={e.id}>
              <div className="chrono-valeurs">
                <span className="barre-texte">{formatNote(e.ancienne_valeur)}</span> →{" "}
                <b>{formatNote(e.nouvelle_valeur)}</b>
              </div>
              <small className="muted">
                {formatDate(e.modifiee_le)} · {e.modifiee_par || "—"}
                {e.commentaire && <> · {e.commentaire}</>}
              </small>
            </li>
          ))}
        </ol>
      </div>
    </Modale>
  );
}
