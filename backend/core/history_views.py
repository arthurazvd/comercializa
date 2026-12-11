from decimal import InvalidOperation
from xml.etree.ElementTree import ParseError
from defusedxml.common import DefusedXmlException
from django.conf import settings
from django.db import IntegrityError
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from core.history_import import import_history

class HistoryImportView(APIView):
    parser_classes = [MultiPartParser]
    def post(self, request):
        if settings.REQUIRE_AUTH and not request.user.is_staff:
            return Response({'detail':'Importação exige administrador.'}, status=403)
        file = request.FILES.get('file')
        if not file or file.size > 8_000_000:
            return Response({'detail':'Selecione XML de até 8 MB.'}, status=400)
        apply = request.data.get('apply') == 'true'
        try:
            result = import_history(file.read(), apply=apply)
        except IntegrityError:
            return Response({'detail':'Lote já importado ou conflito de cadastro. Nada foi gravado.'}, status=409)
        except (ValueError, KeyError, InvalidOperation, ParseError, DefusedXmlException, OverflowError) as exc:
            return Response({'detail':str(exc)}, status=400)
        return Response(result, status=201 if apply else 200)
