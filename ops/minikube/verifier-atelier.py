"""Execute les verifications de l'atelier 7 et nettoie uniquement son propre Pod."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
proofs = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / 'preuves-locales/minikube'
proofs.mkdir(parents=True, exist_ok=True)
log = []
kubectl = ['kubectl', '--context=minikube']


def run(args, filename=None, timeout=300, allowed=(0,)):
    log.append('$ ' + shlex.join(args))
    print(log[-1], flush=True)
    result = subprocess.run(args, cwd=root, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, timeout=timeout)
    log.append(result.stdout)
    if filename:
        (proofs / filename).write_text(result.stdout)
    if filename and filename.endswith('.json'):
        print('Donnees JSON enregistrees : ' + filename, flush=True)
    else:
        print(result.stdout, end='', flush=True)
    (proofs / 'atelier7-commandes.log').write_text('\n'.join(log))
    if result.returncode not in allowed:
        raise RuntimeError(f'Commande interrompue avec code {result.returncode}')
    return result


run(['minikube', 'status'], 'minikube-status.txt')
run(kubectl + ['wait', '--for=condition=Ready', 'node/minikube', '--timeout=180s'])
run(kubectl + ['get', 'nodes', '-o', 'wide'], 'nodes.txt')
run(kubectl + ['cluster-info'], 'cluster-info.txt')
run(kubectl + ['wait', '--for=condition=Ready', 'pod', '--all', '-n', 'kube-system', '--timeout=180s'])
run(kubectl + ['get', 'pods', '-n', 'kube-system', '-o', 'wide'], 'kube-system.txt')
node = json.loads(run(kubectl + ['get', 'node', 'minikube', '-o', 'json'], 'node.json').stdout)
run(kubectl + ['describe', 'node', 'minikube'], 'describe-node.txt')
run(['minikube', 'ssh', '--', 'uname -a; systemctl is-active kubelet'], 'ssh-noeud.txt')
existing = run(kubectl + ['get', 'pod', 'test-pod', '--ignore-not-found', '-o', 'name'])
if existing.stdout.strip():
    raise SystemExit('Un Pod test-pod existe deja : aucun remplacement ni nettoyage effectue.')
created_uid = None
pod = None
cleaned = False
try:
    result = run(kubectl + ['run', 'test-pod', '--image=nginx', '--restart=Never',
        '--labels=atelier=architecture-minikube,app.kubernetes.io/managed-by=aminedevops', '-o', 'json'], 'test-pod-creation.json')
    created_uid = json.loads(result.stdout)['metadata']['uid']
    run(kubectl + ['wait', '--for=condition=Ready', 'pod/test-pod', '--timeout=300s'], timeout=320)
    run(kubectl + ['get', 'pods', '-o', 'wide'], 'pods-test.txt')
    run(kubectl + ['describe', 'pod', 'test-pod'], 'describe-test-pod.txt')
    pod = json.loads(run(kubectl + ['get', 'pod', 'test-pod', '-o', 'json'], 'test-pod-ready.json').stdout)
    run(kubectl + ['get', 'events', '--field-selector=involvedObject.uid=' + created_uid,
                  '--sort-by=.metadata.creationTimestamp'], 'evenements-test-pod.txt')
    conditions = {item['type']: item['status'] for item in pod['status']['conditions']}
    assert conditions.get('Ready') == 'True'
    assert conditions.get('PodScheduled') == 'True'
    assert pod['status']['phase'] == 'Running'
    assert pod['spec']['nodeName'] == 'minikube'
finally:
    if created_uid:
        current = json.loads(run(kubectl + ['get', 'pod', 'test-pod', '-o', 'json']).stdout)
        if current['metadata']['uid'] != created_uid:
            raise RuntimeError('Le Pod a ete remplace : nettoyage refuse pour proteger cet autre objet.')
        run(kubectl + ['delete', 'pod', 'test-pod', '--wait=true', '--timeout=60s'])
        cleaned = not run(kubectl + ['get', 'pod', 'test-pod', '--ignore-not-found', '-o', 'name']).stdout.strip()
        assert cleaned

summary = {
    'atelier': 7, 'context': 'minikube', 'node': node['metadata']['name'],
    'nodeInfo': node['status']['nodeInfo'], 'capacity': node['status']['capacity'],
    'allocatable': node['status']['allocatable'],
    'nodeConditions': {item['type']: item['status'] for item in node['status']['conditions']},
    'pod': {'uid': created_uid, 'phaseObserved': pod['status']['phase'],
            'node': pod['spec']['nodeName'], 'conditions': conditions, 'cleaned': cleaned},
}
(proofs / 'resultats-atelier7.json').write_text(json.dumps(summary, indent=2))
print('ATELIER 7 REUSSI : noeud Ready, Pod Running/Ready/PodScheduled, Pod de test supprime.')
