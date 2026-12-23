// Composants d'interface réutilisables.
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { CircleAlert, CircleCheck, X } from "lucide-react";

/* ---------- Logo SupNum ---------- */
export const LOGO = "/logo-supnum.jpg";

/** Logo rond, en médaillon. */
export function Logo({ taille = 40, className = "" }) {
  return (
    <span className={`logo ${className}`} style={{ width: taille, height: taille }}>
      <img src={LOGO} alt="SupNum — Institut Supérieur du Numérique" width={taille} height={taille} />
    </span>
  );
}

/** Grand filigrane du logo, en arrière-plan (décoratif). */
export const Filigrane = () => <img className="filigrane" src={LOGO} alt="" aria-hidden="true" />;

/* ---------- Notifications ---------- */
const ToastContext = createContext(() => {});
export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const notifier = useCallback((message, type = "succes") => {
    const id = Math.random();
    setToasts((t) => [...t, { id, message, type }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 4200);
  }, []);
  return (
    <ToastContext.Provider value={notifier}>
      {children}
      <div className="toasts">
        {toasts.map((t) => (
          <div key={t.id} className={`toast toast-${t.type}`}>
            {t.type === "erreur" ? <CircleAlert size={18} /> : <CircleCheck size={18} />}
            <span>{t.message}</span>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}
export const useToast = () => useContext(ToastContext);

/* ---------- Fenêtre modale ---------- */
export function Modale({ titre, sousTitre, onFermer, children, large }) {
  useEffect(() => {
    const k = (e) => e.key === "Escape" && onFermer();
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onFermer]);
  return (
    <div className="modale-fond" onMouseDown={(e) => e.target === e.currentTarget && onFermer()}>
      <div className={`modale ${large ? "modale-large" : ""}`} role="dialog" aria-modal="true">
        <header>
          <div>
            <h2>{titre}</h2>
            {sousTitre && <p className="muted">{sousTitre}</p>}
          </div>
          <button className="btn-icone" onClick={onFermer} aria-label="Fermer"><X size={18} /></button>
        </header>
        {children}
      </div>
    </div>
  );
}

/* ---------- Tampon de statut ---------- */
const TAMPONS = {
  EN_ATTENTE: ["En attente", "or"],
  ACCEPTEE: ["Traitée · modifiée", "vert"],
  REJETEE: ["Traitée · rejetée", "rouge"],
  PROVISOIRE: ["Provisoire", "gris"],
  FINALE: ["Finale", "vert"],
  OUVERTE: ["Ouverte", "vert"],
  FERMEE: ["Fermée", "gris"],
};
export function Tampon({ statut, petit }) {
  const [label, couleur] = TAMPONS[statut] || [statut, "gris"];
  return <span className={`tampon tampon-${couleur} ${petit ? "tampon-petit" : ""}`}>{label}</span>;
}

/* ---------- Affichage d'une note /20 ---------- */
export function ChiffreNote({ valeur, taille = "m" }) {
  const v = Number(valeur);
  const classe = v < 10 ? "note-faible" : v >= 14 ? "note-bonne" : "";
  return (
    <span className={`chiffre-note chiffre-${taille} ${classe}`}>
      {formatNote(v)}
      <small>/20</small>
    </span>
  );
}

export const formatNote = (v) =>
  v === null || v === undefined || v === "" ? "—" : Number(v).toFixed(2).replace(".", ",");

export const formatDate = (d, avecHeure = true) =>
  d
    ? new Intl.DateTimeFormat("fr-FR", {
        day: "numeric", month: "short", year: "numeric",
        ...(avecHeure ? { hour: "2-digit", minute: "2-digit" } : {}),
      }).format(new Date(d))
    : "—";

export function depuis(d) {
  if (!d) return "";
  const s = (Date.now() - new Date(d).getTime()) / 1000;
  const rtf = new Intl.RelativeTimeFormat("fr", { numeric: "auto" });
  if (s < 3600) return rtf.format(-Math.max(1, Math.round(s / 60)), "minute");
  if (s < 86400) return rtf.format(-Math.round(s / 3600), "hour");
  return rtf.format(-Math.round(s / 86400), "day");
}

export function Vide({ icone: Icone, titre, texte, children }) {
  return (
    <div className="vide">
      {Icone && <Icone size={36} strokeWidth={1.4} />}
      <h3>{titre}</h3>
      {texte && <p className="muted">{texte}</p>}
      {children}
    </div>
  );
}

export function EnTetePage({ surtitre, titre, children }) {
  return (
    <header className="entete-page">
      <div>
        {surtitre && <p className="surtitre">{surtitre}</p>}
        <h1>{titre}</h1>
      </div>
      {children && <div className="entete-actions">{children}</div>}
    </header>
  );
}

export const SEMESTRES = ["S1", "S2", "S3", "S4", "S5", "S6"];

/** Petit hook de chargement de données. */
export function useDonnees(charger, deps = []) {
  const [etat, setEtat] = useState({ donnees: null, chargement: true, erreur: null });
  const recharger = useCallback(() => {
    setEtat((e) => ({ ...e, chargement: true }));
    return charger()
      .then((donnees) => setEtat({ donnees, chargement: false, erreur: null }))
      .catch((erreur) => setEtat((e) => ({ ...e, chargement: false, erreur })));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => {
    recharger();
  }, [recharger]);
  return { ...etat, recharger };
}
