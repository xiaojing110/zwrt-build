# ZTE ZXEN G100L-17N5 TTL + TFTP 刷机教程

- **适用机型**：ZTE ZXEN G100L-17N5（`vid=3`，ZX279133 + ZX279201 伴随桥）
- **Target Profile**：`zte_g100l-17n5`
- **硬件**：ZX279133（2× Cortex-A53）、1 GiB DDR、256 MiB SPI-NAND（`HYF2GQ4UTACAE`，128 KiB 块）、MT7993 Wi-Fi 7、GN28L95 XG-PON + UX3326S FTTR mini-OLT
- **U-Boot**：`U-Boot 2021.01` / `V2.0.6P1N4 20260626005138`，当前引导槽 B：`kernel2 @ 0x4700000`、`rootfs2 @ 0x4c60000`
- **构建产物**：
  - `*-initramfs.itb`：TFTP 内存引导（不写 Flash）
  - `*-squashfs-sysupgrade.bin`：持久化刷写（kernel 16 MiB + ubi 169 MiB）

## 本次更新

- 新增完整持久化镜像 `*-squashfs-sysupgrade.bin`（`KERNEL_SIZE := 16384k`，`IMAGES` 恢复默认）
- 分区布局调整：`kernel` 16 MiB @`0x4700000`、`ubi` 169 MiB @`0x5700000`（合并原 `rootfs2`+`osgi1`+`osgi2`+`plugin_data`）
- 修复 `lan5`（SMAC3/hw port 4）：PHY 从 Candidate 的 MDIO1 PHY1 改为实际硬件 **ZX279051 @ MDIO0 PHY 0xd**，`phy-mode = "2500base-x"`；`&mdio1` 保持 `disabled`，消除 `_phy_start_aneg -22` / `_phy_state_machine` 告警
- 增加持久化刷写步骤与 U-Boot `bootcmd` 一次性修改说明
- 增加回原厂步骤（备份 `backup-full` + 原布局 initramfs 还原）
- 保留只读分区与槽 A，不写 `mtd0..mtd5`

---

## 一、准备

### 1. 固件

```text
bin/targets/zte/zx279133/
├── ...-zte_g100l-17n5-initramfs.itb            # 内存引导
└── ...-zte_g100l-17n5-squashfs-sysupgrade.bin  # 持久化刷写
```

把两个文件放到电脑 TFTP 根目录。

### 2. TTL 串口

- USB-TTL **3.3V 电平**，只接 `GND / TX / RX`（交叉），**不接 VCC**
- **115200 8N1，无流控**，控制台 `ttyAMA0`
- 先开串口终端再上电

### 3. 网络与 TFTP

- 网线直连电脑 NIC 与设备 LAN 口
- 电脑静态 IP `192.168.1.100/24`，网关 `192.168.1.1`
- TFTP 服务端 UDP 69，目录指向固件目录

---

## 二、进入 U-Boot 并留档

1. 打开串口终端，设备上电
2. 上电瞬间连按 **回车 / 空格 / `Ctrl+C`**，进入 `=>` 命令行
3. 记录原厂环境（不修改、不保存）：

```text
printenv
mtd list
```

原厂关键环境：

```text
bootcmd=zxboot
bootargs=console=ttyAMA0,115200n8  patch=bff70000 earlyprintk=pl011,0x10d0d000 swiotlb=128 vid=3 pcie_pme=nomsi root=/dev/mtdblock13 ro rootfstype=jffs2 mem=1024M;
mtdids=nand0=spi-nand0
versioninfo=U-Boot V2.0.6P1N4 20260626005138 0x4700000 0x01 0x83 0x83 0x560000
fdt_high=84000000
```

---

## 三、TFTP 内存引导（不写 Flash）

```text
setenv ipaddr 192.168.1.1
setenv serverip 192.168.1.100
setenv initrd_high 0x8f000000
ping 192.168.1.100
tftpboot 0x88000000 <initramfs.itb 文件名>
bootm 0x88000000#config-1
```

进入内存系统后：

```bash
cat /proc/mtd
ip -d link
iw dev
zwrt-ppu-selftest --all
```

---

## 四、备份原厂分区（刷写前必做）

在内存系统中把全部 11 个分区导出（与 `D:\Administrators\Desktop\G100L\backup-full\` 对应）：

```bash
mkdir -p /tmp/backup
for i in 0 1 2 3 4 5 6 7 8 9 10; do
  dd if=/dev/mtd${i}ro of=/tmp/backup/mtd${i}.bin bs=1M
done
cd /tmp/backup && sha256sum mtd*.bin > SHA256SUMS.txt
```

拷回电脑留档（`scp` / `tftp`）。**没有完整备份不要写 Flash。**

---

## 五、持久化刷写（sysupgrade）

> 前提：已用上面的内存版确认硬件正常，并完成备份。

### 1. 写入 sysupgrade

把 `*-squashfs-sysupgrade.bin` 传到内存系统 `/tmp/`，然后：

```bash
sysupgrade -n /tmp/<...-squashfs-sysupgrade.bin>
```

`sysupgrade -n` 会按新 DTS 布局写 `kernel`（`0x4700000`，16 MiB）与 `ubi`（`0x5700000`，169 MiB），不保留旧配置。

### 2. 修改 U-Boot `bootcmd`（一次性）

`sysupgrade` 完成后设备重启，**重启瞬间连按回车/空格/`Ctrl+C` 进 U-Boot**，执行：

```text
setenv bootcmd 'mtd read kernel2 0x88000000 0 0x1000000; bootm 0x88000000#config-1'
saveenv
reset
```

- `kernel2` 是原厂 mtdparts 里 `0x4700000` 起 48 MiB 的分区名；新内核占前 16 MiB
- 不改 `mtdparts` / `bootargs`（FIT 自带 bootargs）
- 之后每次重启都由该 `bootcmd` 引导 ZWRT

### 3. 后续升级（免拆）

ZWRT 起来后直接：

```bash
ssh root@192.168.1.1
sysupgrade -n /tmp/<...-squashfs-sysupgrade.bin>
```

或 LuCI 上传固件，无需 TTL/拆机。

---

## 六、分区布局

| 区域 | 偏移 | 大小 | 说明 |
|---|---|---|---|
| u-boot | `0x00000000` | 3 MiB | 只读，不写 |
| others | `0x00300000` | 2 MiB | 只读 |
| parameter tags | `0x00500000` | 2 MiB | 只读 |
| wlan | `0x00700000` | 2 MiB | 只读 |
| usercfg | `0x00900000` | 8 MiB | 只读 |
| middle | `0x01100000` | 6 MiB | 只读 |
| 槽 A（stock kernel1/rootfs1） | `0x01700000` | 48 MiB | 不映射、不写 |
| kernel | `0x04700000` | 16 MiB | 裸 FIT（`config-1`） |
| ubi | `0x05700000` | 169 MiB | `linux,ubi`，含 rootfs + rootfs_data |

ZWRT 运行时 `/proc/mtd`：`mtd0..mtd5` 为前 6 个只读分区，`mtd6` = kernel（16 MiB），`mtd7` = ubi（169 MiB）。

红线：

- 不写 `u-boot` / `others` / `parameter tags` / `wlan` / `usercfg` / `middle`
- 不写槽 A（`0x01700000..0x04700000`）
- 刷写前必须完成 `backup-full` 备份

---

## 七、回原厂

### 方式 A：还没写 Flash（仅内存引导）

断电重启即可。

### 方式 B：已持久化刷入

需要保留两份东西：

1. `backup-full\mtd0.bin ~ mtd10.bin`（原厂 11 个分区）
2. 旧布局 initramfs（`mtd6=kernel 0x560000`、`mtd7=rootfs2 0x2aa0000`、`mtd8=osgi1`、`mtd9=osgi2`、`mtd10=plugin_data` 的那份 `initramfs.itb`，建议改名 `initramfs-stocklayout.itb` 保存）

步骤：

1. TTL 进 U-Boot，TFTP 引导旧布局 initramfs：

```text
setenv ipaddr 192.168.1.1
setenv serverip 192.168.1.100
tftpboot 0x88000000 initramfs-stocklayout.itb
bootm 0x88000000#config-1
```

2. 在内存系统里把原厂分区写回（mtd6..mtd10 与备份一一对应）：

```bash
mkdir -p /tmp/backup
# scp 传入 backup-full 的 mtd6.bin ~ mtd10.bin
for i in 6 7 8 9 10; do
  flash_erase /dev/mtd$i 0 0
  nandwrite -p /dev/mtd$i /tmp/backup/mtd$i.bin
done
for i in 6 7 8 9 10; do sha256sum /dev/mtd${i}ro; done
```

3. `reboot`，重启瞬间进 U-Boot，恢复原厂环境：

```text
setenv bootcmd 'zxboot'
setenv bootargs 'console=ttyAMA0,115200n8  patch=bff70000 earlyprintk=pl011,0x10d0d000 swiotlb=128 vid=3 pcie_pme=nomsi root=/dev/mtdblock13 ro rootfstype=jffs2 mem=1024M; '
setenv mtdids 'nand0=spi-nand0'
setenv mtdparts 'mtdparts=spi-nand0:262144k@0x0(whole flash),3072k@0x0(u-boot),2048k@0x300000(others),2048k@0x500000(parameter tags),2048k@0x700000(wlan),8192k@0x900000(usercfg),6144k@0x1100000(middle),49152k@0x1700000(kernel1),49152k@0x4700000(kernel2),45056k@0x7700000(osgi1),45056k@0xa300000(osgi2),50176k@0xcf00000(plugin_data),49152k@0x1700000(rootfs1),49152k@0x4700000(rootfs2),'
setenv versioninfo 'U-Boot V2.0.6P1N4 20260626005138 0x4700000 0x01 0x83 0x83 0x560000'
setenv fdt_high 84000000
saveenv
reset
```

重启后回到原厂系统（telnet `root/12345`、Web 管理页）。

---

## 八、常见问题

| 现象 | 排查 |
|---|---|
| 串口无输出 | TTL 线序、GND、3.3V、115200 8N1、先开终端再上电 |
| 进不了 U-Boot | 上电瞬间连按回车/空格/`Ctrl+C` |
| `ping` 不通 | 电脑 IP `192.168.1.100`、NIC 是否 Up、防火墙、U-Boot `ipaddr` |
| `tftpboot` 失败 | TFTP 根目录、文件名、UDP 69 |
| `bootm` 报 `config-1` 找不到 | 确认用 `#config-1` |
| sysupgrade 后起不来 | 检查 `bootcmd` 是否已改；`mtd read kernel2 ... 0x1000000` 是否正确 |
| lan5 无链路 | 已修 DTS（ZX279051 @ MDIO0 0xd，2500base-x）；仍不通可把 `phy-mode` 改 `"sgmii"` 试 |
| 无线异常 | 确认 `wlan` 分区未动、`zte-wlan-caldata` 已装、`iw dev`、`dmesg | grep mt7996` |
