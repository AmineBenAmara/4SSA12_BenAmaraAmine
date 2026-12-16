#!/usr/bin/env bash
set -euo pipefail
if [[ "$(id -u)" -eq 0 ]]; then
    echo 'Lancer ce script avec le compte Ubuntu aaminee, sans sudo.' >&2
    exit 1
fi
minikube start --driver=docker --cpus=2 --memory=2048 --disk-size=20g
# Le pilote Docker peut laisser les CPU visibles de l'hote sans quota :
# appliquer explicitement la limite demandee au conteneur du noeud.
docker update --cpus=2 minikube > /dev/null
minikube status
kubectl --context=minikube wait --for=condition=Ready node/minikube --timeout=180s
kubectl --context=minikube get nodes -o wide
kubectl --context=minikube cluster-info
