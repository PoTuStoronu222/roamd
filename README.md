<a id="ru"></a>
# roamd — роуминг Wi-Fi и Mesh для OpenWrt

**RU** | [EN](#en)

Самостоятельный форк [Ground-Zerro/roamd](https://github.com/Ground-Zerro/roamd). Проект сохраняет исходную архитектуру, историю и лицензию Apache-2.0; не требует Freenetic.

[![QA](https://github.com/PoTuStoronu222/roamd/actions/workflows/qa.yml/badge.svg?branch=dev%2Fstandalone-roamd)](https://github.com/PoTuStoronu222/roamd/actions/workflows/qa.yml) [![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

## Возможности

- 802.11k/v/r, управление переходами между 2,4 и 5 ГГц и между точками доступа, если клиент поддерживает соответствующие механизмы.
- Mesh с единым контроллером, профилями Wi-Fi, списком клиентов и журналом переходов, проводным или беспроводным транспортом.
- `roamd` (демон на C), `luci-app-roamd` (Сеть → Роуминг Wi-Fi), `luci-i18n-roamd-ru` (русский перевод).

## Состояние форка

Кандидат **1.3.1-r1**, OpenWrt **25.12.7**, `mediatek/filogic`, `aarch64_cortex-a53`. У коммита `13ae4c9` проверены сборка, SHA-256 трёх APK, фактическое содержимое, ABI демона и хостовые тесты. Аппаратные тесты нового кандидата и публичный подписанный фид ещё не завершены. Другие архитектуры присутствуют в матрице сборок, но это не означает подтверждённую совместимость.

[Тестовая ветка](https://github.com/PoTuStoronu222/roamd/tree/dev/standalone-roamd) · [Сборки QA](https://github.com/PoTuStoronu222/roamd/actions) · [Релизы](https://github.com/PoTuStoronu222/roamd/releases)

## Быстрый старт

**Пока не устанавливайте QA-кандидат на рабочий роутер.** Установщик форка заблокирован до проверки собственного подписанного фида. Старый установщик Ground-Zerro устанавливает оригинальный проект, а не этот форк.

Для проверки платформы без изменения настроек:

```sh
. /etc/openwrt_release
printf '%s %s\n' "$DISTRIB_RELEASE" "$DISTRIB_ARCH"
```

Сборка для разработчиков: `RELEASE=25.12.7 ./build.sh aarch64_cortex-a53` (официальный SDK, контроль SHA-256). Все установки и обновления должны использовать подписанные пакеты и корректный фид версии/архитектуры; отключение проверки подписи не требуется.

## Документация

[Руководство](docs/USER_GUIDE.md) · [Mesh](docs/MESH.md) · [Настройки](docs/CONFIGURATION.md) · [Сборка](docs/BUILD.md) · [QA](qa/README.md).

## Лицензия и авторство

[Apache-2.0](LICENSE), оригинальный автор [Ground-Zerro](https://github.com/Ground-Zerro). Изменения самостоятельного форка ведутся в этом репозитории.

---
<a id="en"></a>

# roamd — Wi-Fi roaming and Mesh for OpenWrt

[RU](#ru) | **EN**

Independent fork of [Ground-Zerro/roamd](https://github.com/Ground-Zerro/roamd), preserving its history and Apache-2.0 license. Freenetic is not required.

## Features

- 802.11k/v/r assisted roaming across 2.4 and 5 GHz and between access points, subject to client support.
- Mesh controller, Wi-Fi profile synchronization, clients and roaming log, wired or wireless transport.
- `roamd` (C daemon), `luci-app-roamd` (Network → Wi-Fi Roaming), `luci-i18n-roamd-ru` (Russian translation).

## Status

Candidate **1.3.1-r1**, OpenWrt **25.12.7**, `mediatek/filogic`, `aarch64_cortex-a53`. At commit `13ae4c9`, build, SHA-256 of three APKs, package contents, daemon ABI and host tests were checked. Hardware validation of this candidate and the published signed feed are pending. Other architectures exist in the build matrix; compatibility is not yet verified.

[Development branch](https://github.com/PoTuStoronu222/roamd/tree/dev/standalone-roamd) · [QA builds](https://github.com/PoTuStoronu222/roamd/actions) · [Releases](https://github.com/PoTuStoronu222/roamd/releases)

## Quick start

**Do not install the QA candidate on a production router.** The fork installer is gated until its signed feed has been verified. The original Ground-Zerro installer installs upstream, not this fork.

Read-only platform check:

```sh
. /etc/openwrt_release
printf '%s %s\n' "$DISTRIB_RELEASE" "$DISTRIB_ARCH"
```

Developer build: `RELEASE=25.12.7 ./build.sh aarch64_cortex-a53` (official SDK, SHA-256 checked). Install and upgrade only signed packages for the matching release and architecture; signature checks must remain enabled.

## Documentation

[User guide (RU)](docs/USER_GUIDE.md) · [Mesh](docs/MESH.md) · [Configuration](docs/CONFIGURATION.md) · [Build](docs/BUILD.md) · [QA](qa/README.md).

## License and attribution

[Apache-2.0](LICENSE), original author [Ground-Zerro](https://github.com/Ground-Zerro). This repository maintains the independent fork.
