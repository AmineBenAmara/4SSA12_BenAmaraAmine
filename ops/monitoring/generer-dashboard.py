"""Genere le tableau de bord versionne sans credential ni cle API."""
import json
from pathlib import Path

base = Path(__file__).resolve().parent
common = '{application="gestion-projets-spring"}'
specs = [
    ('Disponibilite Spring', 'up{job="spring-boot"}', 'none', 'stat'),
    ('Requetes HTTP par seconde', f'sum(rate(http_server_requests_seconds_count{common}[2m]))', 'reqps', 'timeseries'),
    ('Latence HTTP moyenne', f'sum(rate(http_server_requests_seconds_sum{common}[2m])) / clamp_min(sum(rate(http_server_requests_seconds_count{common}[2m])), 0.000001)', 's', 'timeseries'),
    ('Erreurs HTTP 5xx par seconde', 'sum(rate(http_server_requests_seconds_count{application="gestion-projets-spring",status=~"5.."}[2m])) or vector(0)', 'reqps', 'timeseries'),
    ('Memoire JVM heap', 'sum(jvm_memory_used_bytes{application="gestion-projets-spring",area="heap"})', 'bytes', 'timeseries'),
    ('CPU du processus', f'process_cpu_usage{common} * 100', 'percent', 'timeseries'),
    ('Threads JVM actifs', f'jvm_threads_live_threads{common}', 'none', 'timeseries'),
    ('Connexions MySQL actives', f'hikaricp_connections_active{common}', 'none', 'timeseries'),
]
panels = []
for index, (title, expression, unit, kind) in enumerate(specs):
    panel = {
        'id': index + 1, 'title': title, 'type': kind,
        'gridPos': {'h': 8, 'w': 12, 'x': (index % 2) * 12, 'y': (index // 2) * 8},
        'datasource': {'type': 'prometheus', 'uid': 'prometheus-local'},
        'targets': [{'refId': 'A', 'expr': expression, 'legendFormat': title}],
        'fieldConfig': {'defaults': {'unit': unit}, 'overrides': []},
        'options': {'legend': {'displayMode': 'list', 'placement': 'bottom'}},
    }
    if kind == 'stat':
        panel['fieldConfig']['defaults'].update({
            'mappings': [{'type': 'value', 'options': {'0': {'text': 'INDISPONIBLE', 'color': 'red'}, '1': {'text': 'DISPONIBLE', 'color': 'green'}}}],
            'thresholds': {'mode': 'absolute', 'steps': [{'color': 'red', 'value': None}, {'color': 'green', 'value': 1}]},
        })
        panel['options'] = {'colorMode': 'background', 'reduceOptions': {'calcs': ['lastNotNull'], 'fields': '', 'values': False}}
    panels.append(panel)
dashboard = {
    'uid': 'gestion-projets-devops', 'title': 'Projet DevOps - Spring Boot',
    'schemaVersion': 39, 'version': 1, 'editable': False,
    'refresh': '15s', 'timezone': 'browser', 'time': {'from': 'now-15m', 'to': 'now'},
    'tags': ['devops', 'spring-boot', '4ssa12'], 'panels': panels,
    'links': [
        {'title': 'Application', 'url': 'http://localhost:8282/', 'type': 'link', 'targetBlank': True},
        {'title': 'Jenkins', 'url': 'http://localhost:8090/', 'type': 'link', 'targetBlank': True},
        {'title': 'SonarQube', 'url': 'http://localhost:9000/', 'type': 'link', 'targetBlank': True},
    ],
}
target = base / 'grafana/dashboards/projet-devops.json'
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(dashboard, indent=2, ensure_ascii=False), encoding='utf8')
print('Dashboard Grafana genere : 8 panneaux, datasource prometheus-local.')
