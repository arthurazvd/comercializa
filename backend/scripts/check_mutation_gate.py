"""Fail closed on incomplete runs; enforce explicit mutation score policy."""
import re
import sys
from pathlib import Path
import xml.etree.ElementTree as ET
from decimal import Decimal


def evaluate(log, xml, code, threshold=Decimal('95')):
    matches = re.findall(r'(\d+)/(\d+)\s+🎉\s*(\d+)\s+⏰\s*(\d+)\s+🤔\s*(\d+)\s+🙁\s*(\d+)\s+🔇\s*(\d+)', log)
    if not matches:
        raise ValueError('Sem contadores de mutacao')
    done, total, killed, timeout, suspicious, survived, skipped = map(int, matches[-1])
    if not total or done != total or killed + survived != total or timeout or suspicious or skipped:
        raise ValueError('Execucao incompleta ou com resultados inconclusivos')
    if code != (2 if survived else 0):
        raise ValueError(f'Codigo de saida inesperado: {code}')
    root = ET.fromstring(xml)
    cases = list(root.iter('testcase'))
    failures = [c.find('failure') for c in cases if c.find('failure') is not None]
    if (len(cases) != total or len(failures) != survived or
        any(f.get('message') != 'bad_survived' for f in failures) or
        any(c.find('error') is not None or c.find('skipped') is not None for c in cases)):
        raise ValueError('XML inconsistente com os resultados do log')
    score = Decimal(killed) * 100 / total
    return f'Mutation Score: {score:.2f}% ({killed}/{total}); sobreviventes: {survived}; meta: {threshold}%', score >= threshold


if __name__ == '__main__':
    try:
        message, passed = evaluate(Path('mutation-run.log').read_text(encoding='utf-8'),
            Path('mutation-results.xml').read_text(encoding='utf-8'), int(Path('mutation-exit-code.txt').read_text()))
        print(message)
        sys.exit(0 if passed else 1)
    except (OSError, ValueError, ET.ParseError) as exc:
        print(f'Quality Gate: {exc}', file=sys.stderr)
        sys.exit(1)
