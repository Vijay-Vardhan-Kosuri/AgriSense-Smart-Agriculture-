"""Consistent REST API error formatting for AgriSense Intelligence."""

from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        if isinstance(detail, dict) and "detail" in detail:
            message = str(detail["detail"])
        elif isinstance(detail, list) and detail:
            message = str(detail[0])
        else:
            message = "Request validation or authorization failed."
        response.data = {
            "success": False,
            "status_code": response.status_code,
            "message": message,
            "errors": detail,
        }
    return response
