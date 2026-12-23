import { useMemo, useState } from "react";
import { Link, useOutletContext } from "react-router-dom";
import { Check, Send, TriangleAlert } from "lucide-react";
import { api } from "../../common/api";
import { EnTetePage, Modale, useDonnees, useToast } from "../../common/ui";

export default function Publication() {
  const { resume, rafraichirResume } = useOutletContext();
  const notes = useDonnees(() => api("/scolarite/notes/", { params: { statut: "PROVISOIRE" } }), []);
  const attente = useDonnees(() => api("/scolarite/reclamations/", { params: { statut: "EN_ATTENTE" } }), []);
  const [semestre, setSemestre] = useState("");
  const [confirmation, setConfirmation] = useState(false);
  const [publie, setPublie] = useState(null);

  // Nombre de notes provisoires et de réclamations en attente par semestre.
  const parSemestre = useMemo(() => {
    const m = {};
    (notes.donnees || []).forEach((n) => {
      const s = n.matiere_detail.semestre;
      m[s] ??= { notes: 0, attente: 0 };
      m[s].notes++;
    });
    (attente.donnees || []).forEach((r) => {
      const s = r.note.matiere_detail.semestre;
      if (m[s]) m[s].attente++;
    });
    return m;
  }, [notes.donnees, attente.donnees]);

  const cible = semestre ? parSemestre[semestre] || { notes: 0, attente: 0 } : Object.values(parSemestre)
    .reduce((a, s) => ({ notes: a.notes + s.notes, attente: a.attente + s.attente }), { notes: 0, attente: 0 });
  const periodeOuverte = Boolean(resume?.periode_active);

  const etapes = [
    {
      ok: !periodeOuverte,
      titre: "La période de réclamation est fermée",
      texte: periodeOuverte ? `« ${resume.periode_active.libelle} » est encore ouverte.` : "Plus aucune réclamation ne peut être déposée.",
      lien: periodeOuverte && ["/scolarite/periodes", "Fermer la période"],
    },
    {
      ok: cible.attente === 0,
      avertissement: true,
      titre: "Toutes les réclamations sont traitées",
      texte: cible.attente ? `${cible.attente} réclamation(s) en attente sur ce périmètre.` : "Aucune réclamation en attente.",
      lien: cible.attente > 0 && ["/scolarite/reclamations?statut=EN_ATTENTE", "Les traiter"],
    },
    {
      ok: cible.notes > 0,
      titre: "Des notes provisoires sont à envoyer",
      texte: `${cible.notes} note(s) passeront au statut final et seront verrouillées.`,
    },
  ];
  const possible = !periodeOuverte && cible.notes > 0;

  return (
    <div className="page">
      <EnTetePage surtitre="Dernière étape" titre="Envoyer les notes finales" />

      <div className="grille-publication">
        <section className="carte">
          <h3>Périmètre</h3>
          <div className="choix-semestres">
            <button className={semestre === "" ? "actif" : ""} onClick={() => setSemestre("")}>
              <strong>Tout</strong><small>{Object.values(parSemestre).reduce((a, s) => a + s.notes, 0)} notes</small>
            </button>
            {Object.entries(parSemestre).sort().map(([s, v]) => (
              <button key={s} className={semestre === s ? "actif" : ""} onClick={() => setSemestre(s)}>
                <strong>{s}</strong><small>{v.notes} notes{v.attente ? ` · ${v.attente} ⚠` : ""}</small>
              </button>
            ))}
          </div>

          <h3>Vérifications</h3>
          <ol className="etapes">
            {etapes.map((e, i) => (
              <li key={i} className={e.ok ? "ok" : e.avertissement ? "attention" : "ko"}>
                <span className="etape-icone">{e.ok ? <Check size={16} /> : e.avertissement ? <TriangleAlert size={16} /> : i + 1}</span>
                <div>
                  <strong>{e.titre}</strong>
                  <small>{e.texte}</small>
                  {e.lien && <Link to={e.lien[0]} className="lien">{e.lien[1]} →</Link>}
                </div>
              </li>
            ))}
          </ol>
        </section>

        <section className="carte carte-publier">
          {publie !== null ? (
            <>
              <h2>{publie} note(s) envoyée(s)</h2>
              <p className="muted">Elles sont désormais finales et visibles par les étudiants.</p>
              <button className="btn" onClick={() => setPublie(null)}>Retour</button>
            </>
          ) : (
            <>
              <p className="muted">À envoyer</p>
              <h2>{cible.notes} note(s)</h2>
              <p className="muted">{semestre ? `Semestre ${semestre}` : "Tous les semestres"} · action irréversible</p>
              <button className="btn btn-primaire btn-large" disabled={!possible} onClick={() => setConfirmation(true)}>
                <Send size={17} /> Envoyer les notes finales
              </button>
            </>
          )}
        </section>
      </div>

      {confirmation && (
        <ModaleConfirmation
          cible={cible} semestre={semestre} onFermer={() => setConfirmation(false)}
          onFait={(n) => {
            setConfirmation(false);
            setPublie(n);
            notes.recharger();
            attente.recharger();
            rafraichirResume();
          }}
        />
      )}
    </div>
  );
}

function ModaleConfirmation({ cible, semestre, onFermer, onFait }) {
  const [texte, setTexte] = useState("");
  const [forcer, setForcer] = useState(false);
  const [erreur, setErreur] = useState("");
  const notifier = useToast();
  const bloque = cible.attente > 0 && !forcer;

  const publier = async () => {
    try {
      const r = await api("/scolarite/notes/publier/", { method: "POST", body: { semestre, forcer } });
      notifier(`${r.publiees} note(s) finale(s) envoyée(s) aux étudiants.`);
      onFait(r.publiees);
    } catch (e) {
      setErreur(e.message);
    }
  };

  return (
    <Modale titre="Confirmer l'envoi des notes finales" sousTitre="Les notes finales ne pourront plus être modifiées." onFermer={onFermer}>
      <div className="form">
        {cible.attente > 0 && (
          <label className="alerte alerte-attention case">
            <input type="checkbox" checked={forcer} onChange={(e) => setForcer(e.target.checked)} />
            <span>Envoyer malgré les {cible.attente} réclamation(s) en attente (elles ne pourront plus modifier la note).</span>
          </label>
        )}
        <label className="champ">
          <span>Tapez <b>ENVOYER</b> pour confirmer</span>
          <input autoFocus value={texte} onChange={(e) => setTexte(e.target.value)} />
        </label>
        {erreur && <p className="alerte alerte-erreur">{erreur}</p>}
        <footer className="modale-pied">
          <button className="btn" onClick={onFermer}>Annuler</button>
          <button className="btn btn-primaire" disabled={texte.trim().toUpperCase() !== "ENVOYER" || bloque} onClick={publier}>
            <Send size={16} /> Envoyer {cible.notes} note(s)
          </button>
        </footer>
      </div>
    </Modale>
  );
}
