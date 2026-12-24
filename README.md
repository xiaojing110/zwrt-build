# ZWRT / MT798x 固件自动编译仓库

本仓库通过 GitHub Actions 自动编译固件并把产物发布到本仓库的 Releases。仓库只保存配置文件、编译流水线和说明文档，源码由流水线在每次构建时从上游拉取。

| 设备 | 编译源码 | 配置文件 | 工作流 | Release 标签 |
| --- | --- | --- | --- | --- |
| **ZTE ZXSLC SR1010 Max**（`zte_zxslc-sr1010-max`） | `fxfall/ZWRT`，`next` 分支 | `configs/my.config` | `build-zwrt.yml` / **Build ZWRT Firmware** | `zwrt-YYYYMMDD-<sha>` |
| **ZTE ZXHN F7005MV3**（`zte_f7005mv3`） | `fxfall/ZWRT`，`next` 分支 | `configs/f7005mv3.config` | `build-zwrt-f7005mv3.yml` / **Build ZWRT Firmware (F7005MV3)** | `zwrt-f7005mv3-YYYYMMDD-<sha>` |
| **ZTE ZXHN G7615**（`zte_g7615`） | `fxfall/ZWRT`，`next` 分支 | `configs/g7615.config` | `build-zwrt-g7615.yml` / **Build ZWRT Firmware (G7615)** | `zwrt-g7615-YYYYMMDD-<sha>` |
| **ZTE ZXEN G100L-17N5**（`zte_g100l-17n5`） | `xiaojing110/ZWRT`，`next` 分支 | `configs/g100l-17n5.config` | `build-zwrt-g100l-17n5.yml` / **Build ZWRT Firmware (G100L-17N5)** | `zwrt-g100l-17n5-YYYYMMDD-<sha>` |
| **ZTE ZXEN G100L-17N5**（原作者源） | `fxfall/ZWRT`，`next` 分支（缺板级文件自动兜底） | `configs/g100l-17n5.config` | `build-zwrt-g100l-17n5-upstream.yml` / **Build ZWRT Firmware (G100L-17N5, fxfall upstream)** | `zwrt-g100l-17n5-upstream-YYYYMMDD-<sha>` |
| **ZTE ZXEN G100L-17N5（最小编译）** | `fxfall/ZWRT`，`next` 分支（缺板级文件自动兜底） | `configs/g100l-17n5-min.config` | `build-zwrt-g100l-17n5-min.yml` / **Build ZWRT Firmware (G100L-17N5, minimal)** | `zwrt-g100l-17n5-min-YYYYMMDD-<sha>` |
| **CMCC RAX3000M**（`cmcc_rax3000m`，eMMC / NAND，DDR4） | `chasey-dev/immortalwrt-mt798x-rebase`，`25.12` 分支 | `configs/mt798x-rax3000m.config` | `build-mt798x.yml` / **Build MT798x Firmware (RAX3000M)** | `mt798x-25.12-YYYYMMDD-<sha>` |
| **测试798X-rax3000m**（CMCC RAX3000M） | `xiaojing110/immortalwrt-mt798x-rebase`，`25.12` 分支 | `configs/mt798x-rax3000m.config` | `build-test798x-rax3000m.yml` / **测试798X-rax3000m** | `test798x-rax3000m-YYYYMMDD-<sha>` |
| **SR1010 双槽 → Max 中转包** | 同 ZWRT | `configs/sr1010-max-migration.config`（极简，无插件） | `build-sr1010-migration.yml` / **Build SR1010 Transition Package** | `sr1010-transit` |

第三方软件源只用一个：`custom_pkgs` = [xiaojing110/package](https://github.com/xiaojing110/package)，它完整收录 PassWall 生态且版本较新（`luci-app-passwall` 26.12.13、`sing-box` 1.15.0-beta.1、`xray-core` 26.11.9、`mosdns` 5.3.4 + `luci-app-mosdns` 1.7.15 等）。`custom_pkgs` 没有的通用包（`haproxy`、`shadow-tls`、`unzip`、`lua`、`lyaml`）仍由 ZWRT 自带 feed 提供。各工作流都把 `custom_pkgs` 放在 `feeds.conf.default` **最前面**，同名包优先使用该仓库的最新版本，其余包回落到 ImmortalWrt / ZWRT 自带 feed。

`configs/my.config`、`configs/f7005mv3.config`、`configs/g7615.config` 与 `configs/mt798x-rax3000m.config` 目前都启用了 **mosdns**（`mosdns` + `luci-app-mosdns` + 中文包 + `geo2txt` / `v2ray-geoip` / `v2ray-geosite` 依赖）。mosdns 默认监听 5335，与 PassWall 的 `chinadns-ng` / `smartdns` 不冲突。

## 本次更新（G100L-17N5）

- 新增完整持久化镜像 `*-squashfs-sysupgrade.bin`：`KERNEL_SIZE := 16384k`，`kernel` 16 MiB @`0x4700000`、`ubi` 169 MiB @`0x5700000`（合并原 `rootfs2`+`osgi1`+`osgi2`+`plugin_data`），`IMAGES` 恢复默认
- 修复 `lan5`（SMAC3 / hw port 4）：PHY 改为实际硬件 **ZX279051 @ MDIO0 PHY 0xd**，`phy-mode = "2500base-x"`；`&mdio1` 保持 `disabled`，消除 `_phy_start_aneg -22` / `_phy_state_machine` 告警
- 首次持久化刷写需在 U-Boot 一次性设置：`setenv bootcmd 'mtd read kernel2 0x88000000 0 0x1000000; bootm 0x88000000#config-1'` + `saveenv`
- **持久化已实测**：initramfs 引导 → `ubiformat /dev/mtd7 -y`（清理原厂残留 UBI）→ `sysupgrade -n` → 改 `bootcmd` → 重启从 Flash 启动（`/dev/root` squashfs + `/dev/ubi0_1` overlay，`df -h /overlay` ≈ 94M）
- 刷机文档更新：新增 sysupgrade 刷写步骤、免拆升级、回原厂步骤（`backup-full` + 原布局 initramfs），见 [G100L-17N5 刷机教程](docs/flash-g100l-17n5.md)
- ⚠️ **刷机前一定要备份！！！ 一定要备份！！！ 一定要备份！！！**（整盘 `/dev/mtd0ro` 或全部分区，没有备份不要写 Flash）
- **LED 修复**：去掉误加的 PCA9535 节点，改用从原厂内核内存（`/proc/kcore`）提取的 `gpio-leds` 表：`LED_POWER=50`、`LED_PON=49`、`LED_LOS=27`、`LED_WAN=25`、`LED_25G_G=47`、`LED_LAN2=48`、`LAN_LED3=30`、`LAN_LED4=26`、`LED_PHONE1=29`、`LED_WLAN=1`、`LED_WPS_G=14`、`LED_USB=13`（低电平点亮）；同时删除与原厂冲突的 `txp-gpios = <&gpio2 2>`（gpio2.2 实际是 lan2 LED）

## 目录结构

```text
.
├── configs/
│   ├── my.config                      # ZTE ZXSLC SR1010 Max（ZWRT，含 PassWall）
│   ├── f7005mv3.config                # ZTE ZXHN F7005MV3（ZWRT，含 PassWall + mosdns）
│   ├── g7615.config                   # ZTE ZXHN G7615（ZWRT，含 PassWall + mosdns）
│   ├── g100l-17n5.config              # ZTE ZXEN G100L-17N5（ZWRT，含 PassWall + mosdns）
│   ├── g100l-17n5-min.config          # ZTE ZXEN G100L-17N5 最小编译（仅系统 + Wi-Fi 7）
│   ├── sr1010-max-migration.config    # 双槽 → Max 中转包专用（极简，仅 initramfs）
│   └── mt798x-rax3000m.config         # CMCC RAX3000M（基于 Y:\.config，另加 mosdns）
├── boards/
│   └── g100l-17n5/                    # G100L-17N5 板级兜底副本（源仓库缺失时复制）
│       ├── zx279133-zte-g100l-17n5.dts
│       └── zte_g100l-17n5.mk
├── .github/workflows/
│   ├── build-zwrt.yml                 # ZWRT 编译与发布
│   ├── build-zwrt-f7005mv3.yml        # ZWRT F7005MV3 编译与发布
│   ├── build-zwrt-g7615.yml           # ZWRT G7615 编译与发布
│   ├── build-zwrt-g100l-17n5.yml      # ZWRT G100L-17N5 编译与发布（xiaojing110 源）
│   ├── build-zwrt-g100l-17n5-upstream.yml # ZWRT G100L-17N5 编译与发布（fxfall 原作者源）
│   ├── build-zwrt-g100l-17n5-min.yml  # ZWRT G100L-17N5 最小编译（fxfall 源 + 保留 Wi-Fi）
│   ├── build-mt798x.yml               # ImmortalWrt MT798x 编译与发布
│   ├── build-test798x-rax3000m.yml    # 测试798X-rax3000m（xiaojing110 MT798x 仓库）
│   └── build-sr1010-migration.yml     # 双槽 → Max 的 initramfs-factory.bin 中转包
└── docs/
    ├── flash-sr1010-max.md            # SR1010 Max 刷机/升级教程
    ├── flash-g100l-17n5.md            # G100L-17N5 TTL + TFTP 刷机教程
    └── flash-rax3000m.md              # RAX3000M 刷机/恢复教程
```

## 使用方法

### 1. 准备 GitHub 仓库

1. 将本仓库提交并推送到你自己的 GitHub 仓库（公开或私有均可）。
2. 进入仓库 **Settings → Actions → General → Workflow permissions**，选择 **Read and write permissions**，否则工作流无法创建 Release。
3. 如果仓库是 Fork 而来，请确认 **Actions** 页已启用工作流。

### 2. 手动触发编译

进入 **Actions**，选择对应工作流，点击 **Run workflow**。

**ZTE ZXSLC SR1010 Max（ZWRT）**

| 输入项 | 建议值 | 说明 |
| --- | --- | --- |
| `config_file` | `configs/my.config` | 仓库内的配置文件路径 |
| `enable_ccache` | `true` | 启用 ccache 和 `dl` 缓存 |
| `all_kmods` | `false` | 需要自建 kmod 软件源时可设为 `true` |

**ZTE ZXHN F7005MV3（ZWRT）**

| 输入项 | 建议值 | 说明 |
| --- | --- | --- |
| `config_file` | `configs/f7005mv3.config` | 仓库内的配置文件路径 |
| `enable_ccache` | `true` | 启用 ccache 和 `dl` 缓存 |
| `all_kmods` | `false` | 需要自建 kmod 软件源时可设为 `true` |

**ZTE ZXHN G7615（ZWRT）**

| 输入项 | 建议值 | 说明 |
| --- | --- | --- |
| `config_file` | `configs/g7615.config` | 仓库内的配置文件路径 |
| `enable_ccache` | `true` | 启用 ccache 和 `dl` 缓存 |
| `all_kmods` | `false` | 需要自建 kmod 软件源时可设为 `true` |

> G7615 工作流当前包含上游 issue #348 的临时回退方案（R54）：保留 `next` 的 Kconfig / Makefile / MT7916 quirks，仅把 `242-pci-zx279133-pcie.patch` 中的 `pcie-zx279133.c` 驱动替换为 R47 OEM 4.19 对齐版本（ZX279132 `host_init` 早返回、不写 `CSR_INT_EN0..4`，使用 OEM `start_link`）。

**CMCC RAX3000M（ImmortalWrt MT798x）**

| 输入项 | 建议值 | 说明 |
| --- | --- | --- |
| `enable_ccache` | `true` | 启用 ccache 和 `dl` 缓存 |
| `all_kmods` | `false` | 需要自建 kmod 软件源时可设为 `true` |

MT798x 工作流固定使用 `configs/mt798x-rax3000m.config`，没有配置文件输入项，避免误用其他机型的配置。

**SR1010 双槽 → Max 中转包**

| 输入项 | 建议值 | 说明 |
| --- | --- | --- |
| `enable_ccache` | `true` | 复用主构建缓存 |

该工作流只产出一件事：把 Max 的极简 `initramfs.itb` 用 `sr1010-mkfw.py --dummy-rootfs` 打成原厂格式的 `initramfs-factory.bin`（`H_FS_SIZE=4096`）。它**不是**正式固件，只在“双槽 → Max”迁移时用于把设备引导到 Max 设备树，详见 [SR1010 Max 教程第 3 节](docs/flash-sr1010-max.md)。

### 3. 定时自动编译

- `build-zwrt.yml`（SR1010 Max）：`cron: "0 4 * * *"` → 每天**北京时间 12:00**。
- `build-zwrt-f7005mv3.yml`（F7005MV3）：`cron: "0 0,12 * * *"` → 每天**北京时间 08:00 与 20:00**。
- `build-zwrt-g7615.yml`（G7615）：`cron: "0 0,12 * * *"` → 每天**北京时间 08:00 与 20:00**。

GitHub 的 cron 固定按 **UTC** 解释，`04:00 UTC` 是北京时间 12:00，`00:00 / 12:00 UTC` 是北京时间 08:00 / 20:00。

定时触发时会先跑一个 `check` job 做上游比对，**只有上游有更新才真正编译**：

1. `git ls-remote` 取 `fxfall/ZWRT@next` 当前 HEAD 的前 7 位 sha；
2. 用 `gh release list` 找到最近一个对应机型的 Release（`zwrt-*` 或 `zwrt-f7005mv3-*`），从 tag 尾部取出 sha；
3. 两者相同 → `build=false`，`build` job 直接跳过（不浪费 Actions 分钟数）；不同或还没有任何 Release → 编译并发 Release。

手动 **Run workflow** 不受该判断影响，永远编译；想强制用上游同一 commit 重编一次，用手动触发即可。

需要注意几点：

- 定时任务只在**默认分支**上生效，且 GitHub 会对**连续 60 天无提交活动**的仓库自动暂停 schedule；长期不提交时进 Actions 页重新启用即可。
- 各工作流用各自的 concurrency 组，定时与手动不会同时跑。
- 跳过的原因会写进 run 的 Summary（`upstream` / `last release` / `reason`），不用翻日志。
- 目前 SR1010 Max 与 F7005MV3 工作流带定时；MT798x 与中转包工作流保持手动触发。

### 4. 下载固件

编译完成后进入仓库 **Releases**，下载对应标签下的产物。常规刷机请使用 `squashfs-sysupgrade` 镜像，`initramfs` / `recovery` 镜像用于首次引导或恢复，不要混用：

- ZWRT / SR1010 Max：
  - `immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-squashfs-sysupgrade.bin`
  - `immortalwrt-zte-zx279133-zte_zxslc-sr1010-max-initramfs.itb`
- MT798x / RAX3000M：
  - `immortalwrt-mediatek-filogic-cmcc_rax3000m-squashfs-sysupgrade.itb`
  - `immortalwrt-mediatek-filogic-cmcc_rax3000m-initramfs-recovery.itb`
  - 以及 Release 中附带的 eMMC / NAND U-Boot 预加载器、FIP 和 GPT 文件

每次发布的同级目录通常还包含 `sha256sums`。刷机前请先校验文件哈希，并确认下载的是对应机型的固件。

每个 Release 的说明里会自动附上：固件来源与配置、**后台地址 `http://10.0.0.1`**，以及上游仓库自上次 Release 以来的提交列表（含完整对比链接）；首次发布或上游历史变基时会给出手动对比链接。

### 5. 修改配置

- **ZWRT**：直接编辑 `configs/my.config`。按需增加 `CONFIG_PACKAGE_<包名>=y`；启用编译缓存时 `CONFIG_DEVEL=y` 和 `CONFIG_CCACHE=y` 必须同时存在。PassWall 及其依赖由 `build-zwrt.yml` 在编译时注入 `custom_pkgs` feed（ZWRT 自带 feed 缺少 `shadowsocksr-libev`，靠它提供）。`configs/my.config` 里的 PassWall 选项符号按新版写法（`INCLUDE_Geoview`）；旧版符号是 `INCLUDE_V2ray_Geoview`。
- **Go 工具链**：`custom_pkgs` 里的 `xray-core` 26.11.9 与 `sing-box` 1.15 的 `go.mod` 要求 Go ≥ 1.27，而 ZWRT 默认是 1.26 且 `GOTOOLCHAIN=local`。工作流的 **Patch Go packages to use Go 1.27** 步骤会把 `feeds/` 下所有 `PKG_BUILD_DEPENDS:=golang/host` 改成 `golang1.27/host`（feed 里自带 `golang1.27` = 1.27.4）。新增 Go 包时无需再改工作流。
- 注：`custom_pkgs` 的 `sing-box` 当前是 `1.15.0-beta.1`（beta）。若想用稳定版，把该 feed 换成官方 `passwall_packages` 即可，其它配置不用动。
- **不要开启 `INCLUDE_Shadowsocks_Rust_Client`**：`shadowsocks-rust` 会拉起 `rust/host` 工具链，编译体积和耗时极大，在 GitHub Actions 上很容易因磁盘或超时失败。需要 SS 系节点时用 `INCLUDE_ShadowsocksR_Libev_Client`（纯 C，开销小）。
- **F7005MV3 的 `rust` 使用 OpenWrt 官方 1.96.1**：ZWRT 锁定的 packages feed 里 `rust 1.96.0` 会尝试下载已失效的 `rust-dev/ci-llvm` 产物（404），导致 `package/feeds/packages/rust [host] failed to build`；`build-zwrt-f7005mv3.yml` 在 `feeds update` 后把 `feeds/packages/lang/rust` 替换为 OpenWrt 官方 `openwrt-25.12` 分支的 `lang/rust`（1.96.1，`llvm.download-ci-llvm=false`），因此 `shadowsocks-rust-sslocal/ssserver` 可以正常保留启用。
- **MT798x**：`configs/mt798x-rax3000m.config` 基于本地 `Y:\.config`，并额外开启了 `mosdns` / `luci-app-mosdns` / `luci-i18n-mosdns-zh-cn` / `geo2txt` / `v2ray-geoip` / `v2ray-geosite`（当前 SHA256：`1da61b06a8a688b1c618993ec2126c0dd950ef9cb1d0a291e5508bf9df5a5f51`）。GitHub Actions 无法访问本机 Y 盘，因此要更新配置时，请把新的 `Y:\.config` 复制覆盖到 `configs/mt798x-rax3000m.config`，再重新加上上述 mosdns 几行并提交。`custom_pkgs` 在 feed 列表最前面，PassWall / sing-box / xray / mosdns 等均优先使用该仓库版本；PassWall 选项符号使用新版的 `INCLUDE_Geoview`。

**默认后台地址**：两个固件的首次启动 LAN IP 都已改为 `10.0.0.1`（工作流会修改 `package/base-files/files/bin/config_generate`，并同步了 `CONFIG_TARGET_PREINIT_IP`），避免与光猫常用的 `192.168.1.1` 冲突。`config_generate` 里其他接口的默认网段也同步改为 `10.0.x.1`（`ipad=${ipaddr:-"10.0.$((addr_offset++)).1"}`）。升级时若选择保留原有配置，LAN IP 不会被强制覆盖；全新刷机或恢复默认配置后使用 `http://10.0.0.1`。
- 不要把宽带账号、订阅地址、Wi-Fi 密码、私钥等敏感信息提交到仓库。

### 6. 编译缓存与耗时

- 各工作流使用各自的缓存前缀：SR1010 Max 用 `zwrt-ccache-*`，F7005MV3 用 `zwrt-f7005mv3-ccache-*`，G7615 用 `zwrt-g7615-ccache-*`，G100L-17N5 三个工作流共用 `zwrt-g100l-17n5-ccache-*`，中转包用 `zwrt-transit-*`；MT798x 工作流使用 `mt798x-ccache-*` / `mt798x-test-ccache-*`。缓存内容包括 `.ccache` 和 `dl`。
- 各工作流使用各自的 `concurrency` 并发组，互不影响。
- 首次编译未命中缓存通常需要约 45–90 分钟，后续命中缓存会明显加快。工作流超时设置为 300 分钟。
- 缓存容量上限设置为 2G，避免占满 GitHub 仓库的 10 GB 缓存总额。需要排查问题时，可用 `enable_ccache=false` 关闭缓存；
- `all_kmods=true` 会把所有内核模块编译为模块并额外打包，适合自建与当前固件 `vermagic` 匹配的 kmod 源，但会明显增加编译时间。

## 刷机教程

- [ZTE ZXSLC SR1010 Max 刷机与升级](docs/flash-sr1010-max.md)
- [ZTE ZXEN G100L-17N5 TTL + TFTP 刷机教程](docs/flash-g100l-17n5.md)
- [CMCC RAX3000M 刷机与恢复](docs/flash-rax3000m.md)

刷机前请务必阅读对应教程。几个最重要的安全红线：

- G100L-17N5 现同时产出 `initramfs.itb`（TFTP 内存引导）与 `squashfs-sysupgrade.bin`（持久化刷写）；持久化布局为 `kernel` 16 MiB @`0x4700000` + `ubi` 169 MiB @`0x5700000`，首次刷写需在 U-Boot 改 `bootcmd` 为 `mtd read kernel2 0x88000000 0 0x1000000; bootm 0x88000000#config-1`；`mtd0..mtd5` 与槽 A 不写，刷前必须完成 `backup-full` 备份。

- SR1010 Max 是合并后的单槽布局，从 SR1010 双槽版切换到 Max 是单向操作，切换前必须完整备份原厂只读分区和双槽 MTD 分区。
- SR1010 Max 固件只能用于 `zte_zxslc-sr1010-max`，不要用于标准 SR1010 双槽版。
- RAX3000M 首次安装会替换原厂 U-Boot，eMMC 与 NAND 的 BL2/FIP 文件不能混用；本配置的预加载器为 DDR4 版本，面向 `cmcc_rax3000m`，不要用于 RAX3000Me、DDR3 版本或其他 profile。
- 刷机过程中保持稳定供电，不要在写入或重启时断电。

## 开源引用与致谢

本仓库的流水线和文档基于以下开源项目与社区资料整理：

- **ZWRT**（`fxfall/ZWRT`）：ZTE ZX279133 / ZX279132 的 ImmortalWrt 适配与固件源码；本仓库的编译配置和 SR1010 Max 刷机说明参考了 [ZWRT README](https://github.com/fxfall/ZWRT/blob/next/README.md)、[SR1010 / SR1010 Max 刷机文档](https://github.com/fxfall/ZWRT/blob/next/docs/ttl-flash-sr1010.md) 以及 [Issue #269 的 GitHub Actions 教程](https://github.com/fxfall/ZWRT/issues/269)。
- **chasey-dev/immortalwrt-mt798x-rebase**：MT798x 编译源码，基于 ImmortalWrt 25.12 并引入 MTK OpenWrt Feeds 补丁：[仓库地址](https://github.com/chasey-dev/immortalwrt-mt798x-rebase)。
- **ImmortalWrt / OpenWrt**：构建系统、packages、LuCI 和 U-Boot 支持：[ImmortalWrt](https://github.com/immortalwrt/immortalwrt)、[OpenWrt](https://github.com/openwrt/openwrt)。RAX3000M 的设备资料和首次安装说明参考了 [OpenWrt Wiki: CMCC RAX3000M](https://openwrt.org/toh/cmcc/rax3000m) 与 [OpenWrt PR #13513](https://github.com/openwrt/openwrt/pull/13513)。
- **MTK OpenWrt Feeds**：联发科平台补丁与驱动来源，chasey-dev 仓库在其 README 中列出了对应提交：[mtk-openwrt-feeds](https://github.com/mediatek/mtk-openwrt-feeds)。
- **PassWall**：透明代理 LuCI 应用及其依赖：[Openwrt-Passwall/openwrt-passwall](https://github.com/Openwrt-Passwall/openwrt-passwall)、[openwrt-passwall-packages](https://github.com/Openwrt-Passwall/openwrt-passwall-packages)，项目遵循 GPL-3.0。
- **GitHub Actions**：工作流使用 [actions/checkout](https://github.com/actions/checkout)、[actions/cache](https://github.com/actions/cache) 和 [softprops/action-gh-release](https://github.com/softprops/action-gh-release)。

以上上游项目的源码、二进制和文档分别遵循其仓库中的许可证（例如 GPL-2.0、GPL-3.0 等）；本仓库仅保存编译配置、工作流和说明文档。刷机步骤整理自上列开源文档，如与上游最新说明不一致，请以上游为准。

## 常见问题

- **工作流无法创建 Release**：检查 **Settings → Actions → General → Workflow permissions** 是否为 **Read and write permissions**。
- **编译失败**：失败时工作流会打印 `::error::` 注解，指出出错阶段和关键错误行，并上传 `zwrt-build-logs` / `mt798x-build-logs` 日志附件（保留 7 天）。下载该 artifact 后搜索 `Error 2`、`No space left`、`missing dependencies` 即可定位。上游源码、feed 或软件包更新都可能导致短暂不兼容。
- **`xray-core ... requires go >= 1.27`**：ZWRT 的 packages feed 默认 Go 是 1.26.x 且 `GOTOOLCHAIN=local`，而 PassWall 的 `xray-core 26.11.9` 的 `go.mod` 要求 Go ≥ 1.27，会直接中断编译。工作流里的 **Patch xray-core to use Go 1.27** 步骤会把 `feeds/passwall_packages/xray-core/Makefile` 的 `PKG_BUILD_DEPENDS:=golang/host` 改成 `golang1.27/host`（feeds 里已经带了 `golang1.27`，会顺带构建对应 host 工具链）。如果该步报告 `not found` 或 `unexpected PKG_BUILD_DEPENDS`，说明上游 Makefile 结构变了；临时规避办法是在 `configs/my.config` 里把 `CONFIG_PACKAGE_luci-app-passwall_INCLUDE_Xray` 关掉，只用 Sing-Box 作为代理核心。
- **MT798x 构建特别慢或失败**：`configs/mt798x-rax3000m.config` 里启用了 `CONFIG_PACKAGE_shadowsocks-rust-ssserver=y`，它同样会构建 `rust/host`。如果不需要 SS 服务端，建议改成 `# CONFIG_PACKAGE_shadowsocks-rust-ssserver is not set` 后再编译。
- **MT798x 内核补丁报 `Hunk #1 FAILED ... (different line endings)`**：上游刷新 `target/linux/mediatek/patches-6.12` 时，可能把补丁里新建文件的内容以 CRLF 换行写入（例如 `999-ephy-as21xxx-01` 新建的 `as21xxx.h`），而后续补丁（`999-ephy-as21xxx-02`）按 LF 删除该文件，Linux 下 `patch` 会因换行符不一致直接失败。两个 MT798x 工作流在克隆上游后都有 **Normalize kernel patch line endings** 步骤，会把 mediatek 补丁统一转为 LF 再编译；如果该步报 `CRLF still present`，说明有新补丁格式异常，需要检查上游。
- **连续两次编译很慢**：确认 `enable_ccache=true`，并尽量保持 `configs/` 不变以复用缓存。
- **Release 中找不到 PassWall**：ZWRT 构建检查 `CONFIG_PACKAGE_luci-app-passwall=y`；MT798x 的配置本身来自 `Y:\.config`，请确认该配置中仍保留 PassWall 选项。
- **不知道下载哪个文件**：按 [SR1010 Max](docs/flash-sr1010-max.md) 或 [RAX3000M](docs/flash-rax3000m.md) 教程中的文件名对应关系选择。
