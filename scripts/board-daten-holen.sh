#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Läuft auf der 7510 im RAM-System, solange FRITZ!OS noch im Flash liegt.
# Kopiert die Board-Daten für das WLAN nach /tmp. Liest den Flash nur.
DATEI=lib/firmware/IPQ5018/bdwlan_HW271_1.b23

for name in avm_filesys_1 avm_filesys_0; do
	for v in /sys/class/ubi/ubi0_*; do
		[ "$(cat "$v/name" 2>/dev/null)" = "$name" ] || continue
		vol=$(basename "$v")
		mkdir -p /tmp/avm
		[ -e "/dev/ubiblock${vol#ubi}" ] || ubiblock --create "/dev/$vol"
		mount -t squashfs -o ro "/dev/ubiblock${vol#ubi}" /tmp/avm || continue
		[ -f "/tmp/avm/$DATEI" ] && cp "/tmp/avm/$DATEI" /tmp/ && ok=1
		umount /tmp/avm
		ubiblock --remove "/dev/$vol"
		[ -n "$ok" ] && { echo "Board-Daten aus $name nach /tmp kopiert."; exit 0; }
	done
done
echo "Keine Board-Daten gefunden. Liegt FRITZ!OS noch auf der Box?" >&2
exit 1
