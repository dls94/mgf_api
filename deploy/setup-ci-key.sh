#!/bin/sh
# Crée la clé SSH qui permet à GitHub de mettre à jour la préprod.
# À lancer une seule fois, sur le serveur, en tant qu'utilisateur ubuntu.
#
# La clé est limitée : elle ne peut que lancer « deploy.sh preprod »
# (pas de terminal, pas d'autre commande, pas de redirection de ports).
set -eu

deploy_dir=$(cd "$(dirname "$0")" && pwd)
key="$HOME/.ssh/github_deploy_preprod"
auth="$HOME/.ssh/authorized_keys"

mkdir -p "$HOME/.ssh" && chmod 700 "$HOME/.ssh"

if [ ! -f "$key" ]; then
	ssh-keygen -q -t ed25519 -N "" -C "github-actions-preprod" -f "$key"
fi

restrictions="command=\"$deploy_dir/deploy.sh preprod\",no-port-forwarding,no-X11-forwarding,no-agent-forwarding,no-pty"
pub=$(cat "$key.pub")
touch "$auth" && chmod 600 "$auth"
grep -v "github-actions-preprod" "$auth" > "$auth.tmp" || true
printf '%s %s\n' "$restrictions" "$pub" >> "$auth.tmp"
mv "$auth.tmp" "$auth"

ip=$(hostname -I | awk '{print $1}')

cat <<MSG

==================================================================
Clé créée. Ajoutez deux secrets dans GitHub, pour mgf_api ET pour
mgf_frontend : Settings > Secrets and variables > Actions >
New repository secret.

1) Nom : VPS_SSH_KEY
   Valeur : tout le bloc ci-dessous, lignes BEGIN et END comprises.
------------------------------------------------------------------
$(cat "$key")
------------------------------------------------------------------

2) Nom : VPS_KNOWN_HOSTS
   Valeur : les lignes ci-dessous.
------------------------------------------------------------------
$(ssh-keyscan -t ed25519 "$ip" 2>/dev/null)
------------------------------------------------------------------

Ne collez ces valeurs nulle part ailleurs que dans GitHub.
==================================================================
MSG
