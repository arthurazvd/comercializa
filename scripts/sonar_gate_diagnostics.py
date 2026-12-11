"""Report failed gate conditions for this analysis, without exposing credentials."""
import base64
import json
import os
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def main():
    report = Path('.scannerwork/report-task.txt')
    if not report.is_file():
        print('Relatório do scanner indisponível; consulte o log anterior.')
        return
    task = dict(line.split('=', 1) for line in report.read_text().splitlines() if '=' in line)
    host = os.environ['SONAR_HOST_URL'].rstrip('/')
    token = os.environ['SONAR_TOKEN']
    auth = base64.b64encode(f'{token}:'.encode()).decode()

    def get(endpoint, **params):
        url = f'{host}/api/{endpoint}?{urlencode(params)}'
        request = Request(url, headers={'Authorization': f'Basic {auth}'})
        with urlopen(request, timeout=20) as response:
            return json.load(response)

    try:
        ce = get('ce/task', id=task['ceTaskId'])['task']
        if ce['status'] != 'SUCCESS' or not ce.get('analysisId'):
            print('Processamento da análise:', ce['status'])
            return
        gate = get('qualitygates/project_status', analysisId=ce['analysisId'])['projectStatus']
        print('Quality Gate:', gate['status'])
        for condition in gate['conditions']:
            print(f"{condition['status']}: {condition['metricKey']} | obtido={condition.get('actualValue', 'N/A')} | regra={condition.get('comparator', '')} {condition.get('errorThreshold', '')}")
    except (URLError, KeyError, ValueError, TimeoutError):
        print('API do SonarQube indisponível ou sem permissão para detalhes; consulte o painel.')


if __name__ == '__main__':
    main()
