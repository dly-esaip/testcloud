# Image Python légère
FROM python:3.12-slim

# Empêche la création de fichiers .pyc
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Création d'un utilisateur non-root
RUN adduser --disabled-password --gecos "" appuser

# Dossier de travail
WORKDIR /app

# Copier uniquement les dépendances d'abord (optimisation cache Docker)
COPY requirements.txt .

# Installer dépendances sans cache pip
RUN pip install --no-cache-dir -r requirements.txt

# Copier le reste du code
COPY . .

# Donner les droits à l'utilisateur
RUN chown -R appuser:appuser /app

# Passer en utilisateur non-root
USER appuser

# Exposer le port
EXPOSE 5000

# Commande de lancement
CMD ["python", "-m", "app.app"]