# Cloud-Native Content Platform

## Description

Plateforme cloud-native permettant la diffusion de contenu statique (événements, actualités, FAQ) via API REST.

Projet réalisé dans le cadre du module Cloud & DevOps.

---

## Architecture

L’application est composée de :

- Backend : Flask
- Orchestration : Azure Kubernetes Service (AKS)
- Stockage : Azure Blob Storage
- CI/CD : GitHub Actions
- Registry : GitHub Container Registry (GHCR)

Flux global :

Client → Ingress → Service → Pods Flask → Azure Blob Storage

---

## Fonctionnalités

- Lecture de fichiers JSON/YAML depuis Azure Blob Storage
- Endpoints REST :
  - `/api/events`
  - `/api/news`
  - `/api/faq`
  - `/healthz`
  - `/readyz`
- Cache mémoire avec TTL (60s)
- Déploiement automatisé CI/CD
- Monitoring basique Azure Monitor

---

## Stack technique

- Python 3
- Flask
- Docker
- Kubernetes (AKS)
- GitHub Actions

---

## Tests

Tests automatisés avec pytest :

- Tests health checks
- Tests endpoints API
- Exécutés localement et dans la CI

---

## Exécution locale

```bash
pip install -r requirements.txt
python app/main.py