#!/bin/sh
# shellcheck shell=dash

REPO="PoTuStoronu222/roamd"
RAW="https://raw.githubusercontent.com/$REPO/main"
FEED_BASE="https://potustoronu222.github.io/roamd"
FEED_NAME="roamd"
# Set to 1 only after the independently signed fork feeds are verified.
FORK_RELEASE_READY=1
PACKAGES="roamd luci-app-roamd"
PACKAGES_RU="luci-i18n-roamd-ru"

PKG_IS_APK=0
command -v apk >/dev/null 2>&1 && PKG_IS_APK=1

msg() {
	printf '\033[32;1m%s\033[0m\n' "$1"
}

err() {
	printf '\033[31;1m%s\033[0m\n' "$1" >&2
}

fetch() {
	wget -q -O "$2" "$1" || return 1
	[ -s "$2" ]
}

check_system() {
	[ -f /etc/openwrt_release ] || { err "Это не OpenWrt"; exit 1; }

	. /etc/openwrt_release

	BRANCH=$(printf '%s' "$DISTRIB_RELEASE" | sed -n 's/^\([0-9][0-9]*\.[0-9][0-9]*\).*/\1/p')
	ARCH="$DISTRIB_ARCH"

	case "$BRANCH" in
		23.05|24.10|25.12) ;;
		*)
			err "OpenWrt $DISTRIB_RELEASE не поддерживается (нужна ветка 23.05, 24.10 или 25.12)"
			exit 1
			;;
	esac

	case "$ARCH" in ''|*[!a-zA-Z0-9_-]*) err "Некорректная архитектура"; exit 1 ;; esac
	[ -n "$ARCH" ] || { err "Не удалось определить архитектуру устройства"; exit 1; }

	case "$BRANCH:$PKG_IS_APK" in 23.05:0|24.10:0|25.12:1) ;; *) err "Несовместимый пакетный менеджер"; exit 1 ;; esac

	msg "Устройство: $(cat /tmp/sysinfo/model 2>/dev/null || echo '?')"
	msg "OpenWrt $DISTRIB_RELEASE, архитектура $ARCH"

	space=$(df /overlay 2>/dev/null | awk 'NR==2 { print $4 }')
	[ -n "$space" ] && [ "$space" -lt 2048 ] && {
		err "Мало места во флеш-памяти: $((space / 1024)) МБ, нужно не меньше 2 МБ"
		exit 1
	}

	nslookup downloads.openwrt.org >/dev/null 2>&1 || {
		err "DNS не работает — установка невозможна"
		exit 1
	}
}

feed_url() {
	echo "$FEED_BASE/feed-$BRANCH-$ARCH"
}

# Verify the selected fork feed before changing persistent package-manager settings.
prepare_feed() {
	STAGE=$(mktemp -d /tmp/roamd-feed.XXXXXX) || return 1
	if [ "$PKG_IS_APK" -eq 1 ]; then
		STAGED_KEY="$STAGE/roamd-potustoronu.rsa.pub"
		fetch "$RAW/keys/roamd-apk.rsa.pub" "$STAGED_KEY" &&
			printf '%s  %s\n' 'b018c027be655cbac1ccfdc78451a8470a2c9b92e9d1477fbdd881abc1df5cdc' "$STAGED_KEY" | sha256sum -c - &&
			fetch "$(feed_url)/packages.adb" "$STAGE/packages.adb" &&
			apk --keys-dir "$STAGE" verify "$STAGE/packages.adb"
	else
		STAGED_KEY="$STAGE/roamd-usign.pub"
		command -v usign >/dev/null 2>&1 &&
			fetch "$RAW/keys/roamd-usign.pub" "$STAGED_KEY" &&
			printf '%s  %s\n' '4f9aefda51a9a8096b76be98498ccda1cedf0abf7c9cfabae695b29e273abb90' "$STAGED_KEY" | sha256sum -c - &&
			fetch "$(feed_url)/Packages" "$STAGE/Packages" &&
			fetch "$(feed_url)/Packages.sig" "$STAGE/Packages.sig" &&
			usign -V -m "$STAGE/Packages" -p "$STAGED_KEY" -x "$STAGE/Packages.sig"
	fi
}

install_checked_key() {
	key="$1"
	mkdir -p "$(dirname "$key")" || return 1
	if [ -e "$key" ]; then
		cmp -s "$key" "$STAGED_KEY" || {
			err "Существующий ключ форка отличается; автоматическая замена запрещена"
			return 1
		}
		return 0
	fi
	chmod 644 "$STAGED_KEY" && mv "$STAGED_KEY" "$key"
}

install_key_opkg() {
	[ "$(usign -F -p "$STAGED_KEY" 2>/dev/null)" = 'a55b31901b97722a' ] || return 1
	install_checked_key '/etc/opkg/keys/a55b31901b97722a' && msg "Ключ подписи установлен"
}

install_key_apk() {
	install_checked_key /etc/apk/keys/roamd-potustoronu.rsa.pub && msg "Ключ подписи установлен"
}

add_feed_opkg() {
	conf=/etc/opkg/customfeeds.conf
	line="src/gz $FEED_NAME $(feed_url)"

	touch "$conf"

	if grep -q "^src/gz[[:space:]]\+$FEED_NAME[[:space:]]" "$conf"; then
		if grep -qxF "$line" "$conf"; then
			msg "Репозиторий уже подключён"
			return 0
		fi

		sed -i "\#^src/gz[[:space:]]\+$FEED_NAME[[:space:]]#d" "$conf"
		msg "Адрес репозитория обновлён"
	fi

	echo "$line" >> "$conf"
	msg "Репозиторий подключён: $(feed_url)"
}

add_feed_apk() {
	conf=/etc/apk/repositories.d/roamd.list
	line="$(feed_url)/packages.adb"

	mkdir -p /etc/apk/repositories.d

	if [ -f "$conf" ] && grep -qxF "$line" "$conf"; then
		msg "Репозиторий уже подключён"
		return 0
	fi

	echo "$line" > "$conf"
	msg "Репозиторий подключён: $line"
}

pkg_update() {
	if [ "$PKG_IS_APK" -eq 1 ]; then
		apk update
	else
		opkg update
	fi
}

pkg_installed() {
	if [ "$PKG_IS_APK" -eq 1 ]; then
		apk list --installed 2>/dev/null | grep -q "^$1-[0-9]"
	else
		opkg list-installed 2>/dev/null | grep -q "^$1 "
	fi
}

pkg_version() {
	if [ "$PKG_IS_APK" -eq 1 ]; then
		apk list --installed 2>/dev/null | sed -n "s/^$1-\\([0-9][^ ]*\\) .*/\\1/p" | head -1
	else
		opkg list-installed 2>/dev/null | sed -n "s/^$1 - \\(.*\\)$/\\1/p" | head -1
	fi
}

pkg_apply() {
	if [ "$PKG_IS_APK" -eq 1 ]; then
		pkg_installed roamd || { apk add "$@"; return; }
		apk add "$@" && apk upgrade "$@"
		return
	fi

	for p in "$@"; do
		if pkg_installed "$p"; then
			opkg upgrade "$p" || return 1
		else
			opkg install "$p" || return 1
		fi
	done
}

check_conflicts() {
	for p in usteer dawn; do
		pkg_installed "$p" || continue
		err "На устройстве установлен $p — он тоже управляет роумингом, и вместе с roamd они будут мешать друг другу. Удалите $p и повторите установку."
		exit 1
	done
}

ask_ru() {
	pkg_installed "$PACKAGES_RU" && return 0
	[ -c /dev/tty ] || return 0

	printf '\033[32;1m%s\033[0m' "Установить русский язык интерфейса? [Y/n] "
	read -r answer < /dev/tty

	case "$answer" in
		n|N|no|No) return 1 ;;
		*) return 0 ;;
	esac
}

main() {
	check_conflicts
	check_system

	if [ "${1-}" = "--check" ]; then
		msg "Ветка: $BRANCH, архитектура: $ARCH"
		msg "Репозиторий: $(feed_url)"
		msg "Пакетный менеджер: $([ "$PKG_IS_APK" -eq 1 ] && echo apk || echo opkg)"
	fi

	if [ "$FORK_RELEASE_READY" -ne 1 ]; then
		err "Форк пока не опубликован: установку и обновление не выполняем"
		exit 1
	fi

	STAGE=
	trap '[ -z "$STAGE" ] || rm -rf "$STAGE"' EXIT
	prepare_feed || { err "Нет проверенного подписанного фида для этой ветки и архитектуры"; exit 1; }
	if [ "${1-}" = "--check" ]; then
		msg "Подписанный индекс проверен; настройки не изменены"
		exit 0
	fi

	if [ "$PKG_IS_APK" -eq 1 ]; then
		install_key_apk && add_feed_apk || exit 1
	else
		install_key_opkg && add_feed_opkg || exit 1
	fi

	pkg_update || { err "Не удалось обновить список пакетов"; exit 1; }

	had=$(pkg_version roamd)

	if [ -n "$had" ]; then
		msg "roamd уже установлен ($had) — проверяем обновление"
	else
		msg "Устанавливаем roamd"
	fi

	ask_ru && PACKAGES="$PACKAGES $PACKAGES_RU"

	# shellcheck disable=SC2086
	pkg_apply $PACKAGES || { err "Установка не удалась"; exit 1; }

	now=$(pkg_version roamd)

	[ -n "$now" ] || { err "Пакет roamd не установлен"; exit 1; }
	/etc/init.d/roamd enable >/dev/null 2>&1 && /etc/init.d/roamd restart >/dev/null 2>&1 || { err "Пакеты установлены, но запуск roamd не удался"; exit 1; }

	if [ -z "$had" ]; then
		msg "Установлен roamd $now. Откройте LuCI → Сеть → Роуминг Wi-Fi"
	elif [ "$had" = "$now" ]; then
		msg "Уже установлена последняя версия $now, обновлять нечего"
	else
		msg "Обновлено: $had → $now. Откройте LuCI → Сеть → Роуминг Wi-Fi"
	fi
	msg "Обновления: повторный запуск этого скрипта или $([ "$PKG_IS_APK" -eq 1 ] && echo 'apk update && apk upgrade roamd luci-app-roamd' || echo 'opkg update && opkg upgrade roamd luci-app-roamd')"
}

main "$@"
