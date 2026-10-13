# 版本支持表

核对时间：2026-10-13。目标仍是 ColorOS 14.0 及以上，没有缩为 14.1。

| 能力／产物 | 官方门槛 | 本机 14.0.0 的结论 | 来源 |
| --- | --- | --- | --- |
| 基础组件卡 | OS12+、主题商店 9.5+ | 满足文档基础门槛；本原创卡尚未实体显示 | [12217](https://open.oppomobile.com/documentation/page/info?id=12217) |
| 桌面组件卡替换功能 | OS14.0.1+ | V14.0.0 不在该门槛内，不依赖此功能交付 | [12216](https://open.oppomobile.com/documentation/page/info?id=12216) |
| 新版主题卡完整引擎 | ColorOS 14.1+ | 当前手机不覆盖；未用此路线替代 14.0 目标 | [13599](https://open.oppomobile.com/documentation/page/info?id=13599) |
| 旧 `<Widget>`、数值农历月日 | 基础卡文档提供旧方言 | 候选可实现；根标签本身不等于 14.1 格式 | [12222](https://open.oppomobile.com/documentation/page/info?id=12222) |
| 闰月 `month_lunar_leap` | 新变量文档列明，旧文档未列 | 系统 APK 检出名称，实际计算／显示待测 | [13604](https://open.oppomobile.com/documentation/page/info?id=13604) |
| 2×2、4×2、4×4 原创卡 | 旧格式脚本，编辑器导出 | 导出及 USB 推送通过；添加、字号、刷新未通过验收 | 本路线 TEST_RECORD |

## 当前测试环境

- OnePlus MT2110，Android 14，`MT2110_14.0.0.2701(CN01)`，ColorOS 属性 `V14.0.0`。
- 简体中文，设备时区 `Asia/Shanghai`。Mac mini M4。
- 系统引擎 `com.heytap.colorfulengine` 13.0.83／13000083，无独立调试图标。
- 编辑器下载配置提供 13.0.42-Test／13000042，包名相同；尚未安装，不能据此提出卸载或降级系统引擎。
- 主题商店 `com.heytap.themestore` 17.17.0beta4；另有 `com.oplus.themestore` 11.9.12。未把两个包的版本合并为一个结论。
- 6.0.0 原样导出 EngineInfo 指向 `com.heytap.widgetengine` 20106，其与本机系统包的关系未知。

## 覆盖判断

14.0 尚未判定“不可能支持”，因为基础卡有更低官方门槛；也尚未判定“已支持”，因为原创脚本没有在本机渲染。14.0.1、14.1 及更高版本均没有实体测试。一次 14.1 成功不能填补 14.0.0 的空白。

旧引擎的时区、闰月和跨日若最终无法满足要求，应明确写“不覆盖 14.0”并另测新版 14.1；14.0 备用仍为现有 Android 大字小部件与内置息屏农历，二者不算本自制组件卡完成。内置息屏实际字号是否满足父母阅读需求由息屏路线单独验收。
