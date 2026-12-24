<a id="ru"></a>

# roamd — бесшовный роуминг Wi-Fi для OpenWrt

**RU** | [EN](#en)

Клиент цепляется за дальнюю точку и не уходит на ближнюю, держит 2,4 ГГц рядом с
пустым 5 ГГц, а при переходе рвёт соединение на несколько секунд. `roamd` помогает решить эти проблемы на стандартном OpenWrt: без `usteer`, `dawn` и ручной настройки параметров роуминга.

Самостоятельный форк [Ground-Zerro/roamd](https://github.com/Ground-Zerro/roamd), не требующий Freenetic. В версии 1.4.3-r1 также адаптированы улучшения [teuchezh/roamd](https://github.com/teuchezh/roamd).

[![Release](https://img.shields.io/github/v/release/PoTuStoronu222/roamd)](https://github.com/PoTuStoronu222/roamd/releases/latest) [![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

## Что это

Два пакета:

* **`roamd`** — демон на C: band steering, 802.11v BSS Transition Management,
  синхронизация 802.11k Neighbor Report, автонастройка 802.11r.
* **`luci-app-roamd`** — страница настройки в LuCI (**Сеть → Роуминг Wi-Fi**),
  русский перевод — отдельным пакетом `luci-i18n-roamd-ru`.

## Что делает

| Механизм | Назначение |
|---|---|
| Band steering | Не отвечает клиенту в непредпочитаемом диапазоне, пока доступен предпочитаемый |
| 802.11v BTM | Просит подключённого клиента перейти в другой диапазон |
| 802.11k | Точки обмениваются Neighbor Report — клиент находит соседа без полного сканирования |
| 802.11k Beacon Request | Демон просит поддерживающего 802.11k клиента измерить другой доступный диапазон: решение по реальному RSSI |
| 802.11r | Быстрый переход без повторной аутентификации |
| Мастер настройки | Создаёт готовую сеть с роумингом по имени, шифрованию и паролю |
| 6 ГГц | Отдельный диапазон, измерения и правила привязки клиентов с поддержкой WPA3 |
| Учёт нагрузки | Использует фактический трафик и загрузку эфира вместо одной скорости PHY |
| Автонастройка | Опции 802.11k/v/r прописываются в `/etc/config/wireless` сами |

Пороги подобраны консервативно, чтобы снизить риск ухудшения связи и лишних переключений.
Фактический переход зависит от поддержки механизмов роуминга клиентом.

Кроме роуминга внутри одного роутера, `roamd` объединяет несколько устройств OpenWrt
в **Mesh Wi-Fi-систему** — вкладка **MESH** в LuCI: захват устройства из локальной
сети, раскатка профиля на узлы, общая таблица клиентов и журнал переходов. Узел
становится обычной точкой доступа в единой подсети — без своего DHCP и NAT, пакеты
на него контроллер ставит сам, под его ветку и архитектуру. Связь узлов — кабелем
или по скрытой беспроводной транспортной сети. Один бинарник совмещает обе роли. В разделе узлов доступны компактная панель и интерактивная карта Mesh с клиентами, типом связи и измеренной скоростью. Подбор порогов по журналу переходов показывает рекомендации до применения.

## Быстрый старт

Нужен OpenWrt ветки 23.05, 24.10 или 25.12. Для переключения между диапазонами нужны как минимум два радиоинтерфейса разных диапазонов; 6 ГГц поддерживается при наличии подходящего оборудования.
На роутере по SSH:

```sh
wget -O /tmp/roamd-install.sh https://raw.githubusercontent.com/PoTuStoronu222/roamd/main/install.sh && sh /tmp/roamd-install.sh
```

Скрипт определит ветку и архитектуру, подключит подписанный репозиторий этого форка и
установит пакеты штатным `opkg` или `apk`. Та же команда обновляет уже установленный roamd,
сохраняя штатный конфигурационный файл `/etc/config/roamd`. Удалять прежний пакет или заново
добавлять узлы Mesh не нужно. Перед обновлением сохраните резервную копию настроек:
возможен краткий перерыв Wi-Fi.

Служба добавляется в автозагрузку и автоматически настраивает 802.11k/v/r. Если сеть
с одинаковым SSID, паролем и совместимым шифрованием на используемых диапазонах уже настроена, мастер не нужен. Для 6 ГГц мастер использует WPA3-SAE с обязательной защитой управляющих кадров (PMF).
Иначе откройте **Сеть → Роуминг Wi-Fi** и нажмите **Создать сеть с роумингом…**.
Подробные требования, в том числе к hostapd/wpad, приведены в [руководстве](docs/USER_GUIDE.md).

## Версия и обновления

[**1.4.3-r1**](https://github.com/PoTuStoronu222/roamd/releases/tag/v1.4.3-r1) · [Что нового](CHANGELOG.md)

| OpenWrt | Формат | Архитектур |
|---|---|---:|
| 23.05 | IPK | 31 |
| 24.10 | IPK | 34 |
| 25.12 | APK | 33 |

Пакеты для контроллера и узлов поступают из подписанных фидов
`https://potustoronu222.github.io/roamd/feed-<ветка>-<архитектура>`.
Автообновление включается в настройках Mesh (по умолчанию выключено, интервал — один день).
Установщик скачивайте из `main`.

Доступно 98 наборов (294 пакета). SNAPSHOT не поддерживается.

## Документация

Подробная документация — [docs/README.md](docs/README.md).

[Руководство](docs/USER_GUIDE.md) · [Mesh](docs/MESH.md) · [Настройки](docs/CONFIGURATION.md) · [Сборка](docs/BUILD.md).

## Лицензия

Apache-2.0, см. [LICENSE](LICENSE). Оригинальный автор — [Ground-Zerro](https://github.com/Ground-Zerro).

---

<a id="en"></a>

# roamd — seamless Wi-Fi roaming for OpenWrt

[RU](#ru) | **EN**

A client clings to a distant access point instead of moving to the near one, stays on
2.4 GHz next to an idle 5 GHz band, and drops the link for several seconds when it finally
switches. `roamd` helps address these problems on stock OpenWrt, without `usteer`, `dawn` or manually tuning roaming parameters.

Independent fork of [Ground-Zerro/roamd](https://github.com/Ground-Zerro/roamd), with no Freenetic dependency. Version 1.4.3-r1 also adapts improvements from [teuchezh/roamd](https://github.com/teuchezh/roamd).

[![Release](https://img.shields.io/github/v/release/PoTuStoronu222/roamd)](https://github.com/PoTuStoronu222/roamd/releases/latest) [![License](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

## What it is

Two packages:

* **`roamd`** — a daemon written in C: band steering, 802.11v BSS Transition Management,
  802.11k Neighbor Report synchronisation, automatic 802.11r setup.
* **`luci-app-roamd`** — the settings page in LuCI (**Network → Wi-Fi Roaming**);
  the Russian translation ships separately as `luci-i18n-roamd-ru`.

## What it does

| Mechanism | Purpose |
|---|---|
| Band steering | Does not answer a client on the non-preferred band while the preferred one is available |
| 802.11v BTM | Asks a connected client to move to the other band |
| 802.11k | Access points exchange Neighbor Reports — a client finds its neighbour without a full scan |
| 802.11k Beacon Request | The daemon asks an 802.11k-capable client to measure another available band: the decision is made on real RSSI |
| 802.11r | Fast transition without a full reauthentication |
| Setup wizard | Creates a ready roaming network from a name, an encryption type and a password |
| 6 GHz | Separate radio band, measurements and client restrictions with WPA3 support |
| Load-aware steering | Uses measured traffic and airtime instead of PHY rate alone |
| Automatic configuration | The 802.11k/v/r options are written into `/etc/config/wireless` for you |

Thresholds are deliberately conservative to reduce unnecessary transitions and the risk of a weaker link.
Actual roaming depends on client support.

Beyond roaming inside a single router, `roamd` joins several OpenWrt devices into a
**Mesh Wi-Fi system** — the **MESH** tab in LuCI: capturing a device from the local network,
rolling the profile out to the nodes, a shared client table and a transition log. A node
becomes a standard access point in one common subnet — with no DHCP or NAT of its own; the
controller installs the packages on it itself, matching the node's branch and architecture.
Nodes are linked by cable or over a hidden wireless backhaul. One binary covers both roles. The Nodes page offers a dashboard and an interactive map with clients, links and measured traffic. Threshold recommendations are calculated from logged transitions and shown before application.

## Quick start

You need OpenWrt 23.05, 24.10 or 25.12. Steering between bands requires at least two radios on different bands; 6 GHz requires suitable hardware. On the router via SSH:

```sh
wget -O /tmp/roamd-install.sh https://raw.githubusercontent.com/PoTuStoronu222/roamd/main/install.sh && sh /tmp/roamd-install.sh
```

The script detects the branch and architecture, configures this fork's signed repository and
installs packages using the system's own `opkg` or `apk`. Running the same command upgrades
existing roamd packages while preserving the standard `/etc/config/roamd` configuration file.
Do not uninstall the existing package or re-enroll Mesh nodes just to upgrade.
Back up settings before updating; Wi-Fi may briefly be interrupted.

The service is added to autostart and automatically configures 802.11k/v/r. If the active bands
already share the same SSID, password and compatible encryption, the setup wizard is unnecessary. For 6 GHz the wizard uses WPA3-SAE with mandatory protected management frames (PMF).
Otherwise, open **Network → Wi-Fi Roaming** and choose **Create a roaming network…**.
See the [user guide (RU)](docs/USER_GUIDE.md) for requirements, including hostapd/wpad.

## Version and updates

[**1.4.3-r1**](https://github.com/PoTuStoronu222/roamd/releases/tag/v1.4.3-r1) · [Changelog](CHANGELOG.md)

| OpenWrt | Format | Architectures |
|---|---|---:|
| 23.05 | IPK | 31 |
| 24.10 | IPK | 34 |
| 25.12 | APK | 33 |

Controller and node packages are distributed through signed feeds at
`https://potustoronu222.github.io/roamd/feed-<branch>-<architecture>`.
Automatic updates can be enabled in Mesh settings (disabled by default; default interval: one day).
Download the installer from `main`.

98 package sets (294 packages) are available. SNAPSHOT is not supported.

## Documentation

Full documentation (in Russian) — [docs/README.md](docs/README.md).

[User guide](docs/USER_GUIDE.md) · [Mesh](docs/MESH.md) · [Configuration](docs/CONFIGURATION.md) · [Build](docs/BUILD.md).

## License

Apache-2.0, see [LICENSE](LICENSE). Original author — [Ground-Zerro](https://github.com/Ground-Zerro).
