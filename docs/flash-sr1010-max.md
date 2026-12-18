# ZTE ZXSLC SR1010 Max 刷机与升级

本文对应本仓库 `configs/my.config` 编译出的 ZWRT 固件（Target：`zte/zx279133`，Profile：`zte_zxslc-sr1010-max`）。

> **风险提示**
> - 仅适用于 **ZTE ZXSLC SR1010 Max**（合并分区单槽版）。
> - 不要刷入标准 SR1010 双槽版的固件，也不要把 Max 固件刷到标准 SR1010 双槽版。
> - SR1010 Max 采用单槽布局，没有双槽 A/B 回退；刷写过程中断电可能导致无法启动。
> - 从 SR1010 双槽布局切换到 Max 是单向操作，切换前必须完整备份原厂只读分区与双槽 MTD 分区。

## 1. 下载与校验

在仓库 **Releases** 中找到 `zwrt-YYYYMMDD-<sha>` 标签，下载以下文件：

- 常规升级包：`immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-squashfs-sysupgrade.bin`
- 内存运行包（首次引导、调试或救砖）：`immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-initramfs.itb`
- 校验文件：`sha256sums`

Linux / macOS 下校验：

```bash
sha256sum -c sha256sums
```

Windows 下可使用：

```powershell
certutil -hashfile immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-squashfs-sysupgrade.bin SHA256
```

校验值应与 `sha256sums` 中对应文件一致。`initramfs.itb` 是内存运行镜像，不要当作常规升级包使用。

## 2. 已运行 SR1010 Max 的常规升级

适用于当前已经运行 ZWRT / ImmortalWrt 的 SR1010 Max 设备。平台的 `sysupgrade` 脚本会检查镜像格式，并拒绝标准 SR1010 双槽包或原厂升级包。

1. 在 LuCI 的 **系统 → 备份/升级** 页面生成一份配置备份，并保存到电脑。
2. 确认设备供电稳定，下载并校验 `...-max-squashfs-sysupgrade.bin`。
3. 在 LuCI 的 **系统 → 备份/升级 → 刷写新固件** 页面上传该升级包，确认后开始刷写。
4. 刷写完成后设备会自动重启。等待数分钟，不要断电。

也可以通过 SSH 升级：

```bash
scp immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-squashfs-sysupgrade.bin root@192.168.1.1:/tmp/
ssh root@192.168.1.1
sysupgrade -v /tmp/immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-squashfs-sysupgrade.bin
```

需要清空配置时使用：

```bash
sysupgrade -n /tmp/immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-squashfs-sysupgrade.bin
```

默认管理地址为 `http://192.168.1.1`。首次登录后请立即设置 root 密码。

## 3. 从 SR1010 双槽版迁移到 Max

SR1010 Max 会把原厂双槽的 `firmware-slot1 + firmware-slot2 + Plugin` 共 122 MiB 合并重划为：

- `kernel`：16 MiB，起始偏移 `0x00600000`
- `ubi`：106 MiB，起始偏移 `0x01600000`（`ubi0:rootfs` + `ubi0:rootfs_data`）

迁移完成后，`platform.sh` 会拒绝直接刷回双槽布局或原厂升级包。要回到双槽布局只能恢复事先备份的 MTD 分区。

**不能在双槽系统里直接 `sysupgrade` Max 包**：双槽板型（`zte,zx279133-sr1010`）的 `platform_do_upgrade` 调用的是 `zte-fwslot flash`，只接受原厂格式的双槽包（`99999999…` 魔数 + 512 B 头），而 Max 的 `squashfs-sysupgrade.bin` 是 `sysupgrade-tar`，会在校验阶段被拒绝。同理，Max 系统也会永久拒绝双槽包。

布局本身写在设备树里（`zx279133-sr1010-max.dts` 删掉 `firmware-slot1/slot2/Plugin`，换成 `kernel` + `ubi`），所以切换的前提是**让设备先跑起 Max 的设备树**。

### 方式一：用“中转包” `initramfs-factory.bin`（推荐，免 TTL）

上游在 `79f58daf`（2026-12-02）之前，Max 设备定义里带 `ARTIFACTS := initramfs-factory.bin`，构建宏 `Build/sr1010-initramfs-factory` 用 `sr1010-mkfw.py --dummy-rootfs` 把 Max 的 `initramfs.itb` 打成**原厂格式包**：附加 4 KiB 的 `hsqs` 桩后 `H_FS_SIZE=4096 ≠ 0`，于是它是“合法双槽包”，能被双槽的 `zte-fwslot check/flash` 接受。该产物后来因为“带插件后 initramfs 超过 41 MiB 槽位上限”被移除。

本仓库用 `.github/workflows/build-sr1010-migration.yml` + `configs/sr1010-max-migration.config`（极简、不带插件）把它重新生成出来。运行该工作流后从 Release `sr1010-transit` 或 artifact 下载 `initramfs-factory.bin`，在**双槽 ZWRT** 上执行：

```bash
scp initramfs-factory.bin root@192.168.1.1:/tmp/
ssh root@192.168.1.1
sysupgrade -v /tmp/initramfs-factory.bin     # 写入另一个槽，当前槽/原厂槽不受影响
```

重启后会从新槽启动到 **Max 设备树的内存系统**（只跑在 RAM，不写布局）。先确认：

```bash
cat /proc/mtd      # 必须出现 kernel 和 ubi 两个分区
```

再用 Max 正式包完成切换：

```bash
sysupgrade -n /tmp/immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-squashfs-sysupgrade.bin
```

由 `zte-fwslot flash-single` 写 `kernel` 槽、`nand_do_upgrade` 建 `ubi0:rootfs` + `ubi0:rootfs_data`。

### 方式二：TTL + TFTP 引导 Max initramfs

1. **完整备份**（见下）。
2. 用 TTL + TFTP 引导 Max 的 `immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-initramfs.itb`（内存运行，不写 flash）。
3. 进入 initramfs 后确认 `cat /proc/mtd` 出现 `kernel` 和 `ubi`；如果仍然只有 `firmware-slot1/2`、`Plugin`，说明没进 Max 设备树，**不要继续**。
4. 执行 `sysupgrade -n /tmp/immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-squashfs-sysupgrade.bin`。
5. 重启验证；此后只能用 Max 包升级。

> 原厂 zxboot 的 TFTP 引导命令上游尚未实机验证（见第 4 节），方式二第 2 步可能需要先 `help` / `bdinfo` 确认可用命令。没有 TTL 或编程器兜底时优先用方式一。

迁移前必须在**双槽 ZWRT** 环境下完成完整备份，包括原厂只读分区和双槽 MTD 分区。可先在 SSH 中确认分区表：

```bash
cat /proc/mtd
```

然后在设备上备份各分区（将 `N` 替换为实际分区号），并把备份文件复制到电脑保存：

```bash
mkdir -p /tmp/mtd-backup
dd if=/dev/mtdN of=/tmp/mtd-backup/mtdN.bin
```

> **重要**
> 布局切换涉及启动槽和分区重写，不属于普通的 `sysupgrade` 操作。请按 [fxfall/ZWRT 的 SR1010 / SR1010 Max 刷机文档](https://github.com/fxfall/ZWRT/blob/next/docs/ttl-flash-sr1010.md) 和上游发布说明执行，并确保具备 TTL 串口或编程器恢复手段。本文档不提供未经验证的自动布局转换脚本。
>
> 如果设备已经是 SR1010 Max，直接使用第 2 节的常规升级步骤即可。

## 4. TTL 与救砖注意事项

SR1010 系列串口参数：

| 参数 | 值 |
| --- | --- |
| 波特率 / 数据位 / 停止位 / 校验 | `115200 8N1` |
| 流控 | None |
| 电平 | 3.3V，仅接 TX / RX / GND，**禁止接 VCC** |

上游文档说明，原厂 U-Boot 的 `unlock` / TFTP 救砖命令尚未在实机完整验证。**不要直接套用其他中兴光猫机型的 `tftpboot`、`nand` 或 `mtd` 擦写命令**。如果设备无法启动，应优先使用事先备份的 MTD 镜像，通过编程器或测试夹具恢复。

以下原厂只读分区严禁擦除或覆盖：

| 分区名 | 起始偏移 | 大小 | 说明 |
| --- | --- | --- | --- |
| `bootloader` (`mtd0`) | `0x00000000` | 1 MiB | 原厂引导程序 |
| `tags` (`mtd1`) | `0x00100000` | 1 MiB | 机身标识 / MAC / 参数标签 |
| `usercfg` (`mtd2`) | `0x00200000` | 2 MiB | 原厂用户配置区 |
| `defcfg` (`mtd3`) | `0x00400000` | 2 MiB | 原厂默认配置区 |

## 5. 恢复原厂（已刷且已备份）

先确认当前是哪种布局，两种布局的恢复方式完全不同。

### 情形 A：刷的是双槽版 `zte_zxslc-sr1010`

原厂固件从未被覆盖，仍在另一个槽里，**不需要回写任何备份**：

```bash
zte-fwslot info          # 查看两个槽的版本 / 序列号
zte-fwslot switch        # 校验并切换到另一个槽（原厂槽）
reboot
```

LuCI 里也有对应的 `luci-app-zte-fwslot` 页面。切回原厂后，想再次用 ZWRT 就重复一次原厂 Web「本地升级」即可。

### 情形 B：已经刷成 Max（合并单槽）

Max 只改写了 `0x00600000..0x08000000` 这 122 MiB：

| 原厂分区 | 偏移 | 大小 | Max 布局下的归属 |
| --- | --- | --- | --- |
| `firmware-slot1` | `0x00600000` | 41 MiB (`0x2900000`) | `kernel` 前 16 MiB + `ubi` 头 25 MiB |
| `firmware-slot2` | `0x02f00000` | 41 MiB (`0x2900000`) | `ubi` 偏移 `0x1900000` |
| `Plugin` | `0x05800000` | 40 MiB (`0x2800000`) | `ubi` 偏移 `0x4200000` |

**`bootloader` / `tags` / `usercfg` / `defcfg`（`0x0..0x600000`，共 6 MiB）在 Max 下完全没动**，不要擦除、不需要恢复。

因为 Max 的 DTS 不再暴露 `firmware-slot1/2`、`Plugin` 这三个分区名，`mtd write <分区名>` 已经不可用，只能按下列方式之一恢复（按推荐度排序）：

1. **RAM 里启动双槽版 initramfs（推荐）**：用 `zte_zxslc-sr1010` profile 编译出的 `immortalwrt-zte-zx279133-zte_zxslc-sr1010-initramfs.itb`，通过串口/TFTP 在内存中启动。此时 `/proc/mtd` 会恢复成 `firmware-slot1` / `firmware-slot2` / `Plugin`，再按名字写回备份：

   ```bash
   mtd erase firmware-slot1 && mtd write /tmp/mtd-backup/slot1.bin firmware-slot1
   mtd erase firmware-slot2 && mtd write /tmp/mtd-backup/slot2.bin firmware-slot2
   mtd erase Plugin         && mtd write /tmp/mtd-backup/plugin.bin Plugin
   reboot
   ```

2. **SPI-NAND 编程器 / 测试夹具整片写回**：直接写回事先做的 128 MiB 全盘镜像（或至少 `0x00600000..0x08000000` 这 122 MiB）。这是上游文档对严重故障的推荐做法，不需要设备能启动。

3. **在当前 Max 系统里按绝对偏移写回**（最后手段，风险最高）：需要先 `ubidetach` 分离 UBI，再清空 `kernel`(16 MiB) 与 `ubi`(106 MiB) 两个 MTD，然后把 `slot1 + slot2 + Plugin` 拼成 122 MiB 连续镜像按偏移写入（`slot1` 头部 16 MiB → `kernel`，其余 25 MiB → `ubi` 偏移 0；`slot2` → `ubi` 偏移 `0x1900000`；`Plugin` → `ubi` 偏移 `0x4200000`）。偏移算错或擦除顺序不对会直接变砖，没有串口/编程器兜底时不要走这条路。

恢复完成后第一次启动只接 LAN，确认能进原厂管理界面再联网。若之后还想用 ZWRT，从原厂 Web「本地升级」重新刷双槽版即可。

## 6. 参考

- [fxfall/ZWRT — SR1010 / SR1010 Max 刷机与 TTL 说明](https://github.com/fxfall/ZWRT/blob/next/docs/ttl-flash-sr1010.md)
- [fxfall/ZWRT — 项目 README](https://github.com/fxfall/ZWRT/blob/next/README.md)
- [fxfall/ZWRT Issue #269 — GitHub Actions 编译教程](https://github.com/fxfall/ZWRT/issues/269)
- [OpenWrt — sysupgrade 文档](https://openwrt.org/docs/guide-user/installation/sysupgrade)
