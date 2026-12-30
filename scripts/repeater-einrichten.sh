#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Läuft auf der 7510: verbindet sie per WLAN mit dem Router und gibt dessen Netz am LAN-Port weiter.
#
# Aufruf: sh repeater-einrichten.sh "WLAN-NAME" 192.168.178.2 192.168.178.1
#         (Name des 2,4-GHz-WLANs, freie feste Adresse für die 7510, Adresse des Routers)
[ $# -eq 3 ] || { sed -n '3,6p' "$0"; exit 1; }
SSID=$1 IP=$2 ROUTER=$3

printf 'WLAN-Kennwort: '
stty -echo 2>/dev/null
IFS= read -r KEY
stty echo 2>/dev/null
echo
[ ${#KEY} -ge 8 ] || { echo "Das Kennwort muss mindestens 8 Zeichen haben." >&2; exit 1; }

uci -q delete wireless.default_radio0
uci -q delete network.repeater_bridge
uci batch <<U
set wireless.radio0.country='DE'
set wireless.radio0.channel='auto'
set wireless.radio0.disabled='0'
set wireless.wwan=wifi-iface
set wireless.wwan.device='radio0'
set wireless.wwan.mode='sta'
set wireless.wwan.network='wwan'
set wireless.wwan.encryption='psk2'
set network.wwan=interface
set network.wwan.proto='static'
set network.wwan.ipaddr='$IP'
set network.wwan.netmask='255.255.255.0'
set network.wwan.gateway='$ROUTER'
set network.wwan.dns='$ROUTER'
set network.repeater_bridge=interface
set network.repeater_bridge.proto='relay'
add_list network.repeater_bridge.network='lan'
add_list network.repeater_bridge.network='wwan'
set dhcp.lan.ignore='1'
set dhcp.lan.dhcpv4='disabled'
set dhcp.lan.dhcpv6='disabled'
set dhcp.lan.ra='disabled'
U
uci set wireless.wwan.ssid="$SSID"
uci set wireless.wwan.key="$KEY"
unset KEY

# wwan in dieselbe Firewall-Zone wie das LAN
Z=$(uci show firewall | sed -n "s/^firewall\.\(@zone\[[0-9]*\]\)\.name='lan'$/\1/p")
uci -q del_list "firewall.$Z.network=wwan"
uci add_list "firewall.$Z.network=wwan"
uci set "firewall.$Z.forward=ACCEPT"
uci commit

/etc/init.d/relayd enable
/etc/init.d/firewall restart 2>/dev/null
/etc/init.d/dnsmasq restart
/etc/init.d/odhcpd restart
/etc/init.d/network reload
wifi reload
echo "Fertig. Verbindung prüfen: iw dev phy0-sta0 link; ping -c 3 $ROUTER"
