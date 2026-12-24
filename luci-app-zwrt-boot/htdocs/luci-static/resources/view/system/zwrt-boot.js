/*************************************************************************
 * Copyright (C) 2026 ZWRT
 * SPDX-License-Identifier: GPL-2.0-only
 *************************************************************************/

'use strict';
'require view';
'require rpc';
'require ui';

var callStatus = rpc.declare({
	object: 'luci.zwrt-boot',
	method: 'status',
	expect: { '': {} }
});

var callSwitch = rpc.declare({
	object: 'luci.zwrt-boot',
	method: 'switch',
	params: [ 'target', 'reboot' ],
	expect: { '': {} }
});

var callBackup = rpc.declare({
	object: 'luci.zwrt-boot',
	method: 'backup',
	expect: { '': {} }
});

return view.extend({
	load: function() {
		return callStatus().catch(function(err) {
			return { error: (err && err.message) ? err.message : String(err || _('不支持的设备')) };
		});
	},

	render: function(info) {
		var cur = info.target || 'unknown';
		var cmd = info.bootcmd || '';

		var body = [
			E('h2', _('启动切换')),
			E('p', _('无需串口线或拆机即可切换 U-Boot 启动命令。槽 A（原厂 kernel1/rootfs1 @ 0x1700000）未被 ZWRT 覆盖，因此切回原厂可直接启动原版固件。'))
		];

		if (info.error) {
			body.push(E('p', { 'class': 'alert-message warning' }, _('无法读取 U-Boot 环境变量：%s').format(info.error)));
			return E('div', { 'class': 'cbi-section' }, body);
		}

		body.push(E('div', { 'class': 'cbi-section-node' }, [
			E('div', { 'class': 'cbi-value' }, [
				E('label', { 'class': 'cbi-value-title' }, _('当前启动目标')),
				E('div', { 'class': 'cbi-value-field' }, [
					E('strong', { 'class': cur === 'zwrt' ? 'text-success' : 'text-warning' },
						cur === 'zwrt' ? _('ZWRT（kernel2 @ 0x4700000）') :
						cur === 'stock' ? _('原厂系统（zxboot，槽 A @ 0x1700000）') : _('自定义'))
				])
			]),
			E('div', { 'class': 'cbi-value' }, [
				E('label', { 'class': 'cbi-value-title' }, _('bootcmd')),
				E('div', { 'class': 'cbi-value-field' }, E('code', {}, cmd))
			])
		]));

		body.push(E('div', { 'class': 'cbi-section-node' }, [
			E('h3', _('切换启动目标')),
			E('p', _('选择下次重启要启动的系统并确认。切回原厂后管理地址可能改变。')),
			E('div', { 'class': 'cbi-value' }, [
				E('div', { 'class': 'cbi-value-field btn-item' }, [
					E('button', {
						'type': 'button',
						'class': 'btn cbi-button cbi-button-action important',
						'disabled': cur === 'zwrt',
						'click': ui.createHandlerFn(this, 'confirmSwitch', 'zwrt')
					}, _('启动 ZWRT')),
					' ',
					E('button', {
						'type': 'button',
						'class': 'btn cbi-button cbi-button-negative important',
						'disabled': cur === 'stock',
						'click': ui.createHandlerFn(this, 'confirmSwitch', 'stock')
					}, _('启动原厂系统'))
				])
			])
		]));

		body.push(E('div', { 'class': 'cbi-section-node' }, [
			E('h3', _('备份 U-Boot 环境变量')),
			E('p', _('将当前 128 KiB 的 u-boot-env 块保存到路由器 /tmp/uboot-env-backup.bin。')),
			E('button', {
				'type': 'button',
				'class': 'btn cbi-button',
				'click': ui.createHandlerFn(this, 'doBackup')
			}, _('备份环境变量'))
		]));

		return E('div', { 'class': 'cbi-section' }, body);
	},

	confirmSwitch: function(target) {
		var label = target === 'stock' ? _('原厂固件') : _('ZWRT');
		ui.showModal(_('切换启动目标'), [
			E('p', _('将 U-Boot bootcmd 设置为下次重启启动 %s？不会擦除 Flash 上的任何数据。').format(label)),
			E('p', _('切回原厂固件后，管理地址可能与当前地址不同。')),
			E('div', { 'class': 'button-row' }, [
				E('button', {
					'type': 'button',
					'class': 'btn cbi-button cbi-button-neutral',
					'click': ui.hideModal
				}, _('取消')),
				E('button', {
					'type': 'button',
					'class': 'btn cbi-button cbi-button-negative important',
					'click': ui.createHandlerFn(this, 'doSwitch', target)
				}, _('切换并重启'))
			])
		], 'cbi-modal');
	},

	doSwitch: function(target) {
		ui.showModal(_('正在切换启动目标'), [
			E('p', { 'class': 'spinning' }, _('正在写入 U-Boot 环境变量…'))
		], 'cbi-modal');

		return callSwitch(target, true).then(function(res) {
			if (res.result !== 0) {
				ui.hideModal();
				ui.addNotification(null, E('p', _('切换失败：%s').format(res.message || _('未知错误'))), 'danger');
				return;
			}
			ui.showModal(_('正在重启'), [
				E('p', { 'class': 'spinning' }, _('路由器正在重启。此页面不会自动刷新，因为另一个系统的管理地址可能不同。'))
			], 'cbi-modal');
		}).catch(function(err) {
			ui.hideModal();
			ui.addNotification(null, E('p', _('切换失败：%s').format(err.message || err)), 'danger');
		});
	},

	doBackup: function() {
		return callBackup().then(function(res) {
			if (res.result !== 0) {
				ui.addNotification(null, E('p', _('备份失败：%s').format(res.message || _('未知错误'))), 'danger');
				return;
			}
			ui.addNotification(null, E('p', _('环境变量已保存到 %s').format(res.file || '/tmp/uboot-env-backup.bin')), 'info');
		}).catch(function(err) {
			ui.addNotification(null, E('p', _('备份失败：%s').format(err.message || err)), 'danger');
		});
	}
});
