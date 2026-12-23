from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from reclamations.services import RegleMetierError


def gestionnaire_exceptions(exc, context):
    """Transforme les violations de règles métier en réponses 400 lisibles.

    Format : {"detail": "...", "code": "...", ...détails}
    """
    if isinstance(exc, RegleMetierError):
        return Response(
            {"detail": exc.message, "code": exc.code, **exc.details},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return exception_handler(exc, context)
