"""Verifie la collecte reelle, le dashboard provisionne et la separation du port de gestion."""
import base64
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request


def get(url, authenticated=False):
    headers = {}
    if authenticated:
        secret_dir = Path(os.environ.get('MONITORING_SECRETS_DIR', '/var/lib/jenkins/deploy/monitoring-secrets'))
        password = (secret_dir / 'grafana-admin-password').read_text().strip()
        headers['Authorization'] = 'Basic ' + base64.b64encode(('admin:' + password).encode()).decode()
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


for _ in range(20):
    get('http://127.0.0.1:8280/entreprise/all')
    time.sleep(0.05)
deadline = time.monotonic() + 180
while True:
    targets = get('http://127.0.0.1:9090/api/v1/targets')['data']['activeTargets']
    app = [target for target in targets if target['labels'].get('job') == 'spring-boot']
    if len(app) == 1 and app[0]['health'] == 'up':
        break
    if time.monotonic() > deadline:
        raise SystemExit('La cible Spring Boot ne remonte pas UP ; monitoring non valide.')
    time.sleep(5)

health = get('http://127.0.0.1:3000/api/health')
assert health['database'] == 'ok'
datasource = get('http://127.0.0.1:3000/api/datasources/uid/prometheus-local', True)
assert datasource['type'] == 'prometheus' and datasource['url'] == 'http://prometheus:9090'
dashboard = get('http://127.0.0.1:3000/api/dashboards/uid/gestion-projets-devops', True)
assert len(dashboard['dashboard']['panels']) == 8 and dashboard['meta']['provisioned']
try:
    get('http://127.0.0.1:3000/api/dashboards/uid/gestion-projets-devops')
except urllib.error.HTTPError as error:
    assert error.code in (401, 403)
else:
    raise AssertionError('Le dashboard ne doit pas autoriser un acces anonyme.')
try:
    get('http://127.0.0.1:8280/actuator/prometheus')
except urllib.error.HTTPError as error:
    assert error.code == 404
else:
    raise AssertionError('Le port public de l application ne doit pas exposer les metriques.')

queries = {
    'disponibilite': 'up{job="spring-boot"}',
    'requetes_http_total': 'sum(http_server_requests_seconds_count{application="gestion-projets-spring"})',
    'jvm_heap_octets': 'sum(jvm_memory_used_bytes{application="gestion-projets-spring",area="heap"})',
    'threads_jvm': 'jvm_threads_live_threads{application="gestion-projets-spring"}',
    'connexions_mysql_actives': 'hikaricp_connections_active{application="gestion-projets-spring"}',
}
metrics = {}
for name, query in queries.items():
    url = 'http://127.0.0.1:9090/api/v1/query?' + urllib.parse.urlencode({'query': query})
    result = get(url)['data']['result']
    assert result, 'Metrique absente : ' + name
    metrics[name] = [entry['value'][1] for entry in result]
assert metrics['disponibilite'] == ['1']
assert float(metrics['requetes_http_total'][0]) > 0
assert float(metrics['jvm_heap_octets'][0]) > 0
proof = {
    'verifiedAt': datetime.now(timezone.utc).isoformat(),
    'grafanaVersion': health['version'], 'target': app[0]['scrapeUrl'],
    'targetHealth': app[0]['health'], 'metrics': metrics,
    'dashboardUid': 'gestion-projets-devops', 'panels': 8,
    'authenticationRequired': True, 'publicMetricsEndpointExposed': False,
}
output = Path('backend/target/monitoring-resultats.json')
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(proof, indent=2))
print('Prometheus : cible Spring Boot UP, metriques HTTP/JVM/MySQL presentes.')
print('Grafana : datasource reliee, dashboard de 8 panneaux provisionne, authentification active.')
print('Port 8280 : metriques non exposees ; collecte interne sur le port 9091.')
