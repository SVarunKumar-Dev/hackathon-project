import '../entities/chat_enums.dart';

/// Stores one serialized chat history per demo customer on the device.
/// Implementations must never throw to callers for "not found": return null.
abstract interface class ChatHistoryRepository {
  Future<String?> read(DemoCustomer customer);
  Future<void> write(DemoCustomer customer, String serialized);
}
