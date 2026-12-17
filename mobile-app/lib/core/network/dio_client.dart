import 'package:dio/dio.dart';

/// Builds the Dio instance. Deliberately has no logging interceptor so request
/// bodies and Authorization headers are never written to logs.
Dio createDio(String baseUrl) {
  return Dio(
    BaseOptions(
      baseUrl: baseUrl,
      connectTimeout: const Duration(seconds: 10),
      sendTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 30),
      contentType: Headers.jsonContentType,
      responseType: ResponseType.json,
    ),
  );
}
