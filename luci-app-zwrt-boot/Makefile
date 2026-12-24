# SPDX-License-Identifier: GPL-2.0-only

include $(TOPDIR)/rules.mk

LUCI_TITLE:=LuCI page to switch U-Boot bootcmd (ZWRT / stock) on ZTE G100L-17N5
LUCI_DEPENDS:=+luci-base @TARGET_zte_zx279133_DEVICE_zte_g100l-17n5
LUCI_PKGARCH:=all

PKG_RELEASE:=1
PKG_LICENSE:=GPL-2.0-only

include $(TOPDIR)/feeds/luci/luci.mk

# call BuildPackage - OpenWrt buildroot signature
