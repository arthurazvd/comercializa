from pathlib import Path
from django.core.management.base import BaseCommand, CommandError
from core.history_import import import_history
from django.db import IntegrityError
from decimal import InvalidOperation
from xml.etree.ElementTree import ParseError
from defusedxml.common import DefusedXmlException

class Command(BaseCommand):
    help = 'Importa histórico XML. Prévia por padrão.'
    def add_arguments(self, parser):
        parser.add_argument('xml')
        parser.add_argument('--apply', action='store_true')
    def handle(self, *args, **options):
        try:
            result = import_history(Path(options['xml']).read_bytes(), apply=options['apply'])
        except (OSError, ValueError, KeyError, InvalidOperation, ParseError, DefusedXmlException, IntegrityError, OverflowError) as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(self.style.SUCCESS(str(result)))
