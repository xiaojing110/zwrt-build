# ZTE ZXEN G100L-17N5 TTL + TFTP 刷机教程

- **适用机型**：ZTE ZXEN G100L-17N5（`vid=3`，ZX279133 + ZX279201 伴随桥）
- **Target Profile**：`zte_g100l-17n5`
- **硬件**：ZX279133（2× Cortex-A53）、1 GiB DDR、256 MiB SPI-NAND（`HYF2GQ4UTACAE`，128 KiB 块）、MT7993 Wi-Fi 7、GN28L95 XG-PON + UX3326S FTTR mini-OLT
- **U-Boot**：`V2.0.6P1N4 20260626005138`，当前引导槽 B：`kernel2 @ 0x4700000`（内核窗口 `0x560000`）、`rootfs2 @ 0x4c60000`（`0x2aa0000`）
- **当前构建产物**：`IMAGES :=`，只有 `*-initramfs.itb`，**只做 TFTP 内存引导，不写 Flash**

> 先读完整篇再动手。内存引导阶段不会擦写任何分区，断电重启即回原厂系统。

---

## 一、准备

### 1. 固件

编译产物（`bin/targets/zte/zx279133/`）：

```text
immortalwrt-zte-zx279133-zte_g100l-17n5-initramfs.itb
```

放到电脑 TFTP 根目录（示例 `D:\tftp` 或 Linux 的 `/srv/tftp`）。

### 2. TTL 串口

- USB-TTL 模块 **3.3V 电平**，**不要接 VCC**，只接 `GND / TX / RX`（交叉）
- 串口参数：**115200 8N1，无流控**
- 设备控制台：`ttyAMA0`（`console=ttyAMA0,115200n8`）
- 打开串口终端（PuTTY / MobaXterm / `picocom -b 115200 /dev/ttyUSB0`），先开终端再给设备上电

### 3. 网络与 TFTP

- 网线直连电脑与设备 LAN 口
- 电脑静态 IP：`192.168.1.100/24`，网关 `192.168.1.1`
- TFTP 服务端监听 UDP 69，目录指向固件所在目录
- 防火墙放行 UDP 69（Windows 需放行 `tftpd` 或临时关闭防火墙）

TFTP 验证（在电脑上）：

```powershell
# Windows 示例（tftpd64 已启动，目录 D:\tftp）
tftp -i 192.168.1.100 GET immortalwrt-zte-zx279133-zte_g100l-17n5-initramfs.itb test.itb
```

```bash
# Linux 示例
curl -s tftp://192.168.1.100/immortalwrt-zte-zx279133-zte_g100l-17n5-initramfs.itb -o /tmp/test.itb
```

---

## 二、进入 U-Boot 并留档原厂环境

1. 打开串口终端，给设备上电
2. 上电瞬间连续快速按 **回车 / 空格 / `Ctrl+C`**，打断自动启动，进入 U-Boot 命令行（提示符类似 `=>` 或 `ZXIC>`）
3. **只查看，不改、不保存**：

```text
printenv
mtd list
```

记录并截图保存以下内容，后续排障和还原要用：

- `bootcmd`、`bootargs`、`mtdparts`、`mtdids`、`ipaddr`、`serverip`、`fdt_high`、`initrd_high`
- `mtd list` 里 SPI-NAND 的设备名（通常 `spi-nand0`）与分区表

> 此时**不要**执行 `setenv` 后 `saveenv`。原厂环境变量保持原样。

---

## 三、TFTP 内存引导 ZWRT（不写 Flash）

在 U-Boot 命令行依次执行（只对本次会话生效，不保存）：

```text
setenv ipaddr 192.168.1.1
setenv serverip 192.168.1.100
setenv initrd_high 0x8f000000
ping 192.168.1.100
tftpboot 0x88000000 immortalwrt-zte-zx279133-zte_g100l-17n5-initramfs.itb
bootm 0x88000000#config-1
```

说明：

- `initrd_high 0x8f000000`：1 GiB 内存板，避开 `ipsec_reserved @ 0x8f800000` 与 `secmon @ 0xbff70000`
- 内核加载地址 `0x88000000` 与 ZWRT `KERNEL_LOADADDR=0x80200000` 不冲突
- `#config-1` 对应 `DEVICE_DTS_CONFIG := config-1`，必须带
- `ping` 不通先查网线、静态 IP、防火墙、TFTP 服务
- 若 `tftpboot` 报 `TFTP error`，确认文件名大小写、TFTP 根目录、文件完整性（`sha256sum`）

启动后串口会跑内核日志，最终进入 OpenWrt/ZWRT shell（默认无密码，LAN 地址 `10.0.0.1` 由配置 `CONFIG_TARGET_PREINIT_IP` 决定；若沿用默认则是 `192.168.1.1`）。

---

## 四、进入内存系统后的检查与备份

### 1. 基本检查

```bash
cat /proc/mtd
uname -a
ip -d link
cat /proc/cpuinfo | grep -i hardware
```

确认：

- `mtd` 分区与下表一致
- `lan1..lan5` 网口存在（`lan1` = 2.5G 伴随桥，`lan2..lan4` = 1G 内置，`lan5` = 2.5G Candidate）
- 无线接口出现（MT7993，`iw dev`）

### 2. 备份只读原厂分区（强烈建议）

内存系统下把只读分区导出到电脑：

```bash
mkdir -p /tmp/backup
for i in 1 2 3 4 5 6; do
  dd if=/dev/mtd${i}ro of=/tmp/backup/mtd${i}.bin bs=1M 2>/dev/null
done
ls -l /tmp/backup
sha256sum /tmp/backup/*.bin
```

对应关系：

| MTD | 名称 | 大小 | 说明 |
|---|---|---|---|
| mtd1 | u-boot | 3 MiB | 引导，严禁擦写 |
| mtd2 | others | 2 MiB | 原厂数据 |
| mtd3 | parameter tags | 2 MiB | MAC/SN/光校准参数 |
| mtd4 | wlan | 2 MiB | Wi-Fi 校准 |
| mtd5 | usercfg | 8 MiB | 用户配置 |
| mtd6 | middle | 6 MiB | 中间件数据 |

用 `scp` 或 `tftp` 传回电脑留档：

```bash
# 电脑侧（内存系统 IP 为 10.0.0.1 时）
scp root@10.0.0.1:/tmp/backup/*.bin ./g100l-backup/
```

---

## 五、正式写入 Flash（等持久化镜像验证后）

当前 `zte_g100l-17n5.mk` 里是 `IMAGES :=`，只出 `initramfs.itb`。要持久化，需要：

1. 去掉 `IMAGES :=`（或改为 `IMAGES := sysupgrade.bin`），重新编译得到 `*-squashfs-sysupgrade.bin`
2. 确认 FIT 内核小于 `0x560000`（5.375 MiB），否则装不进 `kernel` 槽
3. 完成内存版检查与只读分区备份

### 1. 在内存系统中刷写

```bash
# 把 sysupgrade.bin 传到 /tmp/
scp immortalwrt-zte-zx279133-zte_g100l-17n5-squashfs-sysupgrade.bin root@10.0.0.1:/tmp/

# 查看 ubi 对应 mtd（按当前 DTS：kernel=mtd?，ubi=mtd?）
cat /proc/mtd

# 例：ZWRT 下 ubi 为 mtd8 时
ubidetach -m 8 2>/dev/null || true
ubiformat /dev/mtd8 -y
sysupgrade -n /tmp/immortalwrt-zte-zx279133-zte_g100l-17n5-squashfs-sysupgrade.bin
```

`sysupgrade` 完成后设备自动重启。**重启瞬间连按回车/空格/`Ctrl+C` 进入 U-Boot**。

### 2. 修改 U-Boot 环境（只在确认持久化方案后）

按本机 DTS 分区布局（`kernel @0x4700000` 5504 KiB，`ubi @0x4c60000` 43648 KiB）：

```text
setenv mtdids 'nand0=spi-nand0'
setenv mtdparts 'mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),2m@0x500000(parameter tags),2m@0x700000(wlan),8m@0x900000(usercfg),6m@0x1100000(middle),5504k@0x4700000(kernel),43648k@0x4c60000(ubi),44m@0x7700000(osgi1),44m@0xa300000(osgi2),49m@0xcf00000(plugin_data)'
setenv bootcmd 'mtd read kernel 0x88000000; bootm 0x88000000#config-1'
mtd list
saveenv
reset
```

等价裸偏移写法（以 `mtd list` 实际设备名为准）：

```text
setenv bootcmd 'nand read 0x88000000 0x4700000 0x560000; bootm 0x88000000#config-1'
```

重启后 `printenv` 复核 `bootcmd` 是否被原厂逻辑改回；若被改回，需要按 G7615 的 `zxboot` 自愈处理方式处理。

---

## 六、分区表与红线

| MTD（原厂 / ZWRT） | 名称 | 起始 | 大小 | ZWRT 处理 |
|---|---|---|---|---|
| mtd0 | whole flash | `0x0` | 256 MiB | 整片 |
| mtd1 | u-boot | `0x0` | 3 MiB | read-only |
| mtd2 | others | `0x300000` | 2 MiB | read-only |
| mtd3 | parameter tags | `0x500000` | 2 MiB | read-only |
| mtd4 | wlan | `0x700000` | 2 MiB | read-only |
| mtd5 | usercfg | `0x900000` | 8 MiB | read-only |
| mtd6 | middle | `0x1100000` | 6 MiB | read-only |
| 原厂 mtd7 / mtd12 | kernel1 / rootfs1 | `0x1700000` | 48 MiB | 未使用（槽 A） |
| 原厂 mtd8 / ZWRT mtd7 | kernel（stock kernel2） | `0x4700000` | 48 MiB 槽，`0x560000` 窗口 | `kernel` |
| 原厂 mtd13 / ZWRT mtd8 | rootfs2 → ubi | `0x4c60000` | `0x2aa0000` | `ubi`（`linux,ubi`） |
| 原厂 mtd9 / ZWRT mtd9 | osgi1 | `0x7700000` | 44 MiB | read-only |
| 原厂 mtd10 / ZWRT mtd10 | osgi2 | `0xa300000` | 44 MiB | read-only |
| 原厂 mtd11 / ZWRT mtd11 | plugin_data | `0xcf00000` | 49 MiB | read-only |

红线：

- **绝不擦写 `mtd1..mtd6`**（u-boot / others / parameter tags / wlan / usercfg / middle）
- 不要套用 G7615/F7005 的 `0x1700000`/`0x700000` 内核偏移，本机内核在 `0x4700000`
- 内存引导阶段不要 `saveenv`
- 写入前必须完成只读分区备份

---

## 七、救砖与回退

- **内存引导阶段**：断电重启即可回原厂系统，Flash 未被改动
- **只改了 U-Boot 环境变量**：进 U-Boot 执行 `setenv bootcmd 'zxboot'` 后 `saveenv`，或按原厂环境还原：

```text
setenv fdt_high 84000000
setenv mtdids 'nand0=spi-nand0'
setenv mtdparts 'mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),2m@0x500000(parameter tags),2m@0x700000(wlan),8m@0x900000(usercfg),6m@0x1100000(middle),48m@0x1700000(kernel1),48m@0x4700000(kernel2),44m@0x7700000(osgi1),44m@0xa300000(osgi2),49m@0xcf00000(plugin_data),48m@0x1700000(rootfs1),43648k@0x4c60000(rootfs2)'
setenv bootargs 'console=ttyAMA0,115200n8  patch=bff70000 earlyprintk=pl011,0x10d0d000 swiotlb=128 vid=3 pcie_pme=nomsi root=/dev/mtdblock13 ro rootfstype=jffs2 mem=1024M; '
setenv bootcmd 'zxboot'
saveenv
reset
```

- **Flash 已被覆盖**：用 TTL + TFTP 重新加载 `initramfs.itb` 进入内存系统，再刷回备份的原厂分区或重新 `sysupgrade`

---

## 八、常见问题

| 现象 | 排查 |
|---|---|
| 串口无输出 | TTL 线序（TX/RX 交叉）、GND、3.3V 电平、115200 8N1、先开终端再上电 |
| 进不了 U-Boot | 上电瞬间连续按回车/空格/`Ctrl+C`；换 USB-TTL 或缩短线长 |
| `ping` 不通 | 电脑静态 IP `192.168.1.100`、网线插 LAN 口、防火墙、U-Boot `ipaddr` 是否 `192.168.1.1` |
| `tftpboot` 失败 | TFTP 根目录、文件名大小写、UDP 69、文件 SHA256 |
| `bootm` 报 `config-1` 找不到 | 确认 ITB 是 `initramfs.itb` 且用 `#config-1` |
| 内存系统起不来 | 看串口日志；确认 `initrd_high 0x8f000000`；断电重启回原厂 |
| 无线不亮/无接口 | 确认 `wlan` 分区未动、`zte-wlan-caldata` 已装、`iw dev` 与 `dmesg | grep -i mt7996` |
| 5 号口（lan5）无链路 | DTS 里该口 PHY 为 Candidate（MDIO1 PHY1），需实机确认后修正 DTS 重编 |
