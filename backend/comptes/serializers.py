def profil(user):
    """Informations envoyées à React après la connexion."""
    data = {'id': user.id, 'prenom': user.first_name,
            'nom': user.last_name, 'email': user.email}
    if hasattr(user, 'etudiant'):
        e = user.etudiant
        data.update(role='etudiant', matricule=e.matricule, niveau=e.niveau,
                    filiere=e.filiere, mot_de_passe_modifie=e.mot_de_passe_modifie)
    elif hasattr(user, 'scolarite'):
        data['role'] = 'scolarite'
    else:
        data['role'] = 'admin' if user.is_staff else 'autre'
    return data