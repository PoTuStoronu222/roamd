# roamd 1.3.2-r1

## Исправления

- Сертификаты новых узлов содержат IP в SAN: исправлена несовместимость строгой проверки HTTPS при подключении по IP.
- Исправлено усечение длинных названий архитектур OpenWrt и проверка соответствия SDK.
- Загрузка пакетов требует проверенного HTTPS, а неполные загрузки отклоняются.
- Обновление контроллера и узлов проверяет подписанный манифест и SHA-256 полного файла. Для APK также проверяются собственные подписи пакетов и индекса.
- Убран неподписанный резервный путь установки и автоматический переход на чужой источник. Ошибка проверки репозитория не отображается как отсутствие обновлений.
- Исправлена обработка ошибок запуска RPC и оформление подсказки подключения узла в тёмной теме.
- Репозиторий и установщик независимы от Freenetic; исходное авторство и лицензия Apache-2.0 сохранены.

## Fixes

- Correct IP subject alternative names for node certificates and strict HTTPS validation.
- Correct long OpenWrt architecture identifiers and SDK selection.
- Reject incomplete downloads and require verified HTTPS.
- Verify signed package manifests and complete-file SHA-256 for controller and node updates; verify native APK and index signatures.
- Remove unsigned fallback installation and unrelated feed fallback; report update check errors correctly.
- Fix RPC startup cleanup and dark-theme enrollment hint.
- Standalone repository and installer; upstream attribution and Apache-2.0 license preserved.

## Поддержка / Support

Stable OpenWrt series: 23.05 (IPK), 24.10 (IPK), 25.12 (APK). SNAPSHOT is not included. Hardware validation is separate from build verification.
