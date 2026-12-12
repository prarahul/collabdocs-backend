
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler


class ConflictError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The requested resource already exists."
    default_code = "conflict"


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is None:
        return None

    original_data = response.data

    if isinstance(original_data, dict):
        detail = original_data.get("detail")
    else:
        detail = None

    if detail is not None:
        message = str(detail)
    elif response.status_code == 400:
        message = "Request validation failed."
    else:
        message = "The request could not be completed."

    response.data = {
        "error": {
            "status": response.status_code,
            "message": message,
            "details": original_data,
        }
    }

    return response
