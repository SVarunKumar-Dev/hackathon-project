/// Build-time configuration supplied via `--dart-define-from-file=env/dev.json`.
/// These are demo tokens, not real authentication.
class AppConfig {
  const AppConfig._();

  static const baseUrl = String.fromEnvironment('BASE_URL');
  static const customerToken1 = String.fromEnvironment('CUSTOMER_TOKEN_1');
  static const customerToken2 = String.fromEnvironment('CUSTOMER_TOKEN_2');

  /// Offline UI work only: `--dart-define=USE_FAKE_REPO=true`. Never set for the demo.
  static const useFakeRepo = bool.fromEnvironment('USE_FAKE_REPO');

  /// Voice input is off until it is ready: the mic shows "Voice coming soon".
  /// Turn on with `--dart-define=VOICE_ENABLED=true`.
  static const voiceEnabled = bool.fromEnvironment('VOICE_ENABLED');

  static bool get isConfigured =>
      baseUrl.isNotEmpty &&
      customerToken1.isNotEmpty &&
      customerToken2.isNotEmpty;

  static BackendMode get mode => useFakeRepo
      ? BackendMode.fake
      : isConfigured
      ? BackendMode.gateway
      : BackendMode.misconfigured;
}

/// Which backend the app talks to.
enum BackendMode {
  /// The real Kaval AI gateway.
  gateway,

  /// Offline fake repository, only when USE_FAKE_REPO=true.
  fake,

  /// BASE_URL or a token is missing: the app shows a setup error instead of
  /// silently falling back to fake replies.
  misconfigured,
}
