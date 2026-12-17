import '../../../../core/errors/result.dart';
import '../entities/cancel_signal.dart';
import '../entities/chat_enums.dart';
import '../entities/chat_reply.dart';

abstract interface class ChatRepository {
  Future<Result<ChatReply>> sendMessage({
    required DemoCustomer customer,
    required String message,
    required InputMode inputMode,
    CancelSignal? cancel,
  });
}
