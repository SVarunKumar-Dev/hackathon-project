import 'package:flutter_secure_storage/flutter_secure_storage.dart';

import '../../domain/entities/chat_enums.dart';
import '../../domain/repositories/chat_history_repository.dart';

/// Encrypted on-device history (Android: AES-GCM, key wrapped by the Android
/// Keystore). Kept until the app is uninstalled; android:allowBackup="false"
/// stops Android from restoring it after a reinstall.
class SecureChatHistoryRepository implements ChatHistoryRepository {
  SecureChatHistoryRepository([FlutterSecureStorage? storage])
    : _storage = storage ?? const FlutterSecureStorage();

  final FlutterSecureStorage _storage;

  static String keyFor(DemoCustomer customer) =>
      'kaval.chat_history.v1.${customer.name}';

  @override
  Future<String?> read(DemoCustomer customer) =>
      _storage.read(key: keyFor(customer));

  @override
  Future<void> write(DemoCustomer customer, String serialized) =>
      _storage.write(key: keyFor(customer), value: serialized);
}

/// Process-memory history: used for the offline fake mode and in tests.
class InMemoryChatHistoryRepository implements ChatHistoryRepository {
  final Map<DemoCustomer, String> _data = {};

  @override
  Future<String?> read(DemoCustomer customer) async => _data[customer];

  @override
  Future<void> write(DemoCustomer customer, String serialized) async =>
      _data[customer] = serialized;
}
