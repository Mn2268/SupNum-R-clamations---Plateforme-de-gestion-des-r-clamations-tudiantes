import { useEffect, useRef, useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { Check, CircleAlert, Eye, EyeOff } from "lucide-react";
import { accueilPourRole, useAuth } from "../../common/AuthContext";
import { Filigrane, Logo } from "../../common/ui";

/**
 * Page unique d'accès à l'espace scolarité.
 *  - Email connu, pas encore inscrit : le mot de passe est créé, puis on
 *    affiche l'accueil de la scolarité (tableau de bord).
 *  - Email déjà inscrit : on vérifie le mot de passe et on ouvre le tableau de bord.
 */
export default function Inscription() {
  const { utilisateur, definirMotDePasse, connexion } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: location.state?.email || "", mot_de_passe: "", confirmation: "" });
  const [voir, setVoir] = useState(false);
  const [erreurs, setErreurs] = useState({});
  const [envoi, setEnvoi] = useState(false);
  const refs = { email: useRef(), mot_de_passe: useRef(), confirmation: useRef() };

  // Place le curseur dans le premier champ en erreur.
  useEffect(() => {
    const champ = ["email", "mot_de_passe", "confirmation"].find((k) => erreurs[k]);
    if (champ) refs[champ].current?.focus();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [erreurs]);

  if (utilisateur && !envoi) return <Navigate to={accueilPourRole(utilisateur.role)} replace />;

  const set = (k) => (e) => {
    setForm({ ...form, [k]: e.target.value });
    if (erreurs[k] || erreurs.general) setErreurs({ ...erreurs, [k]: "", general: "" });
  };

  const regles = [
    [form.mot_de_passe.length >= 8, "Au moins 8 caractères"],
    [/\D/.test(form.mot_de_passe), "Pas uniquement des chiffres"],
    [form.mot_de_passe !== "" && form.mot_de_passe === form.confirmation, "Les deux mots de passe correspondent"],
  ];
  const messages = [erreurs.email, erreurs.mot_de_passe, erreurs.confirmation, erreurs.general].filter(Boolean);

  const soumettre = async (e) => {
    e.preventDefault();
    setErreurs({});
    if (form.mot_de_passe !== form.confirmation) {
      setErreurs({ confirmation: "Les deux mots de passe ne correspondent pas." });
      return;
    }
    setEnvoi(true);
    const email = form.email.trim();
    try {
      await definirMotDePasse(email, form.mot_de_passe, form.confirmation);
      navigate("/scolarite", { replace: true }); // nouvelle inscription → accueil scolarité
    } catch (err) {
      const d = err.data || {};
      if (d.code === "deja_inscrit") {
        // Compte déjà inscrit : on se connecte avec le mot de passe saisi.
        try {
          const u = await connexion(email, form.mot_de_passe);
          const cible = location.state?.depuis;
          navigate(cible && cible.startsWith(accueilPourRole(u.role)) ? cible : accueilPourRole(u.role), { replace: true });
        } catch (e2) {
          setErreurs({ mot_de_passe: e2.status === 401 ? "Ce compte est déjà inscrit : mot de passe incorrect." : e2.message });
          setEnvoi(false);
        }
        return;
      }
      const premier = (v) => (Array.isArray(v) ? v[0] : v);
      setErreurs({
        email: premier(d.email),
        mot_de_passe: premier(d.mot_de_passe),
        confirmation: premier(d.confirmation),
        general: d.email || d.mot_de_passe || d.confirmation ? "" : err.message,
      });
      setEnvoi(false);
    }
  };

  return (
    <div className="auth">
      <Filigrane />
      <form className="auth-carte" onSubmit={soumettre}>
        <Logo taille={96} className="logo-medaillon" />
        <div className="auth-entete">
          <p className="auth-institut">Institut Supérieur du Numérique</p>
          <h1>Inscription scolarité</h1>
        </div>

        <label className={`champ ${erreurs.email ? "champ-erreur" : ""}`}>
          <span>Email</span>
          <input ref={refs.email} autoFocus type="email" autoComplete="username" placeholder="prenom.nom@supnum.mr"
            value={form.email} onChange={set("email")} required />
        </label>

        <label className={`champ ${erreurs.mot_de_passe ? "champ-erreur" : ""}`}>
          <span>Mot de passe</span>
          <div className="champ-mdp">
            <input ref={refs.mot_de_passe} type={voir ? "text" : "password"} autoComplete="new-password"
              value={form.mot_de_passe} onChange={set("mot_de_passe")} required />
            <button type="button" className="btn-icone" onClick={() => setVoir(!voir)} aria-label={voir ? "Masquer" : "Afficher"}>
              {voir ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
        </label>

        <label className={`champ ${erreurs.confirmation ? "champ-erreur" : ""}`}>
          <span>Confirmer le mot de passe</span>
          <input ref={refs.confirmation} type={voir ? "text" : "password"} autoComplete="new-password"
            value={form.confirmation} onChange={set("confirmation")} required />
        </label>

        <ul className="regles">
          {regles.map(([ok, texte]) => (
            <li key={texte} className={ok ? "ok" : ""}><Check size={14} /> {texte}</li>
          ))}
          <li className="regle-info">· Pas un mot de passe courant (azerty123, motdepasse…)</li>
        </ul>

        {messages.length > 0 && (
          <div className="alerte-forte" role="alert">
            <CircleAlert size={18} />
            <div>
              <strong>Inscription impossible</strong>
              {messages.map((m) => <p key={m}>{m}</p>)}
            </div>
          </div>
        )}

        <button className="btn btn-primaire btn-large" disabled={envoi}>
          {envoi ? "Inscription…" : "S'inscrire"}
        </button>
      </form>
    </div>
  );
}
