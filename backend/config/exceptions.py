import logging

from django.http import JsonResponse
from rest_framework import exceptions
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger("fintrack.security")


def page_not_found(request, exception=None):
    return JsonResponse(
        {"detail": "O recurso solicitado não foi encontrado."},
        status=404,
    )


def server_error(request):
    return JsonResponse(
        {"detail": "Ocorreu um erro interno. Tente novamente mais tarde."},
        status=500,
    )


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        logger.error(
            "Unhandled API exception",
            extra={
                "event": "api.unhandled_exception",
                "exception_type": type(exc).__name__,
            },
        )
        return Response(
            {"detail": "Ocorreu um erro interno. Tente novamente mais tarde."},
            status=500,
        )

    if isinstance(exc, (exceptions.AuthenticationFailed, exceptions.NotAuthenticated)):
        response.data = {"detail": "Autenticação inválida ou expirada."}
    elif isinstance(exc, exceptions.PermissionDenied):
        response.data = {"detail": "Você não tem permissão para esta ação."}
    elif isinstance(exc, exceptions.NotFound):
        response.data = {"detail": "O recurso solicitado não foi encontrado."}
    elif not isinstance(exc, ValidationError):
        response.data = {"detail": "Não foi possível processar a solicitação."}
    return response
