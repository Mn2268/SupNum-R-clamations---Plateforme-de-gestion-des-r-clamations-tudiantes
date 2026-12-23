import { useState } from "react";
import {
  TableauDeBordPage,
  NouvelleReclamationPage,
  SuiviReclamationsPage,
} from "./pages/etudiant";

// Navigation simple en attendant le routeur (react-router) et les pages d'authentification.
const PAGES = {
  notes: { label: "Mes notes", Component: TableauDeBordPage },
  nouvelle: { label: "Nouvelle réclamation", Component: NouvelleReclamationPage },
  suivi: { label: "Mes réclamations", Component: SuiviReclamationsPage },
};

export default function App() {
  const [current, setCurrent] = useState("notes");
  const { Component } = PAGES[current];

  return (
    <div style={{ fontFamily: "Arial, sans-serif", background: "#f4f6fb", minHeight: "100vh" }}>
      <nav style={{ display: "flex", gap: 8, padding: 12, background: "#1d4ed8" }}>
        {Object.entries(PAGES).map(([key, { label }]) => (
          <button
            key={key}
            onClick={() => setCurrent(key)}
            style={{
              padding: "8px 12px",
              border: "none",
              borderRadius: 6,
              cursor: "pointer",
              background: current === key ? "#fff" : "transparent",
              color: current === key ? "#1d4ed8" : "#fff",
              fontWeight: "bold",
            }}
          >
            {label}
          </button>
        ))}
      </nav>
      <Component />
    </div>
  );
}
