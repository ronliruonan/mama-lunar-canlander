# OPPO 大字农历组件卡：稻穗清历

2026-10-13 阶段产物。已制作原创 **2×2、4×2、4×4** 动态日期脚本，经官方 HeyTap 主题编辑器 6.0.0 导出，并通过 4.5.0 官方 USB 预览流程推送到测试手机。**尚未在实体桌面显示，尚未确认长期授权，不能作为完成交付或已支持全部 ColorOS 14.0 的结论。**

本目录独立处理 OPPO 组件卡。未修改 Android 应用、小部件、节气／节日功能，也未改写共享交接文档。锁屏和息屏资源仍由各自路线维护。

## 可审阅产物

| 路径 | 用途与边界 |
| --- | --- |
| `source/` | 原创 XML、无日期背景、目录预览和封面，可逐行审查 |
| `inputs/original-editor-input.theme` | 原创编辑器输入包，不是官方导出 |
| `exports/稻穗清历_官方编辑器测试.theme` | 官方 6.0.0 GUI 原样导出，保留原始导出证据 |
| `exports/稻穗清历_官方4.5编辑器测试.theme` | 官方 4.5.0 GUI 原样导出同一工程，供工具版本对照 |
| `exports/稻穗清历_结构整理待审核.theme` | 在官方导出后按 12225 整理目录元数据，未上架、未再次官方导出 |
| `review/layout-samples.png` | 主机静态居中排版意图，包含九月初四及最长闰月文本，不是真机截图 |
| `VERSION_SUPPORT.md` | 基础格式、替换功能、新版引擎的版本门槛与未验证范围 |
| `TEST_RECORD.md` | 编辑器、USB、实体手机、跨日和授权分别记账 |
| `HANDOFF_SUMMARY.md` | 可合并到共享交接文档的摘要，未覆盖其他会话内容 |

背景仅为原创深绿 `#173D33`，米白文字 `#F4EBDD`，无装饰抢占日期空间。名称沿用项目稻穗方向，第一版暂不加稻穗图案。运行时背景不含日期；目录图片中的“九月初四”仅作示意，运行脚本不引用它们。无字体文件、官方素材、其他创作者身份或图标模块。

| 卡片 | 参考容器 px | 日期布局 | 日期字号 px |
| --- | --- | --- | --- |
| 2×2 清历小卡 | 474×474 | 月、日两行 | 64 |
| 4×2 清历横卡 | 984×474 | 月日一行 | 100 |
| 4×4 清历大卡 | 984×984 | 月、日两行 | 144 |

实际字号、基线、圆角裁切与系统大字体仍需实体手机验证。尺寸来自官方参考，不是各桌面网格下的保证值。`#view_width/#view_height` 用于位置和文本框；旧 Text 的字号使用数值，编辑器中表达式字号曾不显示，已改为数值并重新导出。

## 格式、变量与刷新

采用[基础组件卡](https://open.oppomobile.com/documentation/page/info?id=12217)和[组件脚本](https://open.oppomobile.com/documentation/page/info?id=12222)的 `<Widget>`、`VarArray`、`Text`、`w/h`、`textalign` 方言。**旧格式也叫 Widget，不能仅凭根标签就判断需要 14.1。** 未使用新版 DateTime、锁屏 Wallpaper、NNNN 农历格式、帧循环或网络绑定。卡片属于桌面，继承锁屏写法不构成锁屏放置能力。

动态 `#month_lunar` 从 1 起、`#date_lunar` 从 1 起，分别索引 12 月和 30 日文本数组。正月、腊月、廿一至廿九完整列出。仅拼接月日，不查询节气名称，因此脚本不会在节气当天改成“寒露”等名称；日期是否准确仍取决于实际引擎变量。

闰月由 `#month_lunar_leap` 的 0／1 分支决定，闰月显示“闰”前缀。[新版变量文档 13604](https://open.oppomobile.com/documentation/page/info?id=13604)明确此标记，旧 12222 未列出。本机系统引擎 APK 内检出实际闰月标记生成路径，**仍未证明本卡在 14.0 上计算与绘制正确**。不能省略闰月后宣布完成；它是发布前必验项。

12222 描述默认约 30 分钟更新，有分钟的时间组件每分钟更新，点击也更新。这不是午夜准点保证，也不是省电、重启时的实测。当前不加入秒钟或高帧率来强制刷新。点击卡片配置为进入本机已安装的 `com.coloros.calendar`，点击反馈与跳转尚未实测。

旧农历变量文档未找到固定 `Asia/Shanghai` 的时区参数或日期边界保证。本机当前 `Asia/Shanghai`；跨时区、手工时间调整与自然跨日未知。此处不能沿用 Android `CalendarRepository.kt` 的北京时间保障。对这条路线必须单独验证，若引擎跟随设备时区且不能固定北京时间，需要明确限制或继续寻找可行格式。

后续本机 APK 只读反汇编检出实际闰月标记生成路径，且该数据模型使用无参数 Calendar；默认时区影响是静态路径推断，尚非全引擎实测结论。数值／文本变量桥接未追踪完毕，详见 `ENGINE_INSPECTION.md`。不能因此将脚本准确性记为通过。

## 官方工具与本地调试现状

1. 6.0.0 从原创输入导入自己的“稻穗清历(2)”工程后，GUI 导出成功。工程、账号和已有资源保留。Mac 编辑器未登录。
2. 6.0.0 的预览按钮未打开预览窗口；静态打包代码存在 Vue3 弹窗仍使用 `visible` 的迹象，记录为疑因，未修改官方工具。
3. 切换已安装的官方 4.5.0，同一原创工程能打开预览和手机预览。切换前将 `widgets` 和数据库复制到 `/private/tmp/lunar-cards-before-editor45/`；这不是全部主题工程的完整备份。
4. 本地预览说明要求 USB 调试、审核版主题商店和组件卡调试引擎。4.5.0 已明确显示推送成功，路径 `/sdcard/Android/data/com.heytap.colorfulengine/files/widget/稻穗清历(2).theme`。
5. 本机系统组件引擎 `com.heytap.colorfulengine` 为 13.0.83，无独立调试启动图标。用户协助打开卡片中心后，主题商店“我的资源→组件卡”仍显示“无组件卡”。**推送没有完成添加或显示测试。**
6. 编辑器本地缓存的当前引擎下载链接取得 13.0.42-Test，同包名版本码 13000042，低于手机 13000083；未安装、未降级、未卸载系统组件引擎。下一步应取得适用于当前系统的官方调试工具，或验证官方支持的本地导入途径，不能强制降级系统包。

4.5.0 GUI“保存截图”产生的本工程三尺寸图片保存在 `evidence/2026-10-13/editor45-simulated-*.png`，实际模拟值为“正月初一”。模拟器将文字左对齐，虽然旧文档规定 `textalign="center"` 且源码已配置；因此静态居中样张不代表官方渲染效果。真实引擎对齐、字号、字体及日期仍需实测，不能将模拟值当成当天日期。保存截图改动的是自己的编辑器工程预览图，仓库原样导出仍保持原字节。

原样导出含 `EngineInfo pkg=com.heytap.widgetengine version=20106`，而本机系统包名是 `com.heytap.colorfulengine`。两者绑定／版本比较规则未知，未删除门槛以伪装兼容。本次 USB 快速预览包是另一份编辑器生成的调试包，不等同于原样导出文件；它可能带默认辅助主题材料，未作为原创交付复制进仓库。

后续 4.5.0 GUI 导出同一工程也成功，EngineInfo 仍为上述值，Cards 描述仍缺失，故不能把更换编辑器称为已解决手机兼容性。此导出预览是编辑器模拟正月初一。6.0.0 原样证据包未覆盖。

### 本地文件打开实测

USB恢复后，用户通过文件管理打开原样导出，主题商店能读名称／说明，但进入的是ThemeDetailActivity：预览空白，只有“免费试用／购买”，未见单独添加卡片入口。同标识整理包显示旧元数据，未证明重载；再使用新的自有UUID与标题制作仅改元数据的诊断包，手机确实显示“清历卡导入诊断”，但仍是相同详情入口。截图及溯源在evidence目录；诊断包不是再次官方导出、正式资源或授权变通。

因此已确认“本地文件元数据能被读取”，还没有确认“本地组件可添加”。没有点击可能整体应用主题的试用，更没有购买或将试用视作长期路径。测试临时授予的主题商店所有文件访问已关闭；13:17 两次 ADB 只读核对 Uid mode 为 deny，详见测试记录与 permission-cleanup.json。下一步应确认适用于14.0的官方组件调试／导入方式，而不是继续改变包标识或猜测授权字段。

## 包结构与复现

[官方新包结构 12225](https://open.oppomobile.com/documentation/page/info?id=12225)要求顶层 `themeInfo.xml`、唯一 `theme-widget`、`description.xml` 的 Cards 列表，以及 `picture/thumbnail_16x9.png`（1440×3216）。原样导出会丢弃输入中的 `description.xml`，且只登记 theme-widget；因此另存“结构整理待审核”包，恢复三个 Card、picture 登记与原创预览，保留所有脚本及背景字节。`submission-provenance.json`记录来源和 SHA256。结构检查通过不代表审核通过。

```sh
# 结构检查只需 Python 标准库
python3 theme/tracks/cards/tools/audit_card.py 'theme/tracks/cards/exports/稻穗清历_官方编辑器测试.theme'
python3 theme/tracks/cards/tools/audit_card.py 'theme/tracks/cards/exports/稻穗清历_结构整理待审核.theme'

# 以下两个脚本需要 Pillow 和当前主机 STHeiti Medium
python3 theme/tracks/cards/tools/check_layout.py
python3 theme/tracks/cards/tools/build_inputs.py

# 从保留的官方导出重建整理包，不是重新官方导出
python3 theme/tracks/cards/tools/prepare_submission.py
```

`build_inputs.py` 会覆盖本路线 source／inputs／review，ZIP 时间戳可能使输入 hash 改变。修改脚本之后须重新用官方编辑器导入并导出，不能拿旧导出证明新代码。当前三个包 hash 见测试记录。

## 正式长期使用路径

个人开发者认证与组件卡设计师资质分别核对。[组件 FAQ](https://open.oppomobile.com/documentation/page/info?id=12452)要求相应组件卡资质；[创作者准入规范](https://open.oppomobile.com/documentation/page/info?id=13419)对主题／组件的作品和材料有额外要求。当前一套三尺寸卡不等同于准入所需多套作品。未登录开放平台检查或提交资质，不能从主题商店已有登录状态推断设计师资格。

可核实的正式路线是：自有身份和原创作品→对应资质→按当前规范完成资源／兼容测试→开放平台审核→主题商店合法获取→核实该资源授权及到期行为。用户要求不购买；[免费／付费配额政策](https://open.oppomobile.com/documentation/page/info?id=13453)提到基础额度也可用于免费资源，不能因为另列免费额度为零就判定无法免费发布，实际账号额度仍待核对。

没有找到保证“本地预览导出即永久自用”的官方说明。调试预览、VIP、兑换、试用、正式领取不能混为一谈；无需购买或绕过限制。若官方没有可行的免费长期获取路径，应将该路线标为未达目标，保留 14.0 的现有 Android 大字小部件作为另一路线备用；日期专用 Android 新卡需另行确认范围后增加。

公开文档原始响应和纯文本保存在 `evidence/2026-10-13/official-*`，经公开 doc/detail API 获取，无账号或 cookie。引用入口为各官方文档链接，历史文档与当前手机事实分开记录。
