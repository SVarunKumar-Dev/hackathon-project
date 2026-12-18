import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../core/config/app_config.dart';
import '../../../../core/network/dio_client.dart';
import '../../data/datasources/chat_remote_data_source.dart';
import '../../data/repositories/chat_history_repository_impl.dart';
import '../../data/repositories/chat_repository_impl.dart';
import '../../data/repositories/fake_chat_repository.dart';
import '../../domain/entities/chat_enums.dart';
import '../../domain/repositories/chat_history_repository.dart';
import '../../domain/repositories/chat_repository.dart';
import '../controller/chat_controller.dart';
import '../controller/chat_state.dart';

/// Which backend is in use. Overridden in tests.
final backendModeProvider = Provider<BackendMode>((ref) => AppConfig.mode);

/// True only when USE_FAKE_REPO=true was passed explicitly.
final usingFakeRepositoryProvider = Provider<bool>(
  (ref) => ref.watch(backendModeProvider) == BackendMode.fake,
);

/// Not autoDispose: the repository (and its Dio client) must outlive any single
/// read. An autoDispose provider that is only `read` can be disposed while a
/// request is in flight, and its onDispose would force-close Dio mid-request.
/// It is closed when the ProviderScope is disposed.
final chatRepositoryProvider = Provider<ChatRepository>((ref) {
  switch (ref.watch(backendModeProvider)) {
    case BackendMode.fake:
      return FakeChatRepository();
    case BackendMode.misconfigured:
      throw StateError('Gateway configuration missing (BASE_URL / tokens).');
    case BackendMode.gateway:
      break;
  }
  final dio = createDio(AppConfig.baseUrl);
  ref.onDispose(() => dio.close(force: true));
  return ChatRepositoryImpl(
    ChatRemoteDataSource(
      dio: dio,
      tokens: {
        DemoCustomer.customer1: AppConfig.customerToken1,
        DemoCustomer.customer2: AppConfig.customerToken2,
      },
    ),
  );
});

/// On-device chat history. Encrypted storage only when talking to the real
/// gateway; the offline fake mode (and tests) keep history in memory.
final chatHistoryRepositoryProvider = Provider<ChatHistoryRepository>((ref) {
  return ref.watch(backendModeProvider) == BackendMode.gateway
      ? SecureChatHistoryRepository()
      : InMemoryChatHistoryRepository();
});

final chatControllerProvider =
    NotifierProvider.autoDispose<ChatController, ChatState>(ChatController.new);
