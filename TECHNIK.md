# Technik und Stolperstellen

## Die Hardware

| | |
|---|---|
| Chip | Qualcomm IPQ5018, 64 Bit |
| Arbeitsspeicher | 512 MB |
| Flash | 128 MB SPI-NAND |
| WLAN | 2,4 GHz, zwei Antennen, im Chip eingebaut |
| LAN | ein Anschluss, 1 GBit/s |
| Bootloader | EVA von AVM, bei mir Version 1.12163 |

## Flash-Aufteilung

| Bereich | Start | Größe | Inhalt |
|---|---|---|---|
| `urlader` | `0x0` | `0x540000` | Bootloader und Kalibrierdaten, schreibgeschützt |
| `nand-tffs` | `0x540000` | `0x800000` | AVM-Einstellungen, schreibgeschützt |
| `fit0` | `0xd40000` | `0x800000` | Kernel 1 |
| `fit1` | `0x1540000` | `0x800000` | Kernel 2 |
| `ubi` | `0x1d40000` | `0x62c0000` | Dateisystem |

`sysupgrade` schreibt den Kernel in beide Plätze. Dann ist egal, welchen EVA gerade starten will.

## Laden über EVA

EVA ist nach dem Einschalten kurz per FTP erreichbar. Mit einem UDP-Paket an Port 5035 kann man ihm vorher eine Adresse geben, das macht `ram_laden.py`. Danach kommen die Befehle aus OpenWrts `eva_ramboot.py`:

```
SETENV memsize 0x…
SETENV kernel_args_tmp mtdram1=0x…,0x…
MEDIA SDRAM
STOR 0x… 0x…
```

Das Skript kennt nur `MEDIA SDRAM` und bricht ab, wenn die Box etwas anderes als HWRevision 271 meldet.

EVA sucht sich die passende Konfiguration im Image selbst aus, je nach Unterrevision `maple_HW271_config_0`, `_1` oder `_2`. Außerdem verändert EVA den Kopf des Gerätebaums so, dass der Kernel ihn nicht mehr annimmt. Der Patch von Leonard Anderweit repariert das beim Start.

## Was schiefging

### Kernel und Gerätebaum lagen übereinander

Der Kernel wird nach `0x41000000` entpackt. Mit eingebautem Dateisystem war mein Testimage entpackt so groß, dass es bis `0x430b0000` reichte. Der Gerätebaum sollte nach `0x43000000`, also mitten hinein. Das ist mir vor dem ersten Laden aufgefallen, mit der alten Adresse habe ich es deshalb nie probiert. Jetzt liegt er auf `0x44000000`.

An anderer Stelle liest man von einer 8-MiB-Grenze für Images im Arbeitsspeicher. Meins hatte 10,6 MB und lief. Die 8 MiB gelten für die beiden Kernel-Plätze im Flash.

### LAN blieb tot

Die Box startete, die Lampe leuchtete, am Kabel kam nichts. OpenWrt benennt den Anschluss beim Start nach dem `label` im Gerätebaum um, bei der 7510 also in `lan`. In `02_network` stand aber noch `eth0`, und das gab es dann nicht mehr.

### Die WLAN-Firmware stürzte ab

```
fatal error received: err_smem_ver.2.1: platform.c:738 Assertion 0 failed
```

Das passierte in Dauerschleife. Im Gerätebaum von FRITZ!OS stand dann der Unterschied: AVM legt die Board-Daten auf `0x4ba00000`. Im Patch stand `0x4c400000`, das kommt von der FRITZ!Box 4050 mit ihren zwei Funkmodulen.

Mit der richtigen Adresse startet die Firmware aus OpenWrt (`WLAN.HK.2.6.0.1-01300`) und das WLAN läuft.

### AVMs Firmware lief nur 13 Minuten

Ich hatte zuerst zwei Sachen auf einmal geändert: die Adresse und die Firmware, nämlich die aus FRITZ!OS (`WLAN.HK.2.12-01460`). Das sah gut aus, bis das WLAN nach gut 13 Minuten weg war. Die Box lief weiter und war am Kabel erreichbar, nur der Funk war tot:

```
watchdog received: err_smem_ver.2.1
cmnos_assert.c:246 PHY0 M3
```

Beim zweiten Mal hatte ich das Protokoll, wieder nach etwa derselben Zeit. Zurück auf die Firmware aus OpenWrt, und seitdem ist Ruhe. Warum die von AVM hier abbricht, weiß ich nicht. Für das WLAN braucht man von AVM also nur die Board-Daten.

Nach einem Absturz ließ sich der Treiber bei mir nicht neu laden (`wcss_reset failed`). Da half nur ein Neustart.

## So funktioniert die Weitergabe

Ein normaler WLAN-Client darf nur mit seiner eigenen MAC-Adresse senden, eine echte Netzwerkbrücke geht deshalb nicht. `relayd` umgeht das: Es beantwortet ARP-Anfragen für beide Seiten und reicht DHCP durch.

Das hat Folgen:

- Der Router sieht den Datenverkehr aller Geräte am Kabel unter der MAC-Adresse der 7510. Seine Geräteliste kann deshalb seltsam aussehen.
- Multicast reicht `relayd` nicht weiter. Automatische Geräteerkennung, zum Beispiel über mDNS, kann zwischen Kabel und WLAN also ausfallen.
- Eingerichtet ist nur IPv4.
