# EMSI Learn - Plateforme de Gestion des Cours

EMSI Learn est une plateforme web moderne conçue pour centraliser les ressources pédagogiques et faciliter la gestion des cours pour l'École Marocaine des Sciences de l'Ingénieur (EMSI).

## 🚀 Fonctionnalités

- **Système Multi-rôles :** Tableaux de bord personnalisés pour les Étudiants, Enseignants et Administrateurs.
- **Gestion des Cours :** Création, inscription et suivi des modules pédagogiques.
- **Ressources :** Partage de fichiers, supports de cours et liens externes.
- **Évaluations :** Gestion des notes et suivi des performances académiques.
- **Notifications :** Système d'alertes pour les nouveaux supports ou notes publiées.
- **Interface Moderne :** Design immersif (Glassmorphism) avec animations fluides.

## 🛠️ Stack Technique

- **Backend :** Django (Python)
- **Base de données :** MySQL
- **Frontend :** Tailwind CSS, JavaScript (Canvas API)
- **Sécurité :** RBAC (Role-Based Access Control), Protection CSRF

## 📦 Installation

1. **Cloner le dépôt :**
   ```bash
   git clone https://github.com/VOTRE_NOM_UTILISATEUR/emsi-learn.git
   cd emsi-learn
   ```

2. **Créer un environnement virtuel :**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Sur Windows: .venv\Scripts\activate
   ```

3. **Installer les dépendances :**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configurer l'environnement :**
   Créez un fichier `.env` à la racine et ajoutez vos configurations (voir `.env.example`).

5. **Lancer les migrations :**
   ```bash
   python manage.py migrate
   ```

6. **Démarrer le serveur :**
   ```bash
   python manage.py runserver
   ```

## 📸 Aperçu

*(Ajoutez ici des captures d'écran de votre application)*

---
© 2026 EMSI Learn - Projet de Fin d'Année
