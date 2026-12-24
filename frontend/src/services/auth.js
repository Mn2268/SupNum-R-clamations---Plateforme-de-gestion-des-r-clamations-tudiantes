import api from "./api";

// Connexion de l'utilisateur
export async function loginUser(credentials) {
  const response = await api.post("/login/", credentials);
  return response.data;
}

// Déconnexion locale
export function logoutUser() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
  localStorage.removeItem("auth_user");
}
