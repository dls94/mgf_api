#!/bin/sh
# Met à jour et (re)démarre une instance du site.
#   ./deploy.sh preprod      ou      ./deploy.sh prod
# Récupère la dernière version de mgf_api et mgf_frontend (branche main),
# reconstruit les images, applique les migrations et redémarre.
set -eu

main() {
	env_name=${1:-}
	case "$env_name" in
		preprod|prod) ;;
		*) echo "Usage : $0 preprod|prod" >&2; exit 1 ;;
	esac

	deploy_dir=$(cd "$(dirname "$0")" && pwd)
	root=$(cd "$deploy_dir/../.." && pwd)
	env_file="$deploy_dir/app/env/$env_name.env"

	[ -f "$env_file" ] || { echo "Fichier manquant : $env_file (voir $env_name.env.example)" >&2; exit 1; }
	if grep -q "=a-generer" "$env_file"; then
		echo "$env_file contient encore « a-generer » : remplacez ces valeurs." >&2
		exit 1
	fi

	# Un seul déploiement à la fois (GitHub peut en lancer deux de suite).
	exec 9>/tmp/magnify-deploy.lock
	flock 9

	echo "→ Récupération du code"
	git -C "$root/mgf_api" pull --ff-only
	git -C "$root/mgf_frontend" pull --ff-only

	echo "→ Construction et démarrage de $env_name"
	cd "$deploy_dir/app"
	docker compose --env-file "$env_file" up -d --build --remove-orphans

	docker image prune -f >/dev/null
	echo "✓ $env_name à jour"
	docker compose --env-file "$env_file" ps
}

# Tout le script est lu avant de s'exécuter : le « git pull » peut le modifier sans risque.
main "$@"
exit
