# Campus Eats

<div align="center">

![Django](https://img.shields.io/badge/django-6.0-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)



##  À propos

Campus eats est une plateforme mobile de partage de vidéos courtes dédiée à
l'alimentation étudiante. Que ce soit pour dénicher le meilleur kebab à 5€ près 
de la fac ou partager une recette de pâtes réalisable avec une seule plaque chauffante, 
StudentFood connecte les étudiants autour de la nourriture.

## Fonctionnalités

| Module | Description |
|--------|-------------|
|  **Feed Vidéo Infini** | Un flux immersif (style TikTok) pour découvrir des recettes |
|  **Géolocalisation Intelligente** | Visualisez les meilleurs spots et "food trucks" autour de votre campus en temps réel |
|  **Reviews Authentiques** | Système d'avis basés sur le vécu étudiant (prix, portions, ambiance de travail) avec support photo/vidéo |
|  **Food Hacks** | Une section dédiée aux astuces culinaires pour budgets serrés|
|  **Recommandations** | Un algorithme simple qui apprend vos goûts pour vous proposer le repas idéal |


## 🛠 Stack technique

- **Frontend** : React Native (Expo ou CLI) pour une expérience fluide sur iOS et Android.
- **Backend** : Django REST Framework (DRF) pour une gestion d'API puissante et sécurisée.
- **Stockage Objet** :MinIO pour l'hébergement haute performance des vidéos et images.
- **Cache & Performance** :Redis pour la gestion des sessions et l'accélération des recommandations.
- **Base de données** : PostgreSQL (recommandé avec Django) avec extension PostGIS pour la géolocalisation.
