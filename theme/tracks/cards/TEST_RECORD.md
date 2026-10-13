# 测试记录

日期 2026-10-13；基线 Git HEAD `e87dce7`，开始时工作区干净。操作前确认“农历锁屏主题”会话 idle；本轮未改共享文件、已有主题工程、应用代码、壁纸或已有桌面卡片。用户已明确同意解锁并 USB 预览，并协助进入卡片中心。

## 结果分层

| 检查 | 结果 | 证据／限制 |
| --- | --- | --- |
| 原创源文件、3 个尺寸、动态月日数组 | 通过静态检查 | source 与 input-audit.json；无图片日期作为运行内容 |
| 官方 6.0.0 导入／GUI 导出 | 通过 | exports 原样包与 export-audit.json |
| 官方 4.5.0 GUI 导出同一工程 | 通过 | 独立 export45-audit.json；EngineInfo 仍相同，未解决兼容性 |
| 原样导出上架新包结构 | 不完整 | 丢弃 description.xml、未登记 picture；整理包另存 |
| 整理包 Cards 路径、封面、XML／CRC | 通过静态检查 | submission-audit.json 与 submission-provenance.json |
| 主机参考尺寸排版与色彩 | 通过主机检查 | layout-audit.json；不是 OPPO 字体或系统大字体检查 |
| 6.0.0 本地预览入口 | 未打开 | 按钮无预览弹窗；visible 属性仅疑因 |
| 4.5.0 编辑器预览 | 打开，可观察日期布局 | editor45-simulated 三尺寸图；模拟正月初一，文字左对齐，不能证明手机引擎 |
| 4.5.0 USB 快速预览推送 | 通过 | UI 明确成功；设备 widget 目录有约 2.32 MB 调试包 |
| 卡片中心／我的资源组件卡 | 未发现本原创卡 | store-cards-empty.png 明确“无组件卡” |
| 系统引擎与官方调试下载 | 版本冲突待解决 | 系统 13.0.83；官方当前下载 13.0.42-Test 同包名；未尝试降级 |
| 文件管理打开官方导出 | 读取元数据通过，组件添加未完成 | local-open-official.png：标题／说明正确，主题详情预览空白，仅试用／购买 |
| 文件管理打开同标识整理包 | 未证明重新加载 | local-open-prepared-stale.png：仍显示旧名称和大小，缓存／重载原因未定位 |
| 独立标识诊断包本地打开 | 确认读取新元数据，仍无卡片入口 | local-open-diagnostic.png：新标题清历卡导入诊断、120KB，但仍 ThemeDetailActivity |
| OPPO 卡实际添加、显示日期与点击 | 未完成 | 不能以 Android 小部件九月初四代替 |
| 正式获取及到期 | 未完成 | 无发布、领取、购买或资质审核 |

## 包校验值

| 产物 | SHA256 |
| --- | --- |
| 编辑器输入 | `eda1e77fcfa4b71ae079c75d9ddfab3071a2d683b2bba79b3f3fd122e82260f6` |
| 官方 6.0.0 原样导出 | `4dada0f3a12b90b0ab1b95e81085fe24c3956251592361401ef47dc1b02271c0` |
| 官方 4.5.0 原样导出 | `968ed016a46918a71f7ae05c6f641e174b3fc2d3b01f14ccc1582e1102e7ba50` |
| 导出后结构整理 | `709a9212e671a581154bf801e571e49752a3f5173eab42294d16ae3c73e56775` |

原样导出主机路径曾为 `~/Library/Application Support/heytap-theme-design/widgets/delivery/稻穗清历(2)1791861686295_1k4pkf00v.theme`，原字节复制到仓库。编辑器工程 ID `cd117398-dc22-4ed7-a698-b25cdac1c74e`，内部工程 UUID `6439B588C15145D5A1FF28BCB619156A`；原创资源 PackageName／UUID 是 `BCB21E98EA7A4D23B8416A105C72CA31`。

USB 包路径 `/sdcard/Android/data/com.heytap.colorfulengine/files/widget/稻穗清历(2).theme`。它由 4.5.0 快速预览另行生成，有默认辅助主题材料，不作为最终原创资源交付。仅推送未执行整体主题应用。

## 真机待执行表

先解决官方调试或合法本地导入入口，确认能只添加组件、保留原壁纸和其他卡片，再进行下列测试。需敏感权限、登录、解锁或发布时按 AGENTS.md 取得本次授权。

| 测试 | 操作与通过标准 | 当前状态 |
| --- | --- | --- |
| 当天日期 | 三尺寸均显示 2026-10-13 九月初四，完整可读，非预览静态图 | 待测 |
| 长文本与闰月 | 用编辑器变量模拟普通十一月、闰十一月与三十；真实引擎日期另核实 | 主机排版检查通过；引擎待测 |
| 真实闰月 | 可靠历表用例 2025-07-25 闰六月初一；可测试环境或自然闰月，不擅改主力机时间 | 待测 |
| 节气当天 | 2026-10-08 八月廿八（寒露）、10-23 九月十四（霜降）仍显示月日 | 脚本无节气分支；引擎待测 |
| 春节、除夕、跨年 | 对照历表核实月日和月序，不由主机模拟文本冒充换算 | 待测 |
| 各桌面布局 | 官方要求 3×5、3×6、4×5、4×6、5×5、5×6；检查边距、圆角、换行 | 待测 |
| 系统大字体 | 当前值和最大值均清楚完整；测试后恢复用户原值 | 待测 |
| 点击 | 确认内容刷新、反馈及打开系统日历；不打开未安装应用或链接 | 待测 |
| 自然跨日 | 23:55、00:05、00:35、次晨留截图与显示值，记录真实更新时间，不点击促更 | 待测 |
| 重启 | 经用户安排重启后恢复三尺寸日期，记录是否需手动进入引擎 | 待测 |
| 离线 | 无网络时仍显示并自然更新，长时间缺网后无错误；用户网络设置需保留 | 脚本无网络依赖；实体待测 |
| 省电／休眠 | 记录实际模式、熄屏过夜，次晨亮屏前后日期与延迟；内置 AOD 节能不代表桌面刷新已测 | 待测 |
| 时间／时区 | 设备时区变化、北京时间零点边界需专用环境或单独获准，明确引擎采用哪一时区 | 待测 |
| 长期授权 | 正式合法获取后核查离线、到期、账号和恢复行为；不得用预览成功代替 | 待测 |

当前日历参照：[香港天文台 2026 对照表](https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/2026.pdf)；闰月参照 [2025 对照表](https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/2025.pdf)。手机已有 Android 大字小部件显示九月初四，仅作对照。

## 手机与权限保留

未登录、切换账号、购买或发布。主题商店已有账号界面可见不代表创作者资质。最初 MANAGE_EXTERNAL_STORAGE 为 deny；随后用户在本会话明确“已授权所有文件权限”，只读核对 Uid mode 为 allow，限定用于本次原创包导入测试。2026-10-13 13:17（UTC+08:00）收尾只读复核为 `Uid mode: MANAGE_EXTERNAL_STORAGE: deny`，权限已关闭，证据见 `permission-cleanup.json`。 未安装调试 APK、未卸载系统引擎。桌面原紫色壁纸、原有卡片和图标保留，锁屏路线的当前应用状态未改。

另将原样官方导出复制到 `/sdcard/Download/LunarCards_20261013_official.theme`（127279 bytes）供文件管理器导入检查。该路径原先不存在，未覆盖用户文件。Android Studio 镜像后续 Power、Home、页面内点击均未成功改变手机页面；通过实体用户协助继续，未扩大到安全设置写入或模拟输入权限。

12:07 左右 USB 曾中断，后续用户重新连接并完成下述导入检查。中断前的 allow 为历史状态；收尾已单独核对 deny。

### USB 恢复后的本地导入检查

用户重新连接并协助实体文件操作，设备重新在线。主题商店读取原样包的标题“稻穗清历(2)”／124KB／说明；界面为 ThemeDetailActivity，空白的主题预览、免费试用和购买，未见组件添加入口。没有点击试用、购买或整体主题应用。

同资源标识的整理包打开后仍显示旧标题和大小，因此不作为有效的新元数据对照。另制作 `inputs/清历卡_独立标识导入诊断.theme`，使用自己的新随机UUID `F128040A66B549F5A4881662EC795393`、标题“清历卡导入诊断”、版本2，仅修改元数据；脚本、背景、引擎版本门槛全部保留。该包源于官方导出后整理包，**不是再次官方导出，也不是交付资源身份或授权手段**。SHA256 `06ee2bbd8735388afc143a0cf7af2d4d994c338174eb7b8e7bc4bb594ca555fe`，有独立 audit／provenance。

诊断包在手机确实显示新标题和120KB，证明新文件重新读取，但仍为同类 ThemeDetailActivity，仅免费试用／购买，空白预览，没有三尺寸卡片或添加入口。只能确认本地元数据识别，不能推出组件不可能支持14.0，也不能推出试用后一定能独立添加。为保留原桌面和其他卡片，没有尝试范围不明确的整体主题试用。

手机下载目录另保留 `LunarCards_20261013_prepared.theme` 和 `LunarCards_20261013_diagnostic.theme`；未覆盖用户文件。临时所有文件访问权限收尾已完成，只读核对 deny。

只读设置核对 `Setting_AodEnable=1`、`Setting_AodAdditionalLunar=1`、`Setting_AodUserEnergySavingSet=2`，简体中文和时区保持原值；未将该枚举自行解释为 Android 全局省电开关。息屏显示与节能模式沿用前一会话设置，未进入设置页更改。黑屏截图 usb-preview-attempt.png 时处于 Dozing，不能据此判断预览失败。

### 权限收尾（13:17，UTC+08:00）

用户明确指定“用 ADB 关闭”。尝试 `appops set --uid com.heytap.themestore MANAGE_EXTERNAL_STORAGE deny` 时，系统以缺少 MANAGE_APP_OPS_MODES 拒绝，故该命令不能记录为成功。随后通过标准 `android.settings.MANAGE_APP_ALL_FILES_ACCESS_PERMISSION` Intent 请求打开此应用的专用设置页，未提升权限、关闭安全监控或使用 root。截图黑屏且设备 Dozing，未盲点开关。

最终两次只读 `appops get com.heytap.themestore MANAGE_EXTERNAL_STORAGE` 均显示 `Uid mode: MANAGE_EXTERNAL_STORAGE: deny`，其操作条目为 default。确认当前访问已撤销；具体触发关闭的操作未观察到，不能归因于被拒绝的 appops 写命令。手机不需为核对再次解锁，未要求新增权限。
