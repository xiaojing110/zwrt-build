#!/usr/bin/env python3
# 给 G100L-17N5 DTS 补齐 MT7993 WOE 硬件转发配置（幂等）。
# 用法: python3 enable_g100l_woe.py <zx279133-zte-g100l-17n5.dts>
import sys
from pathlib import Path

p = Path(sys.argv[1] if len(sys.argv) > 1 else
         'target/linux/zte/files/arch/arm64/boot/dts/zte/zx279133-zte-g100l-17n5.dts')
s = p.read_text(encoding='utf-8')
changed = False

if 'woe_ddr_reserved' not in s:
    anchor = '\treserved-memory {\n'
    assert anchor in s, 'reserved-memory node not found'
    add = (
        '\t\t/*\n'
        '\t\t * Hardware WOE DDR (woe@19200000): 64 MiB TX buffer pools,\n'
        '\t\t * rings, TKPLA and the stock TCF queue descriptor pool.\n'
        '\t\t * Free on the 1 GiB map (secmon @ 0xbff70000).\n'
        '\t\t */\n'
        '\t\twoe_ddr_reserved: buffer@93000000 {\n'
        '\t\t\treg = <0x0 0x93000000 0x0 0x04000000>;\n'
        '\t\t\tno-map;\n'
        '\t\t};\n\n'
    )
    s = s.replace(anchor, anchor + add, 1)
    changed = True

if 'zte,woe-rx-connac3' not in s:
    anchor = '\tzte,companion-fttr;\n'
    assert anchor in s, 'nppt companion-fttr not found'
    s = s.replace(
        anchor,
        anchor +
        '\t/* MT7993 behind WOE: PPU overlay Variant C (connac3 RX) */\n'
        '\tzte,woe-rx-connac3;\n', 1)
    changed = True

if '&woe {' not in s:
    block = (
        '\n/*\n'
        ' * Hardware Wi-Fi forwarding for the MT7993 (ZTE WOE adapter of mt7996e):\n'
        ' * WOE0 = RRO 3.1 RXDMAD_C + TX ring 18, WOE1 = TX ring 19.\n'
        ' */\n'
        '&woe {\n'
        '\tmemory-region = <&woe_ddr_reserved>;\n'
        '\t/* Stock woe_global_cfg.dat band sizes + TCF queue mode. */\n'
        '\tzte,woe-band-tokens = <2048 7168>, <9216 16384>;\n'
        '\tzte,woe-band-buffers = <8192 16384>;\n'
        '\tzte,woe-tx-buf-size = <1600>;\n'
        '\tzte,woe-tcf-queue-mode;\n'
        '\tstatus = "okay";\n'
        '};\n'
    )
    marker = '\n&direct_ge_ports {'
    assert marker in s, '&direct_ge_ports marker not found'
    s = s.replace(marker, block + marker, 1)
    changed = True

if changed:
    p.write_text(s, encoding='utf-8')
    print('WOE enabled in', p)
else:
    print('WOE already present in', p)
