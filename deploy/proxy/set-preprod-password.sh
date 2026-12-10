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

# Saisie masquée, demandée deux fois.
ask_password() {
	printf "%s" "$1"
	stty -echo
	read -r value
	stty echo
	printf "\n"
}
trap 'stty echo' EXIT INT

ask_password "Mot de passe (rien ne s'affiche pendant la frappe) : "
password=$value
ask_password "Retapez le mot de passe : "
[ "$password" = "$value" ] || { echo "Les deux mots de passe sont différents. Relancez le script." >&2; exit 1; }
[ ${#password} -ge 8 ] || { echo "Mot de passe trop court (8 caractères minimum). Relancez le script." >&2; exit 1; }

echo "Chiffrement du mot de passe..."
hash=$(printf '%s\n' "$password" | docker run --rm -i caddy:2-alpine caddy hash-password 2>/dev/null | tail -n 1)
unset password value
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
