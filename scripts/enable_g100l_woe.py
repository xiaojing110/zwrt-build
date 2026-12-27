#!/usr/bin/env python3
"""Idempotently enable MT7993 WOE on the G100L-17N5 DTS.

Adds (only when missing):
  - reserved-memory node woe_ddr_reserved (64 MiB @ 0x93000000)
  - &nppt property zte,woe-rx-connac3
  - &woe node (band tokens/buffers, tx-buf-size, TCF queue mode)
"""
import re
import sys

WOE_DDR = '''
		/*
		 * Hardware WOE DDR (woe@19200000): 64 MiB TX buffer pools,
		 * rings, TKPLA and the stock TCF queue descriptor pool.
		 * Free on the 1 GiB map (secmon @ 0xbff70000).
		 */
		woe_ddr_reserved: buffer@93000000 {
			reg = <0x0 0x93000000 0x0 0x04000000>;
			no-map;
		};
'''

CONNAC3 = '''	/* MT7993 behind WOE: PPU overlay Variant C (connac3 RX) */
	zte,woe-rx-connac3;
'''

WOE_NODE = '''
/*
 * Hardware Wi-Fi forwarding for the MT7993 (ZTE WOE adapter of mt7996e):
 * WOE0 = RRO 3.1 RXDMAD_C + TX ring 18, WOE1 = TX ring 19.
 */
&woe {
	memory-region = <&woe_ddr_reserved>;
	/* Stock woe_global_cfg.dat band sizes + TCF queue mode. */
	zte,woe-band-tokens = <2048 7168>, <9216 16384>;
	zte,woe-band-buffers = <8192 16384>;
	zte,woe-tx-buf-size = <1600>;
	zte,woe-tcf-queue-mode;
	status = "okay";
};
'''

ANCHOR_SECMON = '\t\t/* cmdline patch=bff70000: EL3 Secure Monitor / PSCI region. */\n'
ANCHOR_FTTR = '\tzte,companion-fttr;\n'
ANCHOR_GE = '\n&direct_ge_ports {'


def main(path):
    with open(path, encoding='utf-8') as f:
        s = f.read()
    orig = s
    changed = []

    if 'woe_ddr_reserved' not in s:
        if ANCHOR_SECMON not in s:
            sys.exit('anchor missing: secmon comment')
        s = s.replace(ANCHOR_SECMON, WOE_DDR + '\n' + ANCHOR_SECMON, 1)
        changed.append('woe_ddr_reserved')

    if 'zte,woe-rx-connac3' not in s:
        if ANCHOR_FTTR not in s:
            sys.exit('anchor missing: zte,companion-fttr;')
        s = s.replace(ANCHOR_FTTR, ANCHOR_FTTR + CONNAC3, 1)
        changed.append('zte,woe-rx-connac3')

    if '&woe {' not in s:
        if ANCHOR_GE not in s:
            sys.exit('anchor missing: &direct_ge_ports')
        s = s.replace(ANCHOR_GE, WOE_NODE + ANCHOR_GE, 1)
        changed.append('&woe node')

    s = re.sub(r'\n{3,}', '\n\n', s)
    if s != orig:
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(s)

    print('enable_g100l_woe: %s -> %s' % (path, ', '.join(changed) if changed else 'already enabled'))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: enable_g100l_woe.py <dts path>')
    main(sys.argv[1])
