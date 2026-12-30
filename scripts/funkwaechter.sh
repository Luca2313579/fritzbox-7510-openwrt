#!/bin/sh
# Funkwächter für die 7510: prüft alle 5 s den Router. Bleibt er weg: Protokoll auf den Flash sichern,
# WLAN neu starten (nach ca. 30 s), sonst Box neu starten (nach ca. 100 s, mit Bremse gegen Dauerneustarts).
# Einrichten: nach /usr/sbin/funkwaechter kopieren, dann "sh /usr/sbin/funkwaechter einrichten"
# SPDX-License-Identifier: GPL-2.0-only
if [ "$1" = einrichten ]; then
	chmod +x /usr/sbin/funkwaechter
	cat > /etc/init.d/funkwaechter <<'I'
#!/bin/sh /etc/rc.common
START=99
USE_PROCD=1
start_service() {
	procd_open_instance
	procd_set_param command /usr/sbin/funkwaechter
	procd_set_param respawn 3600 5 0
	procd_close_instance
}
I
	chmod +x /etc/init.d/funkwaechter
	for f in /usr/sbin/funkwaechter /etc/init.d/funkwaechter /etc/funkwaechter/; do
		grep -qx "$f" /etc/sysupgrade.conf || echo "$f" >> /etc/sysupgrade.conf
	done
	/etc/init.d/funkwaechter enable
	/etc/init.d/funkwaechter restart
	exit
fi

D=/etc/funkwaechter; mkdir -p $D
ZIEL=$(uci -q get network.wwan.gateway); ZIEL=${ZIEL:-192.168.178.1}
weg=0; gut=0
zahl() { cat $D/$1 2>/dev/null || echo 0; }
sichern() {
	n=$(( ($(zahl nummer) + 1) % 8 )); echo $n > $D/nummer
	{ echo "== $1 | $(date) | uptime $(cut -d. -f1 /proc/uptime)s"; iw dev phy0-sta0 link; iw dev phy0-sta0 station dump
	  ip -s link show phy0-sta0; cat /proc/net/arp /proc/loadavg /proc/meminfo | head -40
	  echo "== dmesg"; dmesg | tail -120; echo "== logread"; logread | grep -v dropbear | tail -120; } > $D/ausfall-$n.log 2>&1
	sync
}
logger -t funkwaechter "gestartet, Ziel $ZIEL"
while :; do
	# WLAN-Firmware abgestürzt: der Treiber erholt sich davon nicht, also sofort sichern und neu starten
	if [ "$(cut -d. -f1 /proc/uptime)" -ge 150 ] && dmesg | grep -q "crash detected in q6wcss"; then
		sleep 6
		if ! ping -c 2 -W 2 $ZIEL >/dev/null 2>&1; then
			sichern "WLAN-Firmware abgestürzt"; echo "$(date) WLAN-Firmware abgestürzt, Box neu gestartet" >> $D/verlauf
			sync; reboot; sleep 60; echo b > /proc/sysrq-trigger
		fi
	fi
	if ping -c 1 -W 3 $ZIEL >/dev/null 2>&1; then
		[ $weg -ge 4 ] && { logger -t funkwaechter "Router wieder da nach $weg Fehlversuchen"; echo "$(date) wieder da nach $weg Fehlversuchen" >> $D/verlauf; }
		weg=0; gut=$((gut + 1)); [ $gut -eq 60 ] && [ "$(zahl neustarts)" != 0 ] && echo 0 > $D/neustarts
	else
		weg=$((weg + 1)); gut=0
		if [ $weg -eq 4 ]; then
			sichern "Router weg"; echo "$(date) Router weg, WLAN neu gestartet" >> $D/verlauf
			logger -t funkwaechter "Router weg, starte WLAN neu"; wifi down; sleep 2; wifi up
		elif [ $weg -ge 13 ]; then
			r=$(zahl neustarts); up=$(cut -d. -f1 /proc/uptime)
			[ $r -ge 3 ] && warte=1800 || warte=150
			if [ $up -ge $warte ]; then
				echo $((r + 1)) > $D/neustarts; sichern "Neustart, WLAN kam nicht zurueck"
				echo "$(date) Box neu gestartet" >> $D/verlauf; sync; reboot; sleep 60; echo b > /proc/sysrq-trigger
			fi
		fi
	fi
	sleep 5
done
