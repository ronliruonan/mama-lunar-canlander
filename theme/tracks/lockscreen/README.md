# ColorOS 动态农历锁屏独立路线

## 用三张照片生成八款实测风格

用户在一加 MT2110 上逐款混搭验证过以下八款。三图轮换、时间、农历和电量显示正常，锁屏图标未挡住时间。实测范围及重建差异见[测试记录](TEST_RECORD.md#八款实测风格归档与重建2026-12-29)。仅用于本机试验，长期授权、跨日和重启后保持仍待验证。

| 代号 | 款式 | 取景和排版 |
| --- | --- | --- |
| S | 稻穗留顶 | 顶部给锁屏图标留空，底部稻穗配大字农历 |
| B | 撞色双栏 | 左侧分行时分，右侧星期、公历和电量 |
| C | 黛蓝月弧 | 上方月弧和农历，下方大号时钟 |
| D | 朱脊撕历 | 红色竖线，左上时钟，右下农历 |
| 01 | 天光 | 顶部渐变接照片，白色时钟和稻穗 |
| 05 | 雾窗 | 浅色磨砂窗内显示深色时间和农历 |
| E | Muse 撕历巨字 | 竖排毛笔字和日期印章，底部露出局部照片 |
| H | Muse 照片毛玻璃 | 上方保留主体，下方玻璃面板配金色农历 |

生成器沿用项目自有母包，无需打开主题 IDE。使用 macOS、Command Line Tools、Python 3.10+ 和 Pillow 9.1+。01、05、E、H 另需 Node.js、Chrome 及下列依赖。本次重建使用 Node.js 26。首次安装依赖后，生成时照片只在本机处理。在仓库根目录运行。

```sh
tools=theme/tracks/lockscreen/tools
npm install --prefix "$tools/verified" --no-package-lock
python3 "$tools/build_verified_themes.py" --preview-only 1.jpg 2.jpg 3.jpg
python3 "$tools/build_verified_themes.py" --prefix 家人 1.jpg 2.jpg 3.jpg
python3 "$tools/build_verified_themes.py" --style 05 --prefix 家人 1.jpg 2.jpg 3.jpg
```

- 依次为依赖安装、八款预览、八款打包、单款打包。每次写入独立的 `local-builds/` 子目录，在 `index.html` 中可同步切换三张照片及边界样张。手机上只混搭锁屏。不同相册请换用不同的 `--prefix`，避免同名主题复用标识。
- 按传入顺序轮换，原片不写回。B、C、D 保留实测原版渐变。01 的三种顶部色调和 E 的三个取景位置按照片顺序设定，换图后请逐张检查。预览的模拟日期和电量只出现在样张，实际数值由锁屏引擎显示。
- `inputs/verified/` 保存两套时钟数字、Muse 纸张装饰、思源黑体和马善政毛笔字体及其许可。时钟字形源文件为 `tools/verified/clockface.py`，日常生成直接用已有字体。私人照片和生成包不进 Git。
- 运行 `python3 -m unittest discover -s "$tools" -p 'test_verified_themes.py'` 核对布局、轮换、电量和竖排日期。用 `python3 "$tools/audit_export.py" 文件.theme --interaction` 检查具体包的归档和交互结构。

## 同一组照片生成四款锁屏

每款单独生成一个 `.theme`。在主题混搭里只选锁屏，保持桌面和图标不变。A 款保留在设计研究阶段。四款沿用已有的版本 4 母包、本地农历月日表达式、上滑解锁和电量胶囊，不需要启动主题 IDE。仅用于本地试验。

| 代号 | 名称 | 排版 | 验证进度 |
| --- | --- | --- | --- |
| S | 稻穗留顶 | 时间、星期、公历、电量居中，农历在下方 | 原三图包已在一加实测，本次重建的锁屏内容与原包一致 |
| B | 撞色双栏 | 左侧时分上下分开，右侧星期、公历和电量，农历靠左 | 原版已在一加实测 |
| C | 黛蓝月弧 | 农历置顶，月弧下方显示星期和公历，底部大号时钟 | 原版已在一加实测 |
| D | 朱脊撕历 | 朱红竖线和撕历虚线，左上时间，右下农历 | 原版已在一加实测 |

使用下方居中版所列的 macOS 环境、思源黑体和许可文件。仓库根目录下先生成预览，选定后可只生成一款。

```sh
tools=theme/tracks/lockscreen/tools
fonts=/path/to/fonts
python3 "$tools/build_capsule_theme.py" --style all --preview-only --fonts "$fonts" 1.jpg 2.jpg 3.jpg
theme=$(python3 "$tools/build_capsule_theme.py" --style C --title 家人月弧 --fonts "$fonts" 1.jpg 2.jpg 3.jpg)
python3 "$tools/audit_capsule.py" --style C --count 3 "$theme"
python3 "$tools/audit_export.py" "$theme" --interaction
```

- 去掉第一条命令里的 `--preview-only` 可一次生成四个独立包。每次在 `local-builds/` 新建目录，打开 `index.html` 同步切换原片对应的样张，点图查看大图。保留完整目录才能离线看图。打包时标准输出每行一个主题路径，对比页路径输出到标准错误。
- 单款的 `--title` 是完整标题，批量时用作前缀。标题参与生成主题身份，独立作品请使用不同标题。单图不轮换，多图按传入顺序亮屏轮换。审计时填实际张数。包体随照片数量增加，尚未验证真机可承受的上限。
- 默认等比居中裁切，所有款式共用同一取景。可给预览和打包都加 `--smart-crop`，在居中基础上偏向细节密集处。它不识别人脸，建议核对人物是否完整。原片不写回。
- `--style S` 按 20×9 取景中农历所在区域亮度为每张照片选深色或白色月日，并沿用局部轻遮罩。B、C、D 使用各自的固定配色和渐变。静态装饰在底图上，日期、时间和电量由锁屏运行时显示。对比页的日期、电量仅作排版示例，边界样张故意组合长星期、闰月、满电和上午标记，不用于核历。
- 未指定 `--style` 时保留旧版三图用法及配色。布局和电量共用 `tools/capsule_layout.py`，分款文件在 `tools/capsule_styles/`。运行 `python3 -m unittest discover -s "$tools" -p 'test_capsule_styles.py'` 可检查常见照片数量和裁切方向。

## 顶部图标避让测试（2026-12-29）

用户在 OnePlus MT2110（ColorOS 14）上[实测「三景稻穗留顶」](TEST_RECORD.md#三景稻穗留顶)，确认锁屏图标不再遮挡时间，三张照片正常切换，农历和电量均显示正常。

在下方居中版的生成和 `audit_capsule.py` 检查命令中都加 `--avoid-lock-icon` 即可复现留顶版。留顶版保留原字号，下移顶部四行信息。省略此选项时仍生成原居中版。

两版均按屏幕比例等比缩放、居中裁切。三张 2304×4096 的原片在 1080×2400 屏幕上保留完整高度和中间 80% 的宽度。原片不变。

## 三景稻穗居中（2026-12-28）

稻穗电量生成器默认使用居中版。时间、深红色完整星期、公历、电量胶囊分四行居中，避免英文星期挤到日期。1080×2400 布局的字号依次为 256、104、68、68。保留无描边粗体和农历两侧稻穗。第二张照片的公历区域只局部提亮一次，日期不加胶囊。

用户在 OnePlus MT2110（ColorOS 14）上[实测居中版](TEST_RECORD.md#三景稻穗居中)，确认星期和日期互不遮挡，三张照片正常切换，农历和电量均显示正常。跨日、重启和长期授权仍待验证。

[旧版左右布局](TEST_RECORD.md#三景稻穗电量)可用提交 `d05b656` 复现，检查旧包时给当前的 `audit_capsule.py` 加 `--legacy-row`。

这是独立的三图预设，沿用仓库中的版本 4 母包。**按屋檐、砂轮片、拌面的顺序调过色**，前两张农历月日为白色，第三张为深色。局部遮罩随背景明暗调整，换图时字色仍按顺序固定。若需要按任意照片自动选色，可使用下方的微白版。

在 macOS 上准备 Command Line Tools、Python 3.10+ 和 Pillow 9.1+。将思源黑体简体中文的 [Bold 和 Heavy 原始字体](https://github.com/adobe-fonts/source-han-sans/tree/release/SubsetOTF/CN)和[许可文本](https://github.com/adobe-fonts/source-han-sans/blob/release/LICENSE.txt)放到同一目录，文件名分别为 `SourceHanSansCN-Bold.otf`、`SourceHanSansCN-Heavy.otf` 和 `LICENSE-SourceHanSans.txt`。生成时字体与许可一并打包。

在仓库根目录运行，替换字体目录与三张原片路径。不同作品用 `--title` 指定不同标题。

```sh
tools=theme/tracks/lockscreen/tools
theme=$(python3 "$tools/build_capsule_theme.py" --fonts /path/to/fonts 1.jpg 2.jpg 3.jpg)
python3 "$tools/audit_export.py" "$theme" --interaction
python3 "$tools/audit_capsule.py" "$theme"
echo "$theme"
```

输出位于本机 `local-builds/` 的新目录。预览图仅模拟第一张，时间、日期和 78% 电量是示例。混搭时只选锁屏，连续亮屏四次核对照片顺序和文字可读性。本版不显示轮换序号。

## 亮屏轮换实验包（2026-12-28）

用户在 OnePlus MT2110（ColorOS 14.0）上确认「三景轮换二版」每次亮屏按 **屋檐 → 砂轮片 → 拌面 → 屋檐** 循环切换，农历显示正常。后续多图主题沿用二版的固定底图和分层显示方式。自然跨日、重启后的表现及长期授权仍待验证。

**两张及以上照片默认生成三版微白**，这是用户在 MT2110 上试用后选定的方案。照片按输入顺序轮换，满屏居中裁切。时间、公历、序号、农历标题和月日保持固定位置，按每张照片分别选色。深色字后只做轻微提亮和边缘过渡。单张照片仍使用原人像模式。

在仓库根目录运行，沿用下方照片实验包的环境和母包，多图默认模式另需 NumPy。用生成命令打印的实际路径替换示例路径，检查时保留 `--smart-colors`。

```sh
python3 theme/tracks/lockscreen/tools/build_photo_theme.py 1.jpg 2.jpg 3.jpg --title 三景三版微白
python3 theme/tracks/lockscreen/tools/audit_export.py "/path/to/三景三版微白_6.theme" --interaction --album-count 3 --smart-colors
```

输出目录有合并预览 `preview.jpg` 及编号单图。预览中的日期是示例。若需复现二版的固定字色和大范围渐变，生成时加 `--legacy-album`，检查时去掉 `--smart-colors`。

手机混搭仅选新主题的锁屏，连续熄屏、亮屏至少四次，记录公历下方的序号和照片顺序，再试一次解锁后重新锁屏。`– / 3` 表示初始值，序号不变时检查亮屏事件和计数保存，序号变但图片不变时检查图片层加载。见[本轮记录](TEST_RECORD.md#三张照片亮屏轮换)。

### 原色四版

多图模式可加 `--natural`，需要 Pillow 和 NumPy。按每张照片的实际裁切区域，分别为时间、公历、序号、「农历」和月日选择深浅字色和纵向位置。背景仅做方向校正、居中裁切、缩放和重新编码。保留原片。四版与三版的选项互斥。

```sh
python3 theme/tracks/lockscreen/tools/build_photo_theme.py 1.jpg 2.jpg 3.jpg --title 三景原色四版 --natural
python3 theme/tracks/lockscreen/tools/audit_export.py "/path/to/三景原色四版_6.theme" --interaction --album-count 3 --natural
```

[OPPO 文本说明](https://open.oppomobile.com/documentation/page/info?id=13518)列出 `shadow` 投影。[日期说明](https://open.oppomobile.com/documentation/page/info?id=13524)未单列投影，[官方农历教程](https://open.oppomobile.com/bbs/forum.php?mod=viewthread&tid=2527)说明日期沿用普通文本属性。本版尝试给两类文字都加投影。以上文档未列出独立描边属性，复杂背景下用四份偏移 1 或 2 个设计像素的动态文字模拟细边。主字、轮廓和照片共用可见条件。投影和轮廓的实际效果需真机确认。

生成后先看 `preview.jpg`。选位依据亮度、纹理及距原位的距离，无法自动判断脸部、店名等主体的重要程度。模拟图的字形和阴影与手机可能不同。检查重点是主体遮挡、跨明暗处可读性、轮换时的重影以及通知和指纹区域。

### 智能配色三版

多图模式可加 `--smart-colors`，需要 Pillow 和 NumPy。每张照片按屏幕比例居中裁切后，脚本分别为时间、公历、序号、「农历」标题和农历月日选择深色或白色。保留原图文件，取消二版的大范围渐变，只在文字附近局部调亮或压暗，公历背后的复杂纹理会适当柔化。选色在打包时完成，文字和照片共用同一个亮屏序号，日期仍由手机动态显示。

```sh
python3 theme/tracks/lockscreen/tools/build_photo_theme.py 1.jpg 2.jpg 3.jpg --title 三景智能配色三版 --smart-colors
python3 theme/tracks/lockscreen/tools/audit_export.py "/path/to/三景智能配色三版_6.theme" --interaction --album-count 3 --smart-colors
```

检查会解码包内的照片，估算各行文字区域的最低对比度，低于 4.5∶1 时报告失败。真机字体、缩放和通知遮挡仍需实测。

多图不指定风格等同于 `--smart-colors --faint-white`（微白）。对照时可用 `--smart-colors --soft-white`（轻白），或只加 `--smart-colors`（原三版）。轻白和微白均保留三版的字色、位置及深色遮罩。微白进一步减淡边缘，对压缩后深色字下方对比度不足的小块区域局部补光。不同版本请使用不同主题名。

## 照片实验包（2026-12-24）

用户已在 OnePlus MT2110（ColorOS 14.0）确认纯脚本生成的「酷影农历」混搭成功。换图打包时无需打开主题 IDE。自然跨日、重启、长期授权和其他机型的兼容性仍待验证。

在仓库根目录执行，使用装有 Pillow 的 Python 3.9+ 和 macOS 系统字体。脚本直接读取仓库中自有的版本 4 母包和最新的 `inputs/lunar-date-only.xml`，不启动主题编辑器，不联网，不连接手机。模板文件须与下方实测记录中的版本一致。

```sh
python3 theme/tracks/lockscreen/tools/build_photo_theme.py ~/Desktop/cool.jpg --title 酷影农历
# 用上一步打印的完整路径替换下面的示例路径
python3 theme/tracks/lockscreen/tools/audit_export.py "/path/to/酷影农历_6.theme" --interaction
```

每次在本路线的 `local-builds/` 下新建私有子目录，生成 `.theme` 和 `preview.jpg`，均已忽略 Git 跟踪。照片会嵌入包内，请按个人照片保管。标题决定本地主题标识，同名重复生成会使用相同标识和版本号。不同作品请用不同标题，手机缓存及并存行为待测。

版式针对白底、居中、留有肩部的竖版人像。脚本按比例裁切，顶部使用深色时钟和公历，底部加深背景承托白色农历。未做自动人脸定位，换构图后先查看预览。预览固定使用 2026 年 10 月 29 日的示例日期，实际壁纸无文字。包中桌面和图标仍取自原母包，手机上建议仅选锁屏混搭。详见 [实验记录](TEST_RECORD.md#照片脚本实验包)。

## 既有版本

2026-11-27：锁屏 XML 和编辑器导入 ZIP 已移除左下角自定义“开灯／关灯”按钮、手电筒指令和包内图标。稻穗背景、农历、上滑解锁和禁止左右滑动跳转的配置保留。

2026-10-29：官方 6.1.0 导出的 `exports/农历锁屏交互优化_6.theme`（版本 4）带有自定义“开灯／关灯”按钮，当时已在 MT2110 应用。正文上中下三个区域左右滑动均保持锁屏。主题商店“服务管理”中的“锁屏展示官方服务入口”和“锁屏左滑查看精选内容”也已关闭，后者是独立于脚本的跳转来源。当前仍是测试资源，长期授权未完成。详见 [实测记录](INTERACTION_2026-10-29.md)。

2026-10-13：已通过官方编辑器制作测试母主题，并在 MT2110 的主题商店混搭入口应用农历锁屏。已恢复组合为 **原紫红色动态桌面壁纸＋系统默认图标＋稻穗大字农历锁屏**。这只是设备上的阶段性测试状态，尚未取得可确认的长期授权，不能交付为长期家庭方案。

## 当前文件

- `inputs/lunar-date-only.xml`：独立候选，农历月、日和闰月变量拼接；不使用节气当天可能变成节气名称的 `NNNN`。增加了 12/24 小时分支，12 小时真机尚未验证。
- `inputs/lunar-lockscreen-input.zip`：供官方编辑器导入的锁屏输入，不是可长期使用的成品。
- `inputs/provenance.json`：来源和改动说明。背景复用项目原创稻穗图，没有读取手机当前壁纸。
- `inputs/module-descriptions-draft.xml`：正式转制需要的两项描述草稿，须经官方工程加入并重新导出，不直接改写最终主题包。
- `exports/农历锁屏单模块测试_6.theme`：官方 6.0.0 ARM 编辑器导出的**桌面母主题测试包**，不是正式独立锁屏 SKU。虽然名称含“单模块测试”，包内仍有必做图标等母主题资源。
- `exports/*报告.xlsx`：编辑器导出检查报告。
- `exports/农历锁屏交互测试_6.theme`：2026-10-29 官方 6.1.0 导出的交互候选，完整母主题测试包；保留旧导出供对照。
- `exports/农历锁屏手电测试_6.theme`：版本 3 的中间实验；状态绑定未能取值，按钮显示“不可用”，不用于交付。
- `exports/农历锁屏交互优化_6.theme`：版本 4，左下角明确开灯和关灯，不依赖本地变量猜测状态；本轮实际应用并测试。
- `TEST_RECORD.md`：本轮环境、设备证据、失败与待测项。
- `HANDOFF_SUMMARY.md`：可合并到共享交接文档的摘要；本轮未覆盖共享文件。
- `tools/audit_export.py`：只读 CRC、XML、12 个比例布局、月日数组及字符串夹具检查；不替代引擎、审核或授权测试。

## 模块、默认图标及长期途径

默认图标可以在手机上保留。本轮混搭只选农历锁屏，没有应用母主题中的原创测试图标；最终桌面截图显示系统日历、时钟、计算器、便签、电话等原图标。编辑器母主题必做素材和手机实际选择应用的模块是两件事。

上述保留结果限于“自研资源＋混搭选择锁屏”。当前完整母主题包含测试图标、桌面壁纸及锁屏背景，本轮没有验证整套应用能保留系统默认图标或手机原壁纸。打开本地包详情只看到“免费试用”和“购买”，未见仅应用锁屏选项；不能将混搭结果等同于完整包直接应用的行为。

[官方锁屏教程](https://open.oppomobile.com/documentation/page/info?id=10996)提供独立锁屏 USB/扫码调试；编辑器补充默认必需模块生成 `.theme`。本轮实际生成并推送调试包，未把该包的通用身份或默认素材作为原创交付。

[桌面主题模块转制说明](https://open.oppomobile.com/documentation/page/info?id=13316)要求从桌面母主题拆分图标/锁屏，通过原桌面主题上传入口提交，并在 `themeInfo.xml` 中补充 `IconsDescription`、`LockscreenDescription`。免费母主题对应免费模块，付费母主题对应付费模块。**当前导出缺少这两个描述，预览图仍是旧日期且没有农历大字，尚不满足正式提交准备。** 不要求为了该路线制作所有全局系统界面，但仍需完整桌面母主题。

正式长期路线仍是自有身份、原创资源、所需设计师资质、作品审核及正规获取。见[创作者准入](https://open.oppomobile.com/documentation/page/info?id=13419)、[上架流程](https://open.oppomobile.com/documentation/page/info?id=10791)。用户已完成个人开发者认证，不等于主题设计师审核通过；本轮只核实编辑器已登录，未登录后台核实资质和配额。[当前配额规则](https://open.oppomobile.com/documentation/page/info?id=13453)允许基础配额上传免费或付费资源，不能因免费额度为零直接判定不能发布免费资源。

本轮混搭入口显示“需获取”，但实际按正常“应用”按钮后锁屏生效。没有点击购买、反复试用、修改授权字段或借用主题身份。该 UI 行为不能证明永久许可，需查明合法获取状态并观察自然到期。历史损坏原因仍未证明。

## 壁纸组合的实际限制

混搭初次应用会将桌面紫红色动态壁纸换成蓝色默认壁纸，不能承诺自动保留。恢复操作顺序为：先在主题商店应用农历锁屏混搭，再打开系统紫红色动态壁纸预览，点“设为”，明确选择 **桌面壁纸**。选择“桌面和锁屏壁纸”会覆盖农历锁屏。已用桌面和实际亮屏锁屏截图分别核对。

锁屏当前采用包内稻穗背景；更换为用户图片需用户主动选图并验证布局。[Wallpaper 规则](https://open.oppomobile.com/documentation/page/info?id=13522)中的省略 `src` 是寻找包内默认图片，不是继承手机当前壁纸。当前不承诺继承原锁屏图片。

## 版本和验证边界

只实测 MT2110 `V14.0.0` / Android 14 / 主题商店 `17.17.0beta4`；不能推定所有 14.0 设备和 14.1、15、16 均通过。[官方模板入口](https://open.oppomobile.com/documentation/page/info?id=10097)分别列出 ColorOS 14 与 15 适配资料，后续按具体系统建立测试结果。

已观察当前日期“九月初四”，但自然跨午夜、换月、闰月、节气日、通知遮挡、当前包重启及长期到期仍未通过。引擎在其他时区如何确定日期边界未证明，应用的北京时间算法不能替代主题引擎。

下阶段先补正确预览及官方模块描述、核实自有账号资质/配额与有效获取状态；随后在合法有效状态下完成长期矩阵。规则确实阻挡家庭长期使用时，保留现有 Android 大字小部件基线，并评估用户主动选图、明确替换锁屏壁纸的应用备用路线；该备用功能尚未实现。

```sh
python3 theme/tracks/lockscreen/tools/audit_export.py \
  theme/tracks/lockscreen/exports/农历锁屏单模块测试_6.theme

python3 theme/tracks/lockscreen/tools/audit_export.py \
  theme/tracks/lockscreen/exports/农历锁屏交互测试_6.theme --interaction

python3 theme/tracks/lockscreen/tools/audit_export.py \
  theme/tracks/lockscreen/exports/农历锁屏交互优化_6.theme --interaction --flashlight
```
