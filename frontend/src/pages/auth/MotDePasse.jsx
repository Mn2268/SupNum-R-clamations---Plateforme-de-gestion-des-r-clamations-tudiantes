import { useEffect, useState } from "react";
import api, { messageErreur } from "../../services/api";

export default function MotDePasse() {
  const [rappel, setRappel] = useState(false);
  const [ouvert, setOuvert] = useState(false);
  const [f, setF] = useState({ ancien: "", nouveau: "" });
  const [message, setMessage] = useState("");

  useEffect(() => {
    api.get("/moi/").then((r) => setRappel(r.data.mot_de_passe_modifie === false)).catch(() => {});
  }, []);

  const envoyer = async (e) => {
    e.preventDefault();
    try {
      await api.post("/changer-mot-de-passe/", f);
      setMessage("Mot de passe modifié.");
      setOuvert(false);
      setRappel(false);
    } catch (err) {
      setMessage(messageErreur(err));
    }
  };
  const champ = (cle, texte) => (
    <label>{texte}
      <input type="password" required value={f[cle]} onChange={(e) => setF({ ...f, [cle]: e.target.value })} />
    </label>
  );

  return (
    <main>
      {rappel && !ouvert && (
        <p className="message">Vous utilisez le mot de passe par défaut.{" "}
          <button onClick={() => setOuvert(true)}>Changer</button>
          <button onClick={() => setRappel(false)}>Plus tard</button>
        </p>
      )}
      {!rappel && !ouvert && <button onClick={() => setOuvert(true)}>Changer mon mot de passe</button>}
      {ouvert && (
        <form onSubmit={envoyer}>
          {champ("ancien", "Mot de passe actuel")}
          {champ("nouveau", "Nouveau mot de passe (8 caractères minimum, pas seulement des chiffres)")}
          <button>Enregistrer</button>
          <button type="button" onClick={() => setOuvert(false)}>Annuler</button>
        </form>
      )}
      {message && <p role="status">{message}</p>}
    </main>
  );
}
