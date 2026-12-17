# CMCC RAX3000M 刷机与恢复（ImmortalWrt MT798x）

本文对应本仓库 `configs/mt798x-rax3000m.config` 编译出的固件（Target：`mediatek/filogic`，Profile：`cmcc_rax3000m`）。

> **风险提示**
> - 仅适用于 **CMCC RAX3000M**（MT7981B，512 MiB RAM，eMMC 或 128 MiB SPI-NAND，DDR4）。不要用于 RAX3000Me 等其他 profile。
> - 本 profile 会使用 OpenWrt U-Boot 布局。首次从原厂固件安装时，需要替换原厂 BL2 与 FIP（U-Boot），操作错误会导致无法启动。
> - **eMMC 和 NAND 的预加载器 / FIP 文件不能混用**。刷写前必须确认自己的存储类型。
> - 刷机前先备份 `factory` 等关键分区；全程保持稳定供电。
> - 首次安装步骤整理自 OpenWrt 上游 [PR #13513](https://github.com/openwrt/openwrt/pull/13513) 与 [OpenWrt Wiki](https://openwrt.org/toh/cmcc/rax3000m)。如果上游文档或你的固件分区布局已经变化，请以上游最新说明为准。

## 1. 确认硬件版本

先确认设备使用的是 eMMC 还是 SPI-NAND，以及是否为 RAX3000M 的 DDR4 版本。本配置生成的 `emmc-preloader.bin` / `nand-preloader.bin` 按 DDR4 构建；如果设备是 DDR3 或无法确认 DDR 规格，请勿使用这些 U-Boot 文件：

- 原厂标签：上游资料中，标签含 `CH EC` 的通常为 eMMC 版本，含 `CH` 的为 NAND 版本。
- 进入系统后可检查：

```bash
ls /dev/mmcblk0
cat /proc/mtd
```

存在 `/dev/mmcblk0` 表示 eMMC；否则通常是 SPI-NAND。RAX3000Me 是独立 profile，本仓库的配置不适用于它。

## 2. 下载 Release 产物

在仓库 **Releases** 中找到 `mt798x-25.12-YYYYMMDD-<sha>` 标签，下载对应文件：

- 常规升级：`immortalwrt-mediatek-filogic-cmcc_rax3000m-squashfs-sysupgrade.itb`
- 恢复 / TFTP 引导：`immortalwrt-mediatek-filogic-cmcc_rax3000m-initramfs-recovery.itb`
- eMMC 首次安装：
  - `immortalwrt-mediatek-filogic-cmcc_rax3000m-emmc-gpt.bin`
  - `immortalwrt-mediatek-filogic-cmcc_rax3000m-emmc-preloader.bin`
  - `immortalwrt-mediatek-filogic-cmcc_rax3000m-emmc-bl31-uboot.fip`
- NAND 首次安装：
  - `immortalwrt-mediatek-filogic-cmcc_rax3000m-nand-preloader.bin`
  - `immortalwrt-mediatek-filogic-cmcc_rax3000m-nand-bl31-uboot.fip`
- 校验文件：`sha256sums`

实际文件名以 Release 中的列表为准。刷机前先校验哈希。

## 3. 已安装 OpenWrt U-Boot 布局：常规升级

如果设备已经运行使用本仓库 profile 的 OpenWrt / ImmortalWrt，并且 U-Boot 已经是 OpenWrt U-Boot 布局，常规升级非常简单：

1. 在 LuCI **系统 → 备份/升级** 生成配置备份。
2. 上传 `...-squashfs-sysupgrade.itb`，按页面提示刷写并等待重启。
3. 或在 SSH 中执行：

```bash
scp immortalwrt-mediatek-filogic-cmcc_rax3000m-squashfs-sysupgrade.itb root@192.168.1.1:/tmp/
ssh root@192.168.1.1
sysupgrade -v /tmp/immortalwrt-mediatek-filogic-cmcc_rax3000m-squashfs-sysupgrade.itb
```

需要清空配置时使用 `sysupgrade -n`。

> `initramfs-recovery.itb` 用于 TFTP 启动恢复，不作为常规升级包上传。
>
> 如果设备当前是原厂固件或其他 U-Boot / 分区布局，请勿直接按本节升级，先阅读第 5 节。

默认管理地址为 `http://192.168.1.1`，首次登录后请立即设置 root 密码。

## 4. TFTP 恢复模式

OpenWrt U-Boot 布局自带 TFTP 恢复。以下步骤要求设备已经安装 OpenWrt U-Boot（原厂 U-Boot 不能直接套用）：

1. 用网线将电脑连接到路由器的 LAN 口。
2. 将电脑有线网卡设置为静态 IP：
   - IP 地址：`192.168.1.254`
   - 子网掩码：`255.255.255.0`
   - 默认网关：`192.168.1.1`
3. 在电脑开启 TFTP 服务（Windows 可用 Tftpd64，Linux / macOS 可用 `tftpd` 或 `dnsmasq --enable-tftp`），并临时关闭本机防火墙或放行 UDP 69。
4. 将 `immortalwrt-mediatek-filogic-cmcc_rax3000m-initramfs-recovery.itb` 放到 TFTP 根目录，文件名必须保持为：

```text
immortalwrt-mediatek-filogic-cmcc_rax3000m-initramfs-recovery.itb
```

5. 路由器断电，按住 Reset 键再通电，约 10 秒后松开；或在串口 U-Boot 菜单中选择 `Boot system via TFTP`。
6. U-Boot 会通过 TFTP 加载并启动 initramfs。进入系统后，把 `...-squashfs-sysupgrade.itb` 传到 `/tmp/` 并执行：

```bash
sysupgrade -n /tmp/immortalwrt-mediatek-filogic-cmcc_rax3000m-squashfs-sysupgrade.itb
```

串口参数为 `115200 8N1`，电平 3.3V。

## 5. 首次安装：替换原厂 BL2 / FIP

只有从原厂固件或其他 U-Boot 布局首次迁移到本 profile 时才需要本节操作。执行前请先阅读 [OpenWrt Wiki](https://openwrt.org/toh/cmcc/rax3000m) 和 [PR #13513](https://github.com/openwrt/openwrt/pull/13513)，并确保能承担刷坏引导的风险。

### 5.1 在原厂系统中获取 SSH 并备份

上游 PR 给出的原厂 SSH 开启方式（不同原厂固件版本可能有差异）：

1. 登录原厂 Web 管理界面，导出配置文件。
2. 在 Linux / WSL 下解包（首次解包后可继续修改）：

   ```bash
   tar -zxf cfg_export_config_file.conf
   ```

3. 编辑 `etc/config/dropbear`，把 `enable` 设置为 `1`。
4. 编辑 `etc/shadow`，去掉 root 密码哈希，使 root 可以使用空密码登录（示例：`root::19523:0:99999:7:::`）。
5. 重新打包并上传恢复：

   ```bash
   tar -zcf cfg_export_config_file.conf etc/
   ```

6. 通过 SSH 登录后，先备份所有重要分区。至少需要备份 `factory` 分区；eMMC 版本可忽略 `data` 分区。

```bash
cat /proc/mtd
# NAND：找到 factory / Factory 对应的 mtdN
dd if=/dev/mtdN of=/tmp/factory.bin

cat /proc/partitions
# eMMC：找到 factory 对应的 mmcblk0pN
dd if=/dev/mmcblk0pN of=/tmp/factory.bin
```

把备份文件复制到电脑并妥善保存。

### 5.2 eMMC 版本写入 GPT、BL2、FIP

确认设备为 eMMC 后，在 SSH 中执行以下命令（以下路径为 Release 文件，`of=` 参数请再次核对）：

```bash
dd if=immortalwrt-mediatek-filogic-cmcc_rax3000m-emmc-gpt.bin of=/dev/mmcblk0 bs=512 seek=0 count=34 conv=fsync

echo 0 > /sys/block/mmcblk0boot0/force_ro
dd if=/dev/zero of=/dev/mmcblk0boot0 bs=512 count=8192 conv=fsync
dd if=immortalwrt-mediatek-filogic-cmcc_rax3000m-emmc-preloader.bin of=/dev/mmcblk0boot0 bs=512 conv=fsync

dd if=/dev/zero of=/dev/mmcblk0 bs=512 seek=13312 count=8192 conv=fsync
dd if=immortalwrt-mediatek-filogic-cmcc_rax3000m-emmc-bl31-uboot.fip of=/dev/mmcblk0 bs=512 seek=13312 conv=fsync
sync
```

### 5.3 NAND 版本写入 BL2、FIP

确认设备为 NAND 后，在 SSH 中执行。分区名以 `cat /proc/mtd` 的实际输出为准（原厂常见为 `BL2` / `FIP`）：

```bash
mtd erase <BL2 分区名>
mtd write immortalwrt-mediatek-filogic-cmcc_rax3000m-nand-preloader.bin <BL2 分区名>
mtd erase <FIP 分区名>
mtd write immortalwrt-mediatek-filogic-cmcc_rax3000m-nand-bl31-uboot.fip <FIP 分区名>
```

不要将 eMMC 的 `emmc-gpt.bin`、`emmc-preloader.bin` 或 `emmc-bl31-uboot.fip` 写入 NAND 设备。

### 5.4 TFTP 引导并安装正式固件

写入新的 BL2 / FIP 后，按第 4 节配置电脑 IP（`192.168.1.254/24`）和 TFTP 服务，将 `immortalwrt-mediatek-filogic-cmcc_rax3000m-initramfs-recovery.itb` 放到 TFTP 根目录，然后按第 4 节启动恢复系统。

进入 initramfs 后，将 `...-squashfs-sysupgrade.itb` 传到 `/tmp/`，执行：

```bash
sysupgrade -n /tmp/immortalwrt-mediatek-filogic-cmcc_rax3000m-squashfs-sysupgrade.itb
```

如果 NAND 版本在首次升级时提示 UBI 卷异常，按上游 PR #13513 的说明，在 initramfs 中先确认 `cat /proc/mtd` 的 `ubi` 分区号并清理 UBI 卷，再重新执行 `sysupgrade -n`；不确定时不要继续，避免破坏 `factory` 等关键分区。

## 6. 参考

- [OpenWrt Wiki — CMCC RAX3000M](https://openwrt.org/toh/cmcc/rax3000m)
- [OpenWrt PR #13513 — mediatek: add CMCC RAX3000M support](https://github.com/openwrt/openwrt/pull/13513)
- [OpenWrt PR #24575 — mediatek: cmcc rax3000m: add all-in-UBI layout](https://github.com/openwrt/openwrt/pull/24575)
- [chasey-dev/immortalwrt-mt798x-rebase](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)
- [OpenWrt — sysupgrade 文档](https://openwrt.org/docs/guide-user/installation/sysupgrade)
