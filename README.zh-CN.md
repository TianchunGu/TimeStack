# TimeStack 简体中文版

基于 [planBe/TimeStack](https://github.com/planBe/TimeStack) 的开源分支，保留上游倒计时、正向计时、悬浮窗和菜单栏控制功能，新增简体中文界面。原项目与本分支继续使用 [MIT 许可证](LICENSE)，原作者为 Michael Wild / plan Be creative。

## 中文支持

- 菜单栏面板、悬浮窗、动态按钮、显示精度、时间单位、提示音名称、鼠标悬停提示、音频选择对话框和恢复默认设置对话框均提供简体中文。
- 使用标准 `en.lproj` / `zh-Hans.lproj` 语言资源，中文系统自动显示简体中文，英文系统显示英文。
- 可在 macOS「系统设置 → 通用 → 语言与地区 → 应用程序」中为 TimeStack 单独选择语言，修改后重启应用。
- 翻译仅改变显示文字；计时逻辑、保存键名、提示音内部标识和用户文件名保持原样。

## 本机构建

需要 macOS 及 Apple Command Line Tools（提供 `swiftc`、macOS SDK、`sips`、`iconutil` 与 `codesign`），以及 Python 3。本分支的命令行构建路径使用支持 `-default-isolation` 的 Swift 6.2 或更新版本，不依赖完整 Xcode 或第三方运行库。

```bash
python3 scripts/check-localization.py
python3 scripts/test-logic.py
python3 scripts/build-local.py
```

产物为 `build/local/TimeStack.app`，按本机架构编译。脚本只构建，不安装，也不更改用户设置。

若当前默认 SDK 出现 `SwiftUIMacros.StateMacro` 缺失错误，可显式使用本机已安装且可用的 SDK，例如此次验证使用的 macOS 26.5 SDK：

```bash
python3 scripts/build-local.py \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

无需修改系统 `xcode-select`，也无需下载或替换 SDK。使用其他 SDK 时，应填写该机器上真实存在的路径。

上游的 Xcode / XcodeGen 构建路径仍保留。修改项目设置后，执行 `xcodegen generate` 重新生成已纳入版本控制的 Xcode 工程；语言资源会自动被纳入工程。

## 安装与设置

从本分支的 [GitHub Releases](https://github.com/TianchunGu/TimeStack/releases/latest) 下载中文版。首个发布版为 **1.0.1 / Apple Silicon（arm64）**，提供 DMG、ZIP、`SHA256SUMS.txt` 和 `BUILD-INFO.json`。Intel Mac 不适用这个二进制包，可按上文在 Intel Mac 上自行构建。

推荐下载 DMG，打开后将「TimeStack 中文版.app」拖到「Applications」；也可以下载 ZIP 后解压并把应用拖到「应用程序」。两种格式都只包含应用、安装说明和许可证，不包含个人设置。需要核验下载文件时，将校验文件和三个附件放在同一目录，执行 `shasum -a 256 -c SHA256SUMS.txt`。

先退出已运行的 TimeStack，将旧应用备份，再把构建产物复制到「应用程序」。本分支使用独立的 `io.github.TianchunGu.TimeStack` 应用标识，不读取或覆盖上游应用的设置，首次启动需要按偏好重新设置。

若只需正向计时，在菜单栏面板取消「显示倒计时」，保留「显示正向计时」，然后点击正向计时区域的「开始」。隐藏倒计时只控制显示；「全部开始」仍会同时启动两个计时器。

本机构建保留 App Sandbox 和用户主动选择音频文件的只读权限，采用本机 ad-hoc 签名，不包含上游作者的 Developer ID，也未经 Apple 公证。当前 Release 提供这一构建形式，下载后可能被 macOS 阻止首次打开；请核对来源和校验文件，按系统提示处理。面向更广泛用户的分发应使用维护者自己的 Developer ID 签名并公证。不要以关闭 Gatekeeper 或删除系统隔离标记作为安装步骤。

## 制作发布包

打包脚本需要 Python 3.11 或更新版本。在工作区干净且必要改动已提交的情况下执行：

```bash
python3 scripts/package-release.py \
  --sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk
```

脚本从当前提交重新构建应用，生成 DMG / ZIP，检查签名、ZIP 解压结果、DMG 只读挂载结果和全部应用文件的 SHA-256，再输出校验文件与构建清单。产物在 `build/releases/v<版本>/`，不会自动发布。为保护已发布文件，已有同版本输出目录时会停止；重新制作请先保全或移动旧目录。

## 验证

`check-localization.py` 检查两种语言的键集合、重复项、空翻译、源码引用和格式占位符。`test-logic.py` 在临时 SwiftPM 工程中运行上游的计时与格式化测试，不启动应用，也不读取应用的真实设置。`build-local.py` 构建后检查应用签名。

英文界面和上游功能说明参见 [README](README.md)。
