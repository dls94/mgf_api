# Déploiement sur le VPS

Un seul VPS héberge la **préprod** (`preprod.magnifymusic.fr`, protégée par mot
de passe) et, plus tard, la **prod** (`magnifymusic.fr`).

```
Internet ──► Caddy (proxy/)  ──►  preprod : front + API + Postgres  (app/, env/preprod.env)
            HTTPS automatique └─►  prod    : front + API + Postgres  (app/, env/prod.env)
```

- `proxy/` : Caddy, seul service exposé (ports 80 et 443). Il obtient les
  certificats HTTPS tout seul et demande le mot de passe sur la préprod.
- `app/` : une instance du site. Chaque instance a sa propre base de données.
- `deploy.sh` : récupère la dernière version du code et redémarre une instance.

Sur le serveur, les deux dépôts sont clonés côte à côte :

```
/opt/magnify/mgf_api        (ce dépôt)
/opt/magnify/mgf_frontend
```

Les secrets (`app/env/*.env`, `proxy/auth/`) restent sur le serveur et ne sont
jamais commités.

## Installation (une seule fois)

### 1. DNS chez OVH

Dans l'espace client OVH, zone DNS de `magnifymusic.fr`, ajouter un
enregistrement **A** : sous-domaine `preprod`, cible = adresse IPv4 du VPS.
(Optionnel : un enregistrement **AAAA** avec l'IPv6 du VPS.)

### 2. Préparer le serveur

Se connecter : `ssh ubuntu@vps-70427bd1.vps.ovh.net`, puis :

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git ufw unattended-upgrades

# Pare-feu : SSH + web uniquement
sudo ufw allow OpenSSH
sudo ufw allow 80,443/tcp
sudo ufw allow 443/udp
sudo ufw --force enable

# Docker (script officiel)
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker "$USER"
exit   # puis se reconnecter pour que le groupe docker soit pris en compte
```

### 3. Récupérer le code

```bash
sudo mkdir -p /opt/magnify && sudo chown "$USER" /opt/magnify
cd /opt/magnify
git clone https://github.com/dls94/mgf_api.git
git clone https://github.com/dls94/mgf_frontend.git
```

### 4. Lancer le proxy et choisir le mot de passe de la préprod

```bash
cd /opt/magnify/mgf_api/deploy/proxy
./set-preprod-password.sh    # demande un identifiant et un mot de passe
docker compose up -d
```

Pour changer ce mot de passe plus tard : relancer `./set-preprod-password.sh`.

### 5. Configurer et lancer la préprod

```bash
cd /opt/magnify/mgf_api/deploy/app/env
cp preprod.env.example preprod.env
sed -i "s/^POSTGRES_PASSWORD=a-generer/POSTGRES_PASSWORD=$(openssl rand -hex 32)/" preprod.env
sed -i "s/^JWT_SECRET_KEY=a-generer/JWT_SECRET_KEY=$(openssl rand -hex 32)/" preprod.env

cd /opt/magnify/mgf_api/deploy
./deploy.sh preprod
```

Le premier lancement prend quelques minutes (construction des images). Les
migrations de la base sont appliquées automatiquement à chaque démarrage.

### 6. Créer le premier compte administrateur

```bash
cd /opt/magnify/mgf_api/deploy/app
docker compose --env-file env/preprod.env exec api python -m scripts.create_admin
```

Ensuite : <https://preprod.magnifymusic.fr> (mot de passe de la préprod), puis
`/admin` avec le compte créé.

## Mettre à jour la préprod

**Automatique :** à chaque fusion sur `main` de `mgf_api` ou `mgf_frontend`,
GitHub Actions lance les tests puis, s'ils passent, met à jour la préprod
(onglet *Actions* du dépôt pour suivre). Une modification de `mgf_core` arrive
sur la préprod avec la PR `mgf_api` qui met à jour `uv.lock`.

Mise en place (une seule fois) :

1. Sur le serveur : `/opt/magnify/mgf_api/deploy/setup-ci-key.sh`. Le script
   crée une clé SSH qui ne peut **que** lancer `deploy.sh preprod`, et affiche
   les deux valeurs à copier.
2. Dans GitHub, pour `mgf_api` **et** `mgf_frontend` : *Settings › Secrets and
   variables › Actions › New repository secret*, créer `VPS_SSH_KEY` et
   `VPS_KNOWN_HOSTS` avec ces valeurs.

Pour retirer cet accès : supprimer la ligne `github-actions-preprod` de
`~/.ssh/authorized_keys` sur le serveur.

**À la main**, si besoin :

```bash
/opt/magnify/mgf_api/deploy/deploy.sh preprod
```

## Commandes utiles

```bash
cd /opt/magnify/mgf_api/deploy/app
docker compose --env-file env/preprod.env ps          # état des services
docker compose --env-file env/preprod.env logs -f api # journaux de l'API
docker stats --no-stream                              # mémoire utilisée
```

Sauvegarde ponctuelle de la base :

```bash
docker compose --env-file env/preprod.env exec -T db pg_dump -U magnify magnify | gzip > ~/preprod-$(date +%F).sql.gz
```

## Plus tard : la prod

1. DNS : enregistrements **A** pour `@` et `www` vers l'IP du VPS (à la place
   de l'hébergement mutualisé).
2. Décommenter le bloc prod dans `proxy/Caddyfile`, puis
   `docker compose -f proxy/compose.yml exec caddy caddy reload --config /etc/caddy/Caddyfile`.
3. `cp app/env/prod.env.example app/env/prod.env`, générer les secrets comme
   pour la préprod, puis `./deploy.sh prod`.
