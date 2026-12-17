import 'package:dio/dio.dart';

import '../../../../core/errors/failure.dart';
import '../../../../core/errors/result.dart';
import '../../domain/entities/cancel_signal.dart';
import '../../domain/entities/chat_enums.dart';
import '../../domain/entities/chat_reply.dart';
import '../../domain/repositories/chat_repository.dart';
import '../datasources/chat_remote_data_source.dart';

class ChatRepositoryImpl implements ChatRepository {
  ChatRepositoryImpl(this._remote);

  final ChatRemoteDataSource _remote;

  @override
  Future<Result<ChatReply>> sendMessage({
    required DemoCustomer customer,
    required String message,
    required InputMode inputMode,
    CancelSignal? cancel,
  }) async {
    try {
      final reply = await _remote.sendMessage(
        customer: customer,
        message: message.trim(),
        inputMode: inputMode,
        cancel: cancel,
      );
      return Success(reply);
    } on DioException catch (e) {
      return Err(_map(e));
    } on Object {
      // Malformed payload or unexpected error: never include its content.
      return const Err(UnknownFailure());
    }
  }

  Failure _map(DioException e) {
    switch (e.type) {
      case DioExceptionType.cancel:
        return const CancelledFailure();
      case DioExceptionType.connectionTimeout:
      case DioExceptionType.sendTimeout:
      case DioExceptionType.transformTimeout:
      case DioExceptionType.receiveTimeout:
        return const TimeoutFailure();
      case DioExceptionType.connectionError:
        return const OfflineFailure();
      case DioExceptionType.badResponse:
        return _mapStatus(e.response);
      case DioExceptionType.badCertificate:
      case DioExceptionType.unknown:
        return ChatRemoteDataSource.isOffline(e)
            ? const OfflineFailure()
            : const UnknownFailure();
    }
  }

  Failure _mapStatus(Response<dynamic>? response) {
    final status = response?.statusCode;
    switch (status) {
      case 401:
        return const UnauthorizedFailure();
      case 403:
        return const ForbiddenFailure();
      case 422:
        return ValidationFailure(_errorMessage(response?.data));
      case 503:
        return const ServiceUnavailableFailure();
      default:
        return UnknownFailure(status);
    }
  }

  String? _errorMessage(Object? data) {
    if (data is Map && data['error'] is Map) {
      final m = (data['error'] as Map)['message'];
      if (m is String) return m;
    }
    return null;
  }
}
