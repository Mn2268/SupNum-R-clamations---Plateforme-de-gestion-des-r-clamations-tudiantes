import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
} from "react-router-dom";

import { AuthProvider } from "./context/AuthContext";
import ProtectedRoute from "./components/ProtectedRoute";
import { useAuth } from "./context/useAuth";
import Login from "./pages/auth/Login";

function SessionReady() {
  const { user, logout } = useAuth();

  return (
    <main className="login-page">
      <section className="login-card">
        <div className="login-header">
          <div className="login-logo">SUPNUM</div>
          <h1>Connexion réussie</h1>
          <p>Votre session est active.</p>
          {user?.email && <p>{user.email}</p>}
        </div>

        <button
          className="login-button"
          onClick={logout}
        >
          Se déconnecter
        </button>
      </section>
    </main>
  );
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />

          <Route element={<ProtectedRoute />}>
            <Route path="/session" element={<SessionReady />} />
          </Route>

          <Route path="/" element={<Navigate to="/session" replace />} />
          <Route path="*" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
