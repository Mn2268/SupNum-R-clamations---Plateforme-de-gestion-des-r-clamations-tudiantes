// Client HTTP partagé par toute l'équipe.
// Ajoute le jeton JWT, le rafraîchit automatiquement à l'expiration,
// et transforme les erreurs Django en messages lisibles.

const BASE = import.meta.env.VITE_API_URL || "/api";
const CLE = "supnum.auth";

let jetons = JSON.parse(localStorage.getItem(CLE) || "null");
let surDeconnexion = () => {};

export function enregistrerJetons(t) {
  jetons = t;
  if (t) localStorage.setItem(CLE, JSON.stringify(t));
  else localStorage.removeItem(CLE);
}
export const aDesJetons = () => Boolean(jetons?.access);
export const quandDeconnecte = (fn) => (surDeconnexion = fn);

export class ApiError extends Error {
  constructor(status, data) {
    super(messageErreur(data) || `Erreur ${status}`);
    this.status = status;
    this.data = data;
  }
}

function messageErreur(data) {
  if (!data) return "";
  if (typeof data === "string") return data;
  if (data.detail) return data.detail;
  const [champ, val] = Object.entries(data)[0] || [];
  if (!champ) return "";
  return Array.isArray(val) ? val[0] : String(val);
}

let rafraichissement = null;
async function rafraichir() {
  if (!jetons?.refresh) return false;
  rafraichissement ??= fetch(`${BASE}/auth/rafraichir/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh: jetons.refresh }),
  })
    .then(async (r) => {
      if (!r.ok) return false;
      const d = await r.json();
      enregistrerJetons({ ...jetons, access: d.access, refresh: d.refresh || jetons.refresh });
      return true;
    })
    .catch(() => false)
    .finally(() => (rafraichissement = null));
  return rafraichissement;
}

export async function api(chemin, { method = "GET", body, params, form } = {}, retente = true) {
  let url = `${BASE}${chemin}`;
  if (params) {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== "" && v !== null && v !== undefined)
    ).toString();
    if (qs) url += `?${qs}`;
  }
  const headers = {};
  if (jetons?.access) headers.Authorization = `Bearer ${jetons.access}`;
  let corps;
  if (form) corps = form;
  else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    corps = JSON.stringify(body);
  }

  let r;
  try {
    r = await fetch(url, { method, headers, body: corps });
  } catch {
    throw new ApiError(0, { detail: "Serveur injoignable. Le backend Django est-il lancé ?" });
  }

  if (r.status === 401 && retente && jetons?.refresh) {
    if (await rafraichir()) return api(chemin, { method, body, params, form }, false);
    enregistrerJetons(null);
    surDeconnexion();
  }
  if (r.status === 204) return null;
  const data = await r.json().catch(() => null);
  if (!r.ok) throw new ApiError(r.status, data);
  return data;
}
