class GatewayError(Exception):
    """Base class for domain errors the API maps to the error envelope."""

    code = "INTERNAL_ERROR"
    message = "Internal error."

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.message)
        self.message = message or self.message


class Unauthorized(GatewayError):
    code = "UNAUTHORIZED"
    message = "Missing or invalid token."


class Forbidden(GatewayError):
    code = "FORBIDDEN"
    message = "This token cannot access this resource."


class LlmSetupRejected(GatewayError):
    code = "LLM_CHECK_FAILED"
    message = (
        "The provider rejected the key or could not be reached. The previous setup is still active."
    )


class ServiceUnavailable(GatewayError):
    code = "SERVICE_UNAVAILABLE"
    message = "Safety check unavailable. Please try again."
