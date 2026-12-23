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

Кандидат **1.3.2-r1**. Предыдущий 1.3.1-r1 успешно собран и проверен для OpenWrt 25.12.7 / aarch64_cortex-a53. Новый кандидат проверяется по матрице 23.05 (IPK), 24.10 (IPK), 25.12 (APK). SNAPSHOT и неподтверждённые платформы пока не поддерживаются. Аппаратные тесты и публичный фид ещё не завершены.

[Тестовая ветка](https://github.com/PoTuStoronu222/roamd/tree/dev/standalone-roamd) · [Сборки QA](https://github.com/PoTuStoronu222/roamd/actions) · [Релизы](https://github.com/PoTuStoronu222/roamd/releases)

## Быстрый старт

**Пока не устанавливайте QA-кандидат на рабочий роутер.** Установщик форка заблокирован до проверки собственного подписанного фида.

После публикации одна и та же команда подходит для новой установки и обновления ранее установленного roamd (не удаляйте старый пакет и не сбрасывайте Mesh):

```sh
wget -O /tmp/roamd-install.sh https://raw.githubusercontent.com/PoTuStoronu222/roamd/main/install.sh && sh /tmp/roamd-install.sh
```

Команда сохраняет штатный конфигурационный файл `/etc/config/roamd` при обновлении. Перед обновлением рабочего роутера сохраните резервную копию настроек; служба роуминга перезапускается, возможен краткий перерыв Wi-Fi.

Для проверки платформы без изменения настроек:

```sh
. /etc/openwrt_release
printf '%s %s\n' "$DISTRIB_RELEASE" "$DISTRIB_ARCH"
```

Сборка для разработчиков: `RELEASE=25.12.7 ./build.sh aarch64_cortex-a53` (официальный SDK, контроль SHA-256). Все установки и обновления должны использовать подписанные пакеты и корректный фид версии/архитектуры; отключение проверки подписи не требуется.

## Откуда берутся пакеты и обновления

Установщик выбирает ветку OpenWrt и архитектуру из системы. Источник: `https://potustoronu222.github.io/roamd/feed-<ветка>-<архитектура>`. Демон получает пакеты для контроллера и узлов оттуда же, проверяя подписанный список и SHA-256 каждого файла. Автообновление включается в настройках Mesh (по умолчанию отключено); интервал по умолчанию — один день.

## Документация

[Изменения 1.3.2-r1](CHANGELOG.md) · [Релизы](https://github.com/PoTuStoronu222/roamd/releases)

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

Candidate **1.3.2-r1**. The previous 1.3.1-r1 candidate passed build and signature checks for OpenWrt 25.12.7 / aarch64_cortex-a53. The new candidate is being tested across 23.05 (IPK), 24.10 (IPK), and 25.12 (APK). SNAPSHOT and unverified platforms are not supported. Hardware tests and public feed publication remain pending.

[Development branch](https://github.com/PoTuStoronu222/roamd/tree/dev/standalone-roamd) · [QA builds](https://github.com/PoTuStoronu222/roamd/actions) · [Releases](https://github.com/PoTuStoronu222/roamd/releases)

## Quick start

**Do not install the QA candidate on a production router.** The fork installer is gated until its signed feed has been verified.

Once published, use the same command for a new installation or an upgrade (do not uninstall the existing roamd package or reset Mesh):

```sh
wget -O /tmp/roamd-install.sh https://raw.githubusercontent.com/PoTuStoronu222/roamd/main/install.sh && sh /tmp/roamd-install.sh
```

The standard package upgrade preserves `/etc/config/roamd`. Back up settings before upgrading a production router; the roaming service restarts and Wi-Fi may briefly be interrupted.

Read-only platform check:

```sh
. /etc/openwrt_release
printf '%s %s\n' "$DISTRIB_RELEASE" "$DISTRIB_ARCH"
```

Developer build: `RELEASE=25.12.7 ./build.sh aarch64_cortex-a53` (official SDK, SHA-256 checked). Install and upgrade only signed packages for the matching release and architecture; signature checks must remain enabled.

## Package and update source

The installer selects the OpenWrt branch and package architecture. Feed: `https://potustoronu222.github.io/roamd/feed-<branch>-<architecture>`. The controller retrieves its own and node packages from the same feed, verifying the signed manifest and each complete file SHA-256. Enable automatic updates in Mesh settings (disabled by default; default interval: one day).

## Documentation

[1.3.2-r1 changelog](CHANGELOG.md) · [Releases](https://github.com/PoTuStoronu222/roamd/releases)

[User guide (RU)](docs/USER_GUIDE.md) · [Mesh](docs/MESH.md) · [Configuration](docs/CONFIGURATION.md) · [Build](docs/BUILD.md) · [QA](qa/README.md).

## License and attribution

[Apache-2.0](LICENSE), original author [Ground-Zerro](https://github.com/Ground-Zerro). This repository maintains the independent fork.
