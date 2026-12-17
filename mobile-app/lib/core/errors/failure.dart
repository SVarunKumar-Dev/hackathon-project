/// Typed failures surfaced to the presentation layer. Never carry raw user
/// messages or tokens.
sealed class Failure {
  const Failure();

  /// False when sending the same request again cannot succeed (bad token,
  /// wrong role, invalid message). The UI offers Retry only when true.
  bool get isRetryable => true;
}

/// No connectivity / host unreachable.
class OfflineFailure extends Failure {
  const OfflineFailure();
}

class TimeoutFailure extends Failure {
  const TimeoutFailure();
}

/// HTTP 401: missing or invalid demo token.
class UnauthorizedFailure extends Failure {
  const UnauthorizedFailure();

  @override
  bool get isRetryable => false;
}

/// HTTP 403: the token is valid but has the wrong role (e.g. an admin token).
class ForbiddenFailure extends Failure {
  const ForbiddenFailure();

  @override
  bool get isRetryable => false;
}

/// HTTP 422: request rejected by validation.
class ValidationFailure extends Failure {
  const ValidationFailure([this.serverMessage]);

  /// The gateway's `error.message`. It names fields only, never the message text.
  final String? serverMessage;

  @override
  bool get isRetryable => false;
}

/// HTTP 503: classifier or LLM unavailable.
class ServiceUnavailableFailure extends Failure {
  const ServiceUnavailableFailure();
}

/// The request was cancelled by the caller.
class CancelledFailure extends Failure {
  const CancelledFailure();
}

/// Anything else (other 4xx/5xx, malformed response ...).
class UnknownFailure extends Failure {
  const UnknownFailure([this.statusCode]);
  final int? statusCode;
}
