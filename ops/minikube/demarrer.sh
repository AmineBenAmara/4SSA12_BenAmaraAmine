#!/usr/bin/env bash
set -euo pipefail
if [[ "$(id -u)" -eq 0 ]]; then
    echo 'Lancer ce script avec le compte Ubuntu aaminee, sans sudo.' >&2
    exit 1
fi
minikube start --driver=docker --cpus=2 --memory=2048 --disk-size=20g
minikube status
kubectl --context=minikube get nodes -o wide
kubectl --context=minikube cluster-info
