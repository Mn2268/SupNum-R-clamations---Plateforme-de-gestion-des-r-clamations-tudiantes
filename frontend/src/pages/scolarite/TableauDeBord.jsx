import { Link, useOutletContext } from "react-router-dom";
import { ArrowRight, Check, Inbox, Lock, Send } from "lucide-react";
import { api } from "../../common/api";
import { useAuth } from "../../common/AuthContext";
import { ChiffreNote, EnTetePage, Vide, depuis, useToast } from "../../common/ui";

export default function TableauDeBord() {
  const { utilisateur } = useAuth();
  const { resume: d, rafraichirResume } = useOutletContext();
  const notifier = useToast();

  if (!d) return <div className="squelette-page"><span className="loader" /></div>;

  const r = d.reclamations;
  const traitees = r.acceptees + r.rejetees;
  const taux = r.total ? Math.round((traitees / r.total) * 100) : 0;
  const maxMatiere = Math.max(1, ...d.par_matiere.map((m) => m.total));
  const aujourdhui = new Intl.DateTimeFormat("fr-FR", { weekday: "long", day: "numeric", month: "long" })
    .format(new Date());

  const pret = r.en_attente === 0 && !d.periode_active && d.notes.provisoires > 0;

  const fermer = async () => {
    try {
      await api(`/scolarite/periodes/${d.periode_active.id}/fermer/`, { method: "POST" });
      notifier("Période de réclamation fermée.");
      rafraichirResume();
    } catch (e) {
      notifier(e.message, "erreur");
    }
  };

  return (
    <div className="page">
      <EnTetePage surtitre={aujourdhui} titre={`Bonjour, ${utilisateur.first_name || "Scolarité"}`} />

      {/* Parcours : réception → traitement → envoi des notes finales */}
      <section className="parcours">
        <article className={`etape ${r.en_attente === 0 ? "faite" : "active"}`}>
          <span className="etape-num">{r.en_attente === 0 ? <Check size={15} /> : 1}</span>
          <div>
            <h3>Traiter les réclamations reçues</h3>
            <p className="muted">{r.total} reçue(s) · {r.en_attente} en attente</p>
          </div>
          {r.en_attente > 0 && (
            <Link className="btn btn-primaire" to="/scolarite/reclamations?statut=EN_ATTENTE">Traiter <ArrowRight size={15} /></Link>
          )}
        </article>
        <article className={`etape ${d.periode_active ? (r.en_attente === 0 ? "active" : "") : "faite"}`}>
          <span className="etape-num">{d.periode_active ? 2 : <Check size={15} />}</span>
          <div>
            <h3>Clôturer la période</h3>
            <p className="muted">
              {d.periode_active ? `${d.periode_active.libelle} · ouverte ${depuis(d.periode_active.ouverte_le)}` : "Aucune période ouverte"}
            </p>
          </div>
          {d.periode_active && <button className="btn" onClick={fermer}><Lock size={15} /> Fermer</button>}
        </article>
        <article className={`etape ${pret ? "active" : ""} ${d.notes.provisoires === 0 && d.notes.finales > 0 ? "faite" : ""}`}>
          <span className="etape-num">{d.notes.provisoires === 0 && d.notes.finales > 0 ? <Check size={15} /> : 3}</span>
          <div>
            <h3>Envoyer les notes finales</h3>
            <p className="muted">{d.notes.provisoires} note(s) à envoyer · {d.notes.finales} déjà finale(s)</p>
          </div>
          {d.notes.provisoires > 0 && (
            pret
              ? <Link className="btn btn-primaire" to="/scolarite/publication"><Send size={15} /> Envoyer</Link>
              : <span className="muted petit">après les étapes 1 et 2</span>
          )}
        </article>
      </section>

      <section className="kpis">
        <Link to="/scolarite/reclamations?statut=EN_ATTENTE" className="kpi kpi-accent">
          <small>Réclamations en attente</small>
          <strong>{r.en_attente}</strong>
          <span>à traiter <ArrowRight size={14} /></span>
        </Link>
        <div className="kpi">
          <small>Réclamations traitées</small>
          <strong>{traitees}</strong>
          <span>{r.acceptees} modifiées · {r.rejetees} rejetées</span>
        </div>
        <Link to="/scolarite/notes?statut=PROVISOIRE" className="kpi">
          <small>Notes provisoires</small>
          <strong>{d.notes.provisoires}</strong>
          <span>sur {d.notes.total} notes</span>
        </Link>
        <Link to="/scolarite/notes?statut=FINALE" className="kpi">
          <small>Notes finales</small>
          <strong>{d.notes.finales}</strong>
          <span>{d.etudiants} étudiants · {d.matieres} matières</span>
        </Link>
      </section>

      <div className="grille-2">
        <section className="carte">
          <header className="carte-entete">
            <h3>Réclamations reçues</h3>
            <Link to="/scolarite/reclamations?statut=EN_ATTENTE" className="lien">Tout voir <ArrowRight size={14} /></Link>
          </header>
          {d.recentes.length === 0 ? (
            <Vide icone={Inbox} titre="Rien en attente" texte="Toutes les réclamations ont été traitées." />
          ) : (
            <ul className="liste-recentes">
              {d.recentes.map((rec) => (
                <li key={rec.id}>
                  <Link to={`/scolarite/reclamations?statut=&id=${rec.id}`}>
                    <div>
                      <strong>{rec.etudiant.nom_complet}</strong>
                      <small className="mono">{rec.etudiant.matricule} · {rec.note.matiere_detail.code}</small>
                    </div>
                    <ChiffreNote valeur={rec.note_avant} taille="s" />
                    <small className="muted">{depuis(rec.creee_le)}</small>
                    <span className="btn btn-petit">Traiter</span>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="carte">
          <header className="carte-entete">
            <h3>Avancement du traitement</h3>
            <span className="muted">{traitees}/{r.total}</span>
          </header>
          <div className="jauge">
            <div className="jauge-chiffre">{taux}<small>%</small></div>
            <div className="jauge-barre"><span style={{ width: `${taux}%` }} /></div>
          </div>
          <h4 className="sous-titre">Matières les plus réclamées</h4>
          {d.par_matiere.length === 0 ? (
            <p className="muted">Aucune réclamation pour l'instant.</p>
          ) : (
            <ul className="barres">
              {d.par_matiere.map((m) => (
                <li key={m.id}>
                  <span className="mono">{m.code}</span>
                  <div className="barre-fond">
                    <span className="barre-total" style={{ width: `${(m.total / maxMatiere) * 100}%` }} />
                    <span className="barre-attente" style={{ width: `${(m.en_attente / maxMatiere) * 100}%` }} />
                  </div>
                  <b>{m.total}</b>
                </li>
              ))}
            </ul>
          )}
          <p className="legende"><i className="l-attente" /> en attente <i className="l-total" /> total</p>
        </section>
      </div>
    </div>
  );
}
