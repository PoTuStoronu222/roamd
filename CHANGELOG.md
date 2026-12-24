# roamd 1.4.4-r1

## Исправления

- Исправлена периодическая потеря оформления страниц Mesh и роуминга при переходах между ними в SPA-теме Footstrap: каждая страница теперь самостоятельно загружает общий CSS.
- Добавлен регрессионный тест жизненного цикла стилей, включая режим управляемого узла.
- CSS, алгоритмы роуминга и настройки сети не изменены.

## Fixes

- Fix intermittent loss of Mesh and roaming page styles when navigating in the Footstrap SPA theme: each view now owns its shared stylesheet link.
- Add a stylesheet-lifetime regression test covering the managed-node view.
- No changes to CSS rules, roaming algorithms or network configuration.

---

# roamd 1.4.3-r1

## Изменения

- Выделен отдельный диапазон 6 ГГц для наблюдений, политики, привязки, профилей и карты Mesh. Для 6 ГГц применяется WPA3-SAE/PMF, а WPA2 не переносится в этот диапазон.
- Активные Beacon Request отправляются только клиентам, объявившим поддержку активных измерений.
- Выбор точки учитывает фактическую скорость приёма, загрузку канала и число станций; добавлено отслеживание повторных запросов перехода.
- При сбое запроса параметров безопасности клиента hostapd повторяет опрос вместо сохранения неопределённого результата до переподключения.
- Добавлены панель и интерактивная карта Mesh, фактический трафик, состояние контроллера, подписи клиентов и единые стили LuCI.
- Добавлен подбор порогов по журналу с предварительным просмотром и отдельным применением.
- Замена wpad требует предварительно загруженных пакетов и точной версии для отката; проверка APK-подписей остаётся включённой.
- Сохранены собственные подписанные фиды, архитектуры OpenWrt 23.05/24.10/25.12, TLS IP SAN и строгая проверка загрузок.

Улучшения адаптированы из [teuchezh/roamd](https://github.com/teuchezh/roamd/tree/619509415c86648b4c0cc83b4b3f4f13de5a04f3) (Apache-2.0); оригинальный проект [Ground-Zerro/roamd](https://github.com/Ground-Zerro/roamd).

## Changes

- Separate 6 GHz measurements, policies, client restrictions, Mesh profiles and map; WPA3-SAE/PMF for 6 GHz backhaul.
- Respect active Beacon Request capability.
- Traffic/airtime/station-aware roaming, retry tracking, and re-query association security on transient errors.
- Interactive Mesh map, dashboard, measured traffic, controller state and consistent LuCI styling.
- Preview roaming threshold recommendations before applying.
- Stage replacement and exact rollback wpad packages without disabling APK signature verification.
- Preserve the fork's signed feeds, strict TLS and all three supported stable OpenWrt branches.

---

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
