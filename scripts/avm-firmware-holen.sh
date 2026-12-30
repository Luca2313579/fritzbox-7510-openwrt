#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Läuft auf der 7510 im RAM-System, solange FRITZ!OS noch im Flash liegt.
# Kopiert AVMs WLAN-Firmware ins laufende System und nach /tmp/avm-wlan. Liest den Flash nur.
Q=lib/firmware/IPQ5018
Z=/lib/firmware/ath11k/IPQ5018/hw1.0

for name in ${1:-avm_filesys_1 avm_filesys_0}; do
	for v in /sys/class/ubi/ubi0_*; do
		[ "$(cat "$v/name" 2>/dev/null)" = "$name" ] || continue
		vol=$(basename "$v")
		mkdir -p /tmp/avm
		[ -e "/dev/ubiblock${vol#ubi}" ] || ubiblock --create "/dev/$vol"
		mount -t squashfs -o ro "/dev/ubiblock${vol#ubi}" /tmp/avm || continue
		if [ -f "/tmp/avm/$Q/q6_fw.mdt" ]; then
			mkdir -p /tmp/avm-wlan "$Z"
			cp /tmp/avm/$Q/q6_fw.* /tmp/avm/$Q/m3_fw.* "$Z/" &&
				cp /tmp/avm/$Q/q6_fw.* /tmp/avm/$Q/m3_fw.* /tmp/avm/$Q/bdwlan_HW271_1.b23 /tmp/avm-wlan/ &&
				ok=1
		fi
		umount /tmp/avm
		ubiblock --remove "/dev/$vol"
		[ -n "$ok" ] && { echo "Firmware aus $name kopiert."; exit 0; }
	done
done
echo "Keine AVM-Firmware gefunden. Liegt FRITZ!OS noch auf der Box?" >&2
exit 1
