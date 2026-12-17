import 'dart:io';

import 'package:dio/dio.dart';

import '../../domain/entities/cancel_signal.dart';
import '../../domain/entities/chat_enums.dart';
import '../../domain/entities/chat_reply.dart';
import '../models/chat_reply_dto.dart';

/// Talks to the gateway over Dio. Throws [DioException]; the repository maps
/// those to typed failures.
class ChatRemoteDataSource {
  ChatRemoteDataSource({required this._dio, required this._tokens});

  final Dio _dio;
  final Map<DemoCustomer, String> _tokens;

  Future<ChatReply> sendMessage({
    required DemoCustomer customer,
    required String message,
    required InputMode inputMode,
    CancelSignal? cancel,
  }) async {
    final token = CancelToken();
    cancel?.onCancel(() => token.cancel());
    final response = await _dio.post<Object?>(
      '/v1/chat',
      data: {'message': message, 'inputMode': inputMode.name},
      options: Options(
        headers: {'Authorization': 'Bearer ${_tokens[customer] ?? ''}'},
      ),
      cancelToken: token,
    );
    return ChatReplyDto.fromJson(
      response.data,
      llmModeHeaderValue: response.headers.value(ChatReplyDto.llmModeHeader),
    );
  }

  /// True when [e] looks like "no network" rather than a server answer.
  static bool isOffline(DioException e) =>
      e.type == DioExceptionType.connectionError || e.error is SocketException;
}
