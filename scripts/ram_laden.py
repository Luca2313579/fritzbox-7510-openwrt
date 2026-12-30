#!/usr/bin/env python3
"""Lädt ein OpenWrt-Image nur in den Arbeitsspeicher der FRITZ!Box 7510 (über den Bootloader EVA).

Der Flash wird nicht angefasst, Strom aus/an bringt FRITZ!OS zurück. Vor dem Laden wird geprüft,
ob wirklich eine 7510 (HWRevision 271) antwortet. Getestet unter Windows 11.
Nach scripts/flashing/eva_ramboot.py und adam2flash-fritzbox.pl aus OpenWrt.

SPDX-License-Identifier: GPL-2.0-only
"""
import argparse
import ctypes
import hashlib
import os
import re
import socket
import struct
import sys
import time
from ftplib import FTP, Error

RAM_START, RAM_SIZE = 0x40000000, 0x20000000

ap = argparse.ArgumentParser()
ap.add_argument('image', help='Initramfs-Image (.itb)')
ap.add_argument('--sha256', default='', help='Prüfsumme des Images, wird vor dem Laden verglichen')
ap.add_argument('--quelle', default='', help='Eigene Adresse am Kabelanschluss (unter Windows leer lassen)')
ap.add_argument('--ziel', default='', help='Adresse, die EVA bekommen soll')
ap.add_argument('--ifindex', type=int, default=0, help='Windows: ifIndex des Kabelanschlusses (Get-NetAdapter)')
ap.add_argument('--port', type=int, default=21)
ap.add_argument('--minuten', type=float, default=9)
ap.add_argument('--nur-pruefen', action='store_true', help='nur Bootloader auslesen, nichts laden')
a = ap.parse_args()


def log(*t):
    print(time.strftime('%H:%M:%S'), *t, flush=True)


data = open(a.image, 'rb').read()
if a.sha256 and hashlib.sha256(data).hexdigest() != a.sha256.lower():
    sys.exit('Abbruch: Prüfsumme des Images stimmt nicht.')
size = len(data)
if size >= 0x2000000:
    sys.exit('Abbruch: Image zu groß.')
if not a.quelle and not (os.name == 'nt' and a.ifindex):
    sys.exit('Bitte --ifindex angeben (Windows) oder --quelle und --ziel.')
if bool(a.quelle) != bool(a.ziel):
    sys.exit('--quelle und --ziel gehören zusammen.')

memsize = (RAM_SIZE - size) & ~0xfff
start, end = RAM_START + memsize, RAM_START + RAM_SIZE

FEST = (a.quelle, a.ziel) if a.quelle else None


def kabel_adressen():
    """IPv4-Adressen, die der Kabelanschluss (ifindex) gerade wirklich hat - direkt von Windows."""
    n = ctypes.c_ulong(0)
    api = ctypes.windll.iphlpapi
    api.GetIpAddrTable(None, ctypes.byref(n), 0)
    b = ctypes.create_string_buffer(n.value + 240)
    n = ctypes.c_ulong(len(b))
    if api.GetIpAddrTable(b, ctypes.byref(n), 0):
        return []
    zahl, = struct.unpack_from('<I', b.raw, 0)
    zeilen = [struct.unpack_from('<4sI', b.raw, 4 + 24 * i) for i in range(zahl)]
    return [socket.inet_ntoa(ip) for ip, idx in zeilen if idx == a.ifindex and ip != bytes(4)]


def wege():
    """(eigene Adresse, Adresse für EVA) im selben Netz; die .1 der Haupt-FRITZ!Box wird nie benutzt."""
    if FEST:
        return [FEST]
    w = []
    for q in kabel_adressen():
        if q.startswith('169.254.'):
            w.append((q, '169.254.1.1'))
        elif q.startswith('192.168.1.'):
            w.append((q, '192.168.1.1'))
        elif q.startswith('192.168.178.'):
            # .1 ist meist die Haupt-FRITZ!Box, deshalb nie benutzen. Die .3 muss frei sein.
            w.append((q, '192.168.178.3'))
    return w


def waehlen():
    """Setzt a.quelle/a.ziel auf eine Adresse, die der PC gerade wirklich hat."""
    global udp, suchpakete
    for q, z in wege():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind((q, 0))
            except OSError:
                continue
        if (q, z) != (a.quelle, a.ziel):
            log('Kabelanschluss:', q, '-> EVA soll', z, 'bekommen')
            if udp is not None:
                udp.close()
                udp = None
        a.quelle, a.ziel = q, z
        suchpakete = pakete(z)
        return True
    return False


def pakete(z):
    return [struct.pack('<HBBI', 0, v, m, 1) + socket.inet_aton(z) + bytes(4)
            for v, m in ((18, 1), (22, 2))]


suchpakete = []
udp = None


def suchen():
    """EVA per Rundruf die Zieladresse geben. Fehler sind normal, solange das Kabel noch hochkommt."""
    global udp
    try:
        if udp is None:
            u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            u.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            if os.name == 'nt' and a.ifindex:
                u.setsockopt(socket.IPPROTO_IP, 31, struct.pack('!I', a.ifindex))  # IP_UNICAST_IF
            u.bind((a.quelle, 5035))
            u.setblocking(False)
            udp = u
        for p in suchpakete:
            udp.sendto(p, ('255.255.255.255', 5035))
        while True:
            r, von = udp.recvfrom(64)
            if von[0] != a.quelle and len(r) >= 16 and r[4] == 2:
                log('EVA meldet sich:', von[0], r.hex())
    except BlockingIOError:
        pass
    except OSError:
        if udp is not None:
            udp.close()
            udp = None


def verbinden():
    f = FTP()
    try:
        f.connect(a.ziel, a.port, timeout=0.6, source_address=(a.quelle, 0))
        if not re.search(r'ADAM2|EVA', f.welcome or '', re.I):
            f.close()
            return None
        f.sock.settimeout(10)
        f.login('adam2', 'adam2')
        return f
    except (OSError, EOFError, Error):
        f.close()
        return None


log('Warte auf den Bootloader der 7510 am Kabel. Jetzt Strom aus, 5 Sekunden warten, Strom an.')
schluss = time.monotonic() + a.minuten * 60
ftp, hinweis = None, time.monotonic()
while ftp is None:
    if time.monotonic() > schluss:
        sys.exit('Zeit abgelaufen: Bootloader nicht gefunden. An der Box wurde nichts geändert.')
    if waehlen():
        suchen()
        ftp = verbinden()
    if ftp is None:
        if time.monotonic() - hinweis > 30:
            log('warte weiter ...')
            hinweis = time.monotonic()
        time.sleep(0.1)
log('Bootloader:', ftp.welcome)


def befehl(cmd):
    log('>', cmd)
    r = ftp.sendcmd(cmd)
    log('<', r)
    if not r.startswith('200'):
        raise SystemExit('Abbruch: unerwartete Antwort. Flash wurde nicht angefasst.')
    return r


def getenv(name):
    """EVA antwortet mit einer Zeile 'name   wert', danach '200 ...'."""
    ftp.putcmd('GETENV ' + name)
    zeilen = []
    for _ in range(20):
        z = ftp.getline()
        zeilen.append(z)
        if re.match(r'[2-5]\d\d ', z):
            break
    for z in zeilen:
        m = re.match(re.escape(name) + r'\s+(\S+)', z)
        if m:
            return m.group(1)
    return None


hw = getenv('HWRevision')
log('HWRevision:', hw)
if not hw or not re.match(r'271(\D|$)', hw):
    ftp.close()
    sys.exit('Abbruch: keine bestätigte FRITZ!Box 7510 (HW 271). Nichts geladen.')
for n in ('HWSubRevision', 'bootloaderVersion', 'memsize', 'flashsize', 'linux_fs_start', 'firmware_info'):
    log(n + ':', getenv(n))
if a.nur_pruefen:
    ftp.close()
    sys.exit(0)

befehl('SETENV memsize 0x%08x' % memsize)
befehl('SETENV kernel_args_tmp mtdram1=0x%08x,0x%08x' % (start, end))
befehl('MEDIA SDRAM')
befehl('TYPE I')
log('Lade %d Bytes nach 0x%08x (nur Arbeitsspeicher) ...' % (size, start))
ftp.set_pasv(True)
ftp.sock.settimeout(60)
ftp.timeout = 30
s = ftp.transfercmd('STOR 0x%08x 0x%08x' % (start, end))
s.sendall(data)
s.close()
log('<', ftp.voidresp())
ftp.close()
log('FERTIG: Image im Arbeitsspeicher, die Box startet es jetzt. Strom aus/an bringt FRITZ!OS zurück.')
