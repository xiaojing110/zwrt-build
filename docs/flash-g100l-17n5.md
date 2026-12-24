# ZTE ZXEN G100L-17N5 TTL + TFTP 刷机教程

> ## ⚠️ 一定要备份！！！ 一定要备份！！！ 一定要备份！！！
>
> **刷写前必须先完整备份原厂 Flash（`/dev/mtd0ro` 整盘 256 MiB，或 mtd1..mtd13 全部分区）。**
> 没有备份不要动 Flash：写坏分区、丢校准数据、丢原厂 env 后**无法恢复**，设备会变砖。
> 备份文件请拷回电脑并保存校验和（`sha256sum`），至少留两份。
>
> **一定要备份！！！ 一定要备份！！！ 一定要备份！！！**

- **适用机型**：ZTE ZXEN G100L-17N5（`vid=3`，ZX279133 + ZX279201 伴随桥）
- **Target Profile**：`zte_g100l-17n5`
- **硬件**：ZX279133（2× Cortex-A53）、1 GiB DDR、256 MiB SPI-NAND（`HYF2GQ4UTACAE`，128 KiB 块）、MT7993 Wi-Fi 7、GN28L95 XG-PON + UX3326S FTTR mini-OLT
- **U-Boot**：`U-Boot 2021.01` / `V2.0.6P1N4 20260626005138`，默认 `bootcmd=zxboot`
- **构建产物**：
  - `*-initramfs.itb`：TFTP 内存引导（不写 Flash）
  - `*-squashfs-sysupgrade.bin`：持久化刷写（`kernel` 16 MiB + `ubi` 169 MiB）

## 本次更新（已实测）

- **持久化布局**：`kernel` 16 MiB @`0x4700000` + `ubi` 169 MiB @`0x5700000`（合并原 `rootfs2`+`osgi1`+`osgi2`+`plugin_data`）
- **lan5 修复**：PHY 为 **ZX279051 @ MDIO0 0xd**，`phy-mode = "2500base-x"`，`&mdio1` 保持 `disabled`
- **phy13 改 c22**：ZX279051 不支持 C45 枚举，用 `ethernet-phy-ieee802.3-c22`，否则 `ge-ports` probe 死循环（lan2/lan5 不注册、`procd` 起不来）
- **LED 修复**：去掉误加的 PCA9535 节点，改用从原厂 `/proc/kcore` 提取的 `gpio-leds`（12 个，低电平点亮）
- **已验证**：TFTP 内存引导 → `sysupgrade` 持久化 → 重启从 Flash 启动（`/dev/root` squashfs + `/dev/ubi0_1` overlay）
- 保留只读分区与槽 A，不写 `mtd0..mtd5`

---

## 一、准备

### 1. 固件

```text
bin/targets/zte/zx279133/
├── ...-zte_g100l-17n5-initramfs.itb            # 内存引导
└── ...-zte_g100l-17n5-squashfs-sysupgrade.bin  # 持久化刷写
```

两个文件都放到电脑 TFTP 根目录（后面 `wget` 也要用到，建议同时开 HTTP 服务）。

### 2. TTL 串口

- USB-TTL **3.3V 电平**，只接 `GND / TX / RX`（交叉），**不接 VCC**
- **115200 8N1，无流控**，控制台 `ttyAMA0`
- 先开串口终端再上电

### 3. 网络与 TFTP / HTTP

- 网线直连电脑 NIC 与设备 LAN 口
- 电脑静态 IP `192.168.1.100/24`，网关 `192.168.1.1`
- TFTP 服务端 UDP 69，目录指向固件目录
- HTTP（用于 `wget` 传 sysupgrade，可选）：`python -m http.server 8000 --directory <固件目录>`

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
mtdparts=mtdparts=spi-nand0:262144k@0x0(whole flash),3072k@0x0(u-boot),2048k@0x300000(others),2048k@0x500000(parameter tags),2048k@0x700000(wlan),8192k@0x900000(usercfg),6144k@0x1100000(middle),49152k@0x1700000(kernel1),49152k@0x4700000(kernel2),45056k@0x7700000(osgi1),45056k@0xa300000(osgi2),50176k@0xcf00000(plugin_data),49152k@0x1700000(rootfs1),49152k@0x4700000(rootfs2),
versioninfo=U-Boot V2.0.6P1N4 20260626005138 0x4700000 0x01 0x83 0x83 0x560000
fdt_high=84000000
```

> U-Boot shell 不支持 `if … then … else … fi`，`bootcmd` 只能用 `;` 串联的简单命令。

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

进入内存系统后检查：

```bash
cat /proc/mtd
ip -d link
iw dev
ls /sys/class/leds
```

---

## 四、备份原厂分区（刷写前必做）

> ## ⚠️ 一定要备份！！！ 一定要备份！！！ 一定要备份！！！
>
> 没有完整备份**绝对不要**写 Flash。先备份，再验证备份文件的 `sha256sum`，再往下走。
>
> **一定要备份！！！ 一定要备份！！！ 一定要备份！！！**

原厂系统里 `/dev/mtd0` 是整盘（256 MiB），可直接整盘备份：

```bash
dd if=/dev/mtd0ro of=/tmp/wholeflash.bin bs=1M
```

或按分区导出（`mtd1` u-boot 起共 13 个分区）：

```bash
mkdir -p /tmp/backup
for i in 0 1 2 3 4 5 6 7 8 9 10 11 12 13; do
  dd if=/dev/mtd${i}ro of=/tmp/backup/mtd${i}.bin bs=1M
done
cd /tmp/backup && sha256sum mtd*.bin > SHA256SUMS.txt
```

拷回电脑留档（`scp` / `tftp -p`）。**没有完整备份不要写 Flash。**

> 说明：原厂 mtd 分区映射（`mtd1..mtd13`）覆盖 208 MiB，槽 A 的 48 MiB（`0x1700000..0x4700000`）没有独立 mtd 节点；需要时用 `dd if=/dev/mtd0ro bs=1M skip=23 count=48` 从整盘单独导出。

---

## 五、持久化刷写（完整流程，已实测）

> 前提：已用内存版确认硬件正常，并**完成备份**（⚠️ 一定要备份！！！ 一定要备份！！！ 一定要备份！！！）。

### 1. 引导内存版

按「三、TFTP 内存引导」进入 ZWRT（SSH `root@192.168.1.1`，无密码）。

### 2. 把 sysupgrade 传到 `/tmp`

```bash
wget -O /tmp/sysupgrade.bin http://192.168.1.100:8000/zwrt-zte-zx279133-zte_g100l-17n5-squashfs-sysupgrade.bin
sha256sum /tmp/sysupgrade.bin
```

（`scp` 也可以，`/tmp` 有 460+ MiB 可用。）

### 3. 预格式化 ubi 分区（首次持久化必做）

若 `ubi` 分区还残留原厂数据，`ubiattach` 会报：

```text
ubi0 error: ubi_attach: bad image sequence number ... in PEB 960
error 22 (Invalid argument)
```

先整块格式化：

```bash
ubiformat /dev/mtd$(sed -n 's/^mtd\([0-9]\+\):.*"ubi"$/\1/p' /proc/mtd) -y
```

（1352 个 PEB，约 1–2 分钟，结束时 100%。）

### 4. 执行 sysupgrade

```bash
sysupgrade -n /tmp/sysupgrade.bin
```

- 输出会依次出现 `verifying sysupgrade tar file integrity`、`Commencing upgrade`，最后 `ubus call system sysupgrade … (Connection failed)` —— **这是正常现象**（stage2 接管后连接断开）
- 会写 `kernel`（16 MiB）与 `ubi`（169 MiB）后重启（分区号以 `cat /proc/mtd` 中 `"kernel"` / `"ubi"` 标签为准，不要写死编号）
- 首次重启后仍会进原厂（因为 U-Boot `bootcmd` 还是 `zxboot`），接着做第 5 步

### 5. 修改 U-Boot `bootcmd`（一次性）

设备重启时进 U-Boot（连按回车/空格/`Ctrl+C`）：

```text
setenv bootcmd 'mtd read kernel2 0x88000000 0 0x1000000; bootm 0x88000000#config-1'
saveenv
reset
```

> **已带 `u-boot-env` 分区的固件**：`03_ubootenv` 会自动生成 `/etc/fw_env.config`（`/dev/mtd1 0x0 0x20000 0x20000 1`），以后改 `bootcmd` 不用进 U-Boot 串口，直接在 ZWRT 里执行：
>
> ```bash
> fw_printenv bootcmd
> fw_setenv bootcmd 'mtd read kernel2 0x88000000 0 0x1000000; bootm 0x88000000#config-1'
> ```
>
> 先确认 `fw_printenv` 能正确读出当前值再 `fw_setenv`；若读不出，检查 `/etc/config/ubootenv` 与 `cat /proc/mtd` 里 `u-boot-env` 的分区号。

#### 不拆机切换 U-Boot 环境（`zwrt-boot`）

固件自带 `/usr/bin/zwrt-boot`（不依赖 `uboot-envtools` 包，内嵌 CRC32 正确的 128 KiB env 镜像，直接写 `/dev/mtd1`），用于不接 TTL 切换启动目标：

```bash
zwrt-boot show                    # 查看当前 bootcmd / bootargs / versioninfo
zwrt-boot backup /tmp/env.bin     # 备份当前 u-boot-env（131072 字节）
zwrt-boot stock                   # 切回原厂（bootcmd=zxboot，槽 A @0x1700000 未动）
zwrt-boot zwrt                    # 切回 ZWRT（bootcmd=mtd read kernel2 ...）
zwrt-boot restore /tmp/env.bin    # 从备份恢复
```

原理：`u-boot-env` 位于 `0x280000`（mtd1，512 KiB），env 为 128 KiB 块 + 4 字节 CRC32 头；`zwrt-boot` 只替换 `bootcmd` 一行并重算 CRC32，其余变量（bootargs / versioninfo / mtdparts / ethaddr 等）原样保留。槽 A（原厂 `kernel1`/`rootfs1` @`0x1700000`）在刷 ZWRT 时未被写入，因此 `zwrt-boot stock` 后重启可直接进入原厂系统，无需拆机或 TTL。

**LuCI 按钮**：装有 `luci-app-zwrt-boot` 的固件在「系统 → 启动切换」提供「启动 ZWRT」「启动原厂系统」「备份环境变量」按钮，后端通过 `ubus call luci.zwrt-boot` 调用 `zwrt-boot`，点击确认后写 env 并延时重启。

#### 从原厂切回 ZWRT

切回原厂后原厂系统没有 `zwrt-boot`，但 ZWRT 的 `kernel`（`0x4700000`）和 `ubi`（`0x5700000`）都还在，只需把 `bootcmd` 改回。两种方式：

**方式 A：原厂 telnet 写 env（不接 TTL）**

原厂 telnet `root/12345`，把 `env_zwrt.bin`（131072 字节，CRC32 `0xb57e4340`，`bootcmd=mtd read kernel2 0x88000000 0 0x1000000; bootm 0x88000000#config-1`）和 `back-to-zwrt.sh` 传到 `/tmp/`，执行 `sh /tmp/back-to-zwrt.sh` 后重启：

```sh
# 脚本核心：定位原厂 "u-boot" 分区，解锁 /bin/nand safemode，写 0x280000 的 128 KiB env
touch /userconfig/nanddebug
/bin/nand kerase /dev/mtd1 0x280000 0x20000
/bin/nand kwrite /dev/mtd1 0x280000 0x20000 /tmp/env_zwrt.bin
reboot
```

**方式 B：TTL 进 U-Boot（最稳）**

```text
setenv bootcmd 'mtd read kernel2 0x88000000 0 0x1000000; bootm 0x88000000#config-1'
saveenv
reset
```

两个文件已备在 `D:\Administrators\Desktop\G100L\`：`env_zwrt.bin`、`back-to-zwrt.sh`。

- `kernel2` 是原厂 mtdparts 里 `0x4700000` 起 48 MiB 的分区名，新内核占前 16 MiB
- 不改 `mtdparts` / `bootargs`
- 之后每次重启都由该 `bootcmd` 引导 ZWRT

### 6. 验证

```bash
cat /proc/mounts | grep -E 'overlay|ubiblock'
# /dev/root /rom squashfs ro ...
# /dev/ubi0_1 /overlay ubifs rw ...
# overlayfs:/overlay / overlay rw ...
df -h /overlay      # 约 94M，可用 ~89M
ls /sys/class/leds  # 12 个节点
```

### 7. 后续升级（免拆）

ZWRT 起来后直接：

```bash
ssh root@192.168.1.1
sysupgrade -n /tmp/<...-squashfs-sysupgrade.bin>
```

或 LuCI 上传固件，无需 TTL。

---

## 六、分区布局

| 区域 | 偏移 | 大小 | 说明 |
|---|---|---|---|
| u-boot | `0x00000000` | 2.5 MiB | 只读，不写（到 `0x280000` 为止） |
| u-boot-env | `0x00280000` | 512 KiB | 可写（U-Boot env，`fw_setenv` 用） |
| others | `0x00300000` | 2 MiB | 只读 |
| parameter tags | `0x00500000` | 2 MiB | 只读 |
| wlan | `0x00700000` | 2 MiB | 只读 |
| usercfg | `0x00900000` | 8 MiB | 只读 |
| middle | `0x01100000` | 6 MiB | 只读 |
| 槽 A（stock kernel1/rootfs1） | `0x01700000` | 48 MiB | 不映射、不写 |
| kernel | `0x04700000` | 16 MiB | 裸 FIT（`config-1`） |
| ubi | `0x05700000` | 169 MiB | `linux,ubi`，含 rootfs + rootfs_data |

ZWRT 运行时 `/proc/mtd`：`mtd0` = u-boot（只读）、`mtd1` = u-boot-env（可写，仅此一个 env 分区可写）、`mtd2..mtd6` = others/parameter tags/wlan/usercfg/middle（只读），`mtd7` = kernel（16 MiB），`mtd8` = ubi（169 MiB）。
> 早期未拆 `u-boot-env` 的固件是 `kernel`=mtd6、`ubi`=mtd7；新固件一律以 `/proc/mtd` 的 label 为准。

红线：

- 不写 `u-boot` / `others` / `parameter tags` / `wlan` / `usercfg` / `middle`
- 不写槽 A（`0x01700000..0x04700000`）
- 刷写前必须完成备份

---

## 七、回原厂

### 方式 A：还没写 Flash（仅内存引导）

断电重启即可。

### 方式 B：已持久化刷入

需要：

1. 备份（整盘 `wholeflash.bin` 或 `backup-full\mtd0.bin ~ mtd10.bin`）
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

## 八、LED 映射（从原厂内核内存提取）

原厂 LED 由 `bspdriver.ko` 的 `/dev/ledkey_m` 控制，GPIO 表由内核符号 `current_board` 提供。在运行原厂系统时通过 `/proc/kallsyms` + `/proc/kcore` 读出：

| 名称 | GPIO | DTS 节点 | 说明 |
|---|---|---|---|
| LED_POWER | 50 | `green:power` (`&gpio3 2`) | 电源 |
| LED_PON | 49 | `green:pon` (`&gpio3 1`) | PON |
| LED_LOS | 27 | `red:los` (`&gpio1 11`) | LOS |
| LED_WAN | 25 | `green:wan` (`&gpio1 9`) | WAN |
| LED_LAN2 | 48 | `green:lan2` (`&gpio3 0`) | 绑 netdev `lan4`（物理 lan3） |
| LAN_LED3 | 30 | `green:lan3` (`&gpio1 14`) | 绑 netdev `lan2`（物理 lan1） |
| LAN_LED4 | 26 | `green:lan4` (`&gpio1 10`) | 绑 netdev `lan3`（物理 lan2） |
| LED_25G_G | 47 | `green:25g` (`&gpio2 15`) | 绑 netdev `lan1`（2.5G 口） |
| — | — | 无独立 LED | netdev `lan5`（物理 lan4） |
| LED_PHONE1 | 29 | `green:phone` (`&gpio1 13`) | 电话 |
| LED_WLAN | 1 | `green:wlan` (`&gpio0 1`) | 无线 |
| LED_WPS_G | 14 | `green:wps` (`&gpio0 14`) | WPS |
| LED_USB | 13 | `green:usb` (`&gpio0 13`) | USB |

> **端口与 LuCI 接口名**：物理 `2.5G 口` = LuCI `lan1`，物理 `lan1` = LuCI `lan2`，物理 `lan2` = LuCI `lan3`，物理 `lan3` = LuCI `lan4`，物理 `lan4` = LuCI `lan5`（lan5 无独立 LED）。
> 原厂 LED 表名（LED_LAN2 / LAN_LED3 / LAN_LED4 / LED_25G_G）对应的是**面板丝印**（2.5G 口占用了 LuCI lan1，物理 lan1..lan4 是 LuCI lan2..lan5），两者错位一格。DTS 保留原厂节点名，由 `01_leds` 的 `zte,g100l-17n5)` 分支显式 `ucidef_set_led_netdev` 绑定（lan1←green:25g、lan2←green:lan3、lan3←green:lan4、lan4←green:lan2）。
> 另有 **LED_OLT_G**（原厂 id 154，虚拟 GPIO 137 / 0x89）尚未实现，面板「光网络」灯可能是它。

- 极性：**低电平点亮**（`GPIO_ACTIVE_LOW`）
- 原厂表中这些脚不是 LED：`21=SLIC_RST`、`24=BOB_POWER_CTRL`、`34=OP_TXPOWER_ON`、`16=PHY_RST`、`31=PON_BEN`、`43=KEY_RESTORE`、`42=WLAN_SW`、`0=WPS_SW`
- 本板**没有 PCA9535**（`i2cdetect -y 2` 全空），DTS 里不要加扩展器节点
- `txp-gpios = <&gpio2 2>` 与原厂冲突（gpio2.2 实际是 lan2 LED），已删除

提取命令（原厂系统）：

```bash
grep current_board /proc/kallsyms      # 取地址，读 /proc/kcore 中对应段
# ELF 头 → program header 找到 vaddr 对应的 file offset → dd if=/proc/kcore bs=4096 skip=<n> count=<m>
```

验证：ZWRT 启动后 `ls /sys/class/leds` 应出现上面 12 个节点，`green:power`、`green:wlan`、`red:los` 默认亮。

---

## 九、常见问题

| 现象 | 排查 |
|---|---|
| 串口无输出 | TTL 线序、GND、3.3V、115200 8N1、先开终端再上电 |
| 进不了 U-Boot | 上电瞬间连按回车/空格/`Ctrl+C` |
| `ping` 不通 | 电脑 IP `192.168.1.100`、NIC 是否 Up、防火墙、U-Boot `ipaddr` |
| `tftpboot` 失败 | TFTP 根目录、文件名、UDP 69 |
| `bootm` 报 `config-1` 找不到 | 确认用 `#config-1` |
| sysupgrade 后起不来 | 检查 `bootcmd` 是否已改；`mtd read kernel2 ... 0x1000000` 是否正确 |
| `ubiattach` 报 `bad image sequence number` / `error 22` | 先按下面的 `ubiformat` 命令格式化 `ubi` 分区再 `sysupgrade` |
| sysupgrade 输出 `ubus call system sysupgrade … (Connection failed)` | 正常，stage2 接管；等设备重启 |
| `ge-ports` probe 死循环、`lan2/lan5` 不注册 | `phy13` 必须用 `ethernet-phy-ieee802.3-c22`（不能用 c45） |
| `bootcmd` 写了 `if … then … fi` 后卡 `=>` | 该 U-Boot 不支持 hush 的 `if`；`bootcmd` 只用 `;` 串联 |
| lan5 无链路 | 已修 DTS（ZX279051 @ MDIO0 0xd，2500base-x）；仍不通可把 `phy-mode` 改 `"sgmii"` 试 |
| 无线异常 | 确认 `wlan` 分区未动、`zte-wlan-caldata` 已装、`iw dev`、`dmesg | grep mt7996` |
| LED 不亮 | 确认 DTS 用的是 `gpio-leds`（`GPIO_ACTIVE_LOW`）而不是 PCA9535；`ls /sys/class/leds` |
