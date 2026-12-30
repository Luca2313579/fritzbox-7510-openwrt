# OpenWrt auf der FRITZ!Box 7510

Damit wird aus einer FRITZ!Box 7510 ein WLAN-Empfänger: Sie hängt sich per WLAN an deinen Router und gibt dessen Netz am LAN-Anschluss weiter. Alles bleibt im selben Netz, die Geräte am Kabel bekommen ihre Adressen also ganz normal vom Hauptrouter.

Ich brauchte das, weil bei mir ein Switch mit zwei Servern an einer Stelle steht, zu der kein Kabel führt. FRITZ!OS kann das auf der 7510 nicht, und offiziell unterstützt OpenWrt die Box (Stand Ende Dezember 2026) auch nicht.

*English: Unofficial OpenWrt port for the AVM FRITZ!Box 7510 (HW 271, IPQ5018), used as a Wi-Fi client bridge. Boots from flash, LAN and 2.4 GHz Wi-Fi work, DSL and telephony don't. Docs are in German, the patch and scripts should be readable anyway.*

## Was geht und was nicht

Ausprobiert auf einer einzigen Box: HW 271, Unterrevision 2, vorher FRITZ!OS 8.26.

| | |
|---|---|
| Start aus dem Arbeitsspeicher und aus dem Flash | geht |
| LAN-Anschluss | geht |
| WLAN 2,4 GHz als Empfänger | geht, bei mir mit 144 MBit/s Verbindungsrate |
| Netz am LAN weitergeben (relayd) | geht |
| Eigenes WLAN aufspannen | nicht getestet |
| USB, Tasten | nicht getestet |
| DSL, Telefon, DECT | geht nicht |

Ein einzelner Download durch die Box lief mit rund 7,5 MBit/s. Ob da die Box, das Internet oder der Server gebremst hat, habe ich nicht verglichen.

## Vorher lesen

- Das Ganze ist frisch (30.12.2026). In der ersten Fassung ist das WLAN nach gut 13 Minuten abgestürzt, siehe [TECHNIK.md](TECHNIK.md). Die jetzige lief eine Nacht lang knapp vier Stunden am Stück ohne Aussetzer, mit einem großen Download alle 15 Minuten. Wie es nach Tagen oder Wochen aussieht, weiß ich noch nicht.
- **FRITZ!OS wird bei der festen Installation überschrieben**, die Einstellungen der 7510 sind danach weg. Der Bootloader bleibt, wie er ist.
- Zurück soll es mit dem [Recovery-Programm von AVM](https://download.avm.de/fritzbox/fritzbox-7510/deutschland/recover/) gehen. Ich habe es heruntergeladen, aber noch nie gebraucht und deshalb auch nicht getestet.
- Nur für die 7510. Eine 7530 oder 7520 hat einen anderen Chip.
- Du machst das auf eigene Gefahr. Wenn du die Box noch für DSL oder Telefon brauchst, lass es.

Man kann alles erst im Arbeitsspeicher testen. Solange du nichts installierst, reicht Stecker raus und wieder rein, und FRITZ!OS ist zurück.

## Los geht's

1. [ANLEITUNG.md](ANLEITUNG.md): bauen, testen, installieren, zurück zu FRITZ!OS
2. [TECHNIK.md](TECHNIK.md): Flash-Aufteilung, die Fehler unterwegs und warum das WLAN erst nicht wollte

## Warum hier kein fertiges Image liegt

Das WLAN braucht die Board-Daten aus FRITZ!OS, also die Einstellungen für genau diese Hardware. Die gehören AVM bzw. Qualcomm, deshalb lade ich sie nicht hoch. Auf deiner Box sind sie sowieso drauf, und `scripts/board-daten-holen.sh` kopiert sie von dort.

## Dateien

| Datei | Wofür |
|---|---|
| `patches/fritzbox-7510.patch` | Unterstützung für die 7510, passt auf OpenWrt `main` vom 29.12.2026 (`218fac3`) |
| `scripts/ram_laden.py` | lädt ein Image über das LAN-Kabel in den Arbeitsspeicher |
| `scripts/board-daten-holen.sh` | kopiert die Board-Daten aus FRITZ!OS (läuft auf der Box) |
| `scripts/board2_bauen.py` | wandelt AVMs Board-Daten in das Format um, das der Treiber erwartet |
| `scripts/repeater-einrichten.sh` | richtet WLAN-Empfang und Weitergabe ein (läuft auf der Box) |
| `scripts/funkwaechter.sh` | startet die Box neu, wenn das WLAN hängen bleibt, und hebt das Protokoll auf |

## Dank und Lizenz

Der Patch baut auf dem [Versuch von linusdd](https://github.com/linusdd/openwrt-test) auf, die Korrektur für den Bootloader stammt laut Patch von Leonard Anderweit, und die OpenWrt-Unterstützung der FRITZ!Box 4050 war die Vorlage für fast alles.

Lizenz: GPL-2.0 wie OpenWrt, siehe [LICENSE](LICENSE). Mit AVM bzw. FRITZ! hat das Projekt nichts zu tun.
