#!/usr/bin/env python3
"""Packt AVMs Board-Daten (bdwlan_HW271_1.b23) in das board-2-Format von ath11k.

Aufruf: python board2_bauen.py bdwlan_HW271_1.b23 board-avm_fritzbox-7510.ipq5018

SPDX-License-Identifier: GPL-2.0-only
"""
import struct
import sys

NAME = b'bus=ahb,qmi-chip-id=0,qmi-board-id=255,variant=AVM-FritzBox7510'


def fuellen(b):
    return b + b'm' * (-len(b) % 4)


def block(art, inhalt):
    return struct.pack('<II', art, len(inhalt)) + fuellen(inhalt)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], 'rb') as f:
        daten = f.read()
    if len(daten) != 131072:
        sys.exit('Unerwartete Größe: %d statt 131072 Bytes. Falsche Datei?' % len(daten))
    with open(sys.argv[2], 'wb') as f:
        f.write(fuellen(b'QCA-ATH11K-BOARD\0') + block(0, block(0, NAME) + block(1, daten)))
    print('geschrieben:', sys.argv[2])


if __name__ == '__main__':
    main()
