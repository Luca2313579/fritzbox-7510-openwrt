# Anleitung

Du brauchst:

- eine FRITZ!Box 7510 und ein LAN-Kabel
- einen Linux-Rechner oder eine VM zum Bauen, mit ordentlich Plattenplatz
- einen Windows-PC mit Python und LAN-Anschluss zum Laden (nur dort habe ich `ram_laden.py` getestet)
- das WLAN-Kennwort deines Routers

> Zur Ehrlichkeit: Ich habe die Fehler beim Testen direkt in meinen schon gebauten Images korrigiert. Der Patch hier enthält dieselben Korrekturen (dazu eine Speicheradresse, die ich nur im Testimage geändert hatte), aber komplett neu gebaut habe ich damit noch nicht. Auch die Skripte sind aufgeräumte Fassungen von dem, was auf meiner Box lief. Wenn etwas klemmt, mach bitte ein Issue auf. Teste auf jeden Fall erst im Arbeitsspeicher.

## 1. Erstes Image bauen

Beim ersten Mal fehlen noch die Board-Daten von AVM. Eine leere Datei hält so lange den Platz frei.

```bash
git clone https://github.com/openwrt/openwrt.git
cd openwrt
git checkout 218fac3ebf7d68c9277de724252215edafa3085f
git apply /pfad/zu/fritzbox-7510-openwrt/patches/fritzbox-7510.patch
chmod +x scripts/fit-avm-7510.sh

mkdir -p package/firmware/ipq-wifi/files
touch package/firmware/ipq-wifi/files/board-avm_fritzbox-7510.ipq5018

./scripts/feeds update -a && ./scripts/feeds install -a

cat > .config <<EOF
CONFIG_TARGET_qualcommax=y
CONFIG_TARGET_qualcommax_ipq50xx=y
CONFIG_TARGET_qualcommax_ipq50xx_DEVICE_avm_fritzbox-7510=y
CONFIG_TARGET_ROOTFS_INITRAMFS=y
EOF
make defconfig
make -j$(nproc)
```

In `bin/targets/qualcommax/ipq50xx/` liegen danach zwei Dateien:

- `…-initramfs-uImage.itb` ist zum Testen im Arbeitsspeicher
- `…-squashfs-sysupgrade.bin` ist für die feste Installation

## 2. In den Arbeitsspeicher laden

LAN-Kabel direkt vom PC in die 7510, ohne Switch dazwischen. Dann dem Kabelanschluss eine feste Adresse geben, in einer PowerShell als Administrator:

```powershell
Get-NetAdapter
New-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 169.254.1.2 -PrefixLength 16
```

Aus der Liste brauchst du die Zahl in der Spalte `ifIndex`, hier als Beispiel 8:

```powershell
python scripts\ram_laden.py openwrt-…-initramfs-uImage.itb --ifindex 8
```

Jetzt die 7510 vom Strom nehmen, fünf Sekunden warten, wieder einstecken. Der Bootloader hört nur ein paar Sekunden zu, das Skript muss also vorher laufen. Es gibt ihm die Adresse 169.254.1.1, damit es keinen Streit mit deinem Router gibt, der oft auch 192.168.178.1 heißt.

Beim Start blinkt die Power-Lampe schnell, danach leuchtet sie dauerhaft. Nach etwa 30 Sekunden kommst du drauf:

```
ssh root@192.168.1.1
```

Das Testsystem verteilt am Kabel selbst Adressen. Kann sein, dass dein PC deswegen kurz kein Internet hat, weil er die 7510 für den Router hält.

Bei jedem Start aus dem Arbeitsspeicher hat die Box einen neuen SSH-Schlüssel und `ssh` beschwert sich. `ssh-keygen -R 192.168.1.1` hilft.

## 3. Board-Daten von der Box holen

Das geht nur, solange FRITZ!OS noch installiert ist.

```bash
scp -O scripts/board-daten-holen.sh root@192.168.1.1:/tmp/
ssh root@192.168.1.1 sh /tmp/board-daten-holen.sh
scp -O root@192.168.1.1:/tmp/bdwlan_HW271_1.b23 .
```

Und gleich noch den Flash sichern. In der PowerShell macht `>` Binärdateien kaputt, nimm dafür Git Bash oder Linux:

```bash
for n in 0 1 2 3 4; do ssh root@192.168.1.1 "cat /dev/mtd${n}ro" > mtd$n.bin; done
```

Zusammen sind das 128 MB. Heb die Dateien gut auf und gib sie nicht weiter: In `mtd0` und `mtd1` stehen Seriennummer, WLAN-Schlüssel und Kennwörter deiner Box.

## 4. Zweites Image bauen

Diesmal mit den richtigen Board-Daten, im OpenWrt-Ordner:

```bash
python3 /pfad/zu/fritzbox-7510-openwrt/scripts/board2_bauen.py \
  bdwlan_HW271_1.b23 \
  package/firmware/ipq-wifi/files/board-avm_fritzbox-7510.ipq5018

make package/firmware/ipq-wifi/clean
make -j$(nproc)
```

Die fertigen Images enthalten jetzt Daten von AVM, also bitte nicht veröffentlichen.

## 5. WLAN testen

Das neue Initramfs-Image wie in Schritt 2 laden. Danach:

```bash
scp -O scripts/repeater-einrichten.sh root@192.168.1.1:/tmp/
ssh -t root@192.168.1.1 'sh /tmp/repeater-einrichten.sh "MEIN-WLAN" 192.168.178.2 192.168.178.1'
```

Die drei Angaben sind der Name deines 2,4-GHz-WLANs, eine freie Adresse für die 7510 und die Adresse deines Routers. Die freie Adresse sollte außerhalb des Bereichs liegen, den der Router selbst vergibt. Ich hatte die 7510 zuerst auf automatisch, da bekam sie prompt die Adresse von einem meiner Server.

Gefragt wird nach dem WLAN-Kennwort vom **Router**. Auf der Unterseite der 7510 steht auch eins, das ist das falsche. Rate mal, woher ich das weiß.

Danach sollte ein Gerät am LAN-Anschluss eine Adresse vom Router bekommen und ins Internet kommen. Auf der Box selbst zeigt `iw dev phy0-sta0 link` das Signal und die Geschwindigkeit.

## 6. Fest installieren

Erst wenn der Test sauber lief und das AVM-Recovery auf deinem PC liegt.

```bash
scp -O openwrt-…-squashfs-sysupgrade.bin root@192.168.1.1:/tmp/fest.bin
ssh root@192.168.1.1
sysupgrade -T /tmp/fest.bin     # prüft nur
sysupgrade -n /tmp/fest.bin     # installiert
```

**Ab jetzt nicht den Strom ziehen.** Die Info-Lampe blinkt dabei rot, das ist normal. Die Verbindung bricht ab, die Box startet neu und ist nach gut einer Minute wieder da.

Dann noch einmal anmelden, mit `passwd` ein Kennwort setzen und `repeater-einrichten.sh` wie in Schritt 5 ausführen. Danach kann die 7510 an den Switch.

Wenn die Box irgendwo steht, wo du nicht jedes Mal hinlaufen willst, nimm noch den Wächter dazu. Er prüft alle fünf Sekunden den Router. Bleibt der weg, startet er erst das WLAN und dann die Box neu. Das Protokoll dazu liegt in `/etc/funkwaechter`.

```bash
scp -O scripts/funkwaechter.sh root@192.168.1.1:/usr/sbin/funkwaechter
ssh root@192.168.1.1 sh /usr/sbin/funkwaechter einrichten
```

Den Kabelanschluss am PC stellst du so zurück:

```powershell
Remove-NetIPAddress -InterfaceAlias "Ethernet" -IPAddress 169.254.1.2
Set-NetIPInterface -InterfaceAlias "Ethernet" -Dhcp Enabled
```

## Später an die Box kommen

Von einem Gerät im WLAN des Routers erreichst du sie unter der festen Adresse aus Schritt 5. Von der Kabelseite aus ging das bei mir nicht. Dort hilft eine eigene Adresse wie 192.168.1.2 am PC, dann ist sie unter 192.168.1.1 da.

Offizielle OpenWrt-Images gibt es für die 7510 nicht. Für ein Update baust du neu und spielst es mit `sysupgrade` ein.

## Zurück zu FRITZ!OS

Das [Recovery-Programm für die 7510](https://download.avm.de/fritzbox/fritzbox-7510/deutschland/recover/) laden, PC per LAN-Kabel anschließen, starten und den Anweisungen folgen. [AVM beschreibt es hier genauer](https://fritz.com/service/wissensdatenbank/dok/FRITZ-Box-7510/160_FRITZ-OS-der-FRITZ-Box-wiederherstellen/). Wie gesagt: Von OpenWrt aus habe ich das selbst noch nicht gemacht.

## Wenn es klemmt

**Das Skript findet den Bootloader nicht.** Stimmt der `ifIndex`? Manche PCs brauchen nach dem Einstecken zu lange, bis das Netzwerk steht. Dann hilft ein kleiner Switch zwischen PC und Box, weil der Anschluss am PC dabei aktiv bleibt.

**Nach dem Laden kommt wieder FRITZ!OS.** Der Kernel wurde nicht gestartet. Schau in TECHNIK.md bei den Speicheradressen nach.

**Lampe leuchtet, aber am Kabel ist nichts.** OpenWrt läuft vermutlich, nur der LAN-Anschluss ist falsch eingerichtet. Steht in `/etc/board.d/02_network` für die 7510 wirklich `lan`?

**`4-Way Handshake failed`.** Falsches WLAN-Kennwort.

**`err_smem_ver.2.1` im Kernel-Log.** Die WLAN-Firmware stürzt ab. Prüf, ob in `/proc/device-tree/soc@0/wifi@c000000/qcom,bdf-addr` wirklich `4ba00000` steht und ob du die Firmware aus OpenWrt benutzt. Die von AVM hält hier nicht durch.
