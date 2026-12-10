#!/bin/sh
# Définit (ou change) l'identifiant et le mot de passe de la préprod.
# Le mot de passe est tapé ici, sur le serveur, et seule son empreinte
# (hash bcrypt) est enregistrée.
set -eu
cd "$(dirname "$0")"
mkdir -p auth

printf "Identifiant de la préprod (ex. equipe) : "
read -r user
[ -n "$user" ] || { echo "Identifiant vide." >&2; exit 1; }

echo "Choisissez le mot de passe (il ne s'affiche pas) :"
hash=$(docker run --rm -it caddy:2-alpine caddy hash-password | tr -d '\r' | tail -n 1)
case "$hash" in
	\$2*) ;;
	*) echo "Échec de la création du mot de passe." >&2; exit 1 ;;
esac

cat > auth/preprod.caddy <<CADDY
basic_auth {
	$user $hash
}
CADDY
chmod 600 auth/preprod.caddy

if docker compose ps --status running --quiet caddy 2>/dev/null | grep -q .; then
	docker compose exec caddy caddy reload --config /etc/caddy/Caddyfile
	echo "Mot de passe de la préprod mis à jour."
else
	echo "Mot de passe enregistré. Démarrez le proxy : docker compose up -d"
fi
