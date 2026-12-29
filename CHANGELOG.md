# Changelog

所有重要变更均记录于此。版本号遵循 `<CFBundleShortVersionString> (build <CFBundleVersion>)`。

## [1.4.3-hardened] (build 17) - 2026-12-29

基于上游 `biglod/iphone18promax5ga` **v1.4.3 (build 17)**（commit `758bde1`）完整同步融合，保留全部原生毛玻璃 UI、自动深色模式、VoNR 开关、动态 Overlay 版本匹配、官方兜底还原、二级强力重置、旧快照清理、27 项素材自检、桌面图标与 `STATEMENT.md` / GPL-3.0 版权声明，并叠加以下底稿归一化、Bug 修复与门禁加固：

- **底稿归一化（补齐 VoNR）**：更新 `scripts/normalize_carrier_configs.py` 同步写入 `ShowVoNRSwitch = True` / `SupportsVoNR = True`，重新生成全部 Overlay 底稿，清理残留 `_Exclude` 指令键并补齐四家完整 `SupportedSIMs`（`cbn_73_fallback.plist` 与 52 键 `cbn_official_base.plist` 保持完全一致）。
- **修复上游 `v1.4.2–v1.4.3` 仍存在的真实隐患**：
  - 全量移除 7 处可能因异常展开导致 `_opLock` 永久死锁的 `__attribute__((cleanup(SA_NSUnlockCleanup)))`，统一改为 `@try / @finally` 解锁（`importBackupFromURL:` 与 `installForSlot:` 同步加 `tryLock`）。
  - 修复 `SA_WriteInPlace` 两处 `*errOut = SA_MakeError(...)` 指针类型误用与 `S_ISREG(st.st_mode)` 旧 `stat` 误判；补齐新建文件遇 `EACCES/EPERM` 父目录解锁重试。
  - 修复 `restoreOfficialCleanFallbackUnlocked:` 在 `useSlot == nil`（全双卡兜底）时可能误改另一张异网副卡自建目录软链的隐患（改为仅匹配当前运营商 `myPriDir`），并修复末尾 `preDir/manifest.json` 缺少 `nil` 保护的问题。
  - 修复 `installOtherCarrierForSlot:` 预填充 `allLinkSet` 污染 `original_baseline/created.json` 与 `snapDir/manifest.json` 缺少 `nil` 保护的问题；广电 `installForSlot:` 补齐异网 `otherRefs` 隔离；单卡恢复补齐 `created.json` 护栏、双卡同运营商保留共享 PRI 与 `pre_restore_*` 自动安全点。
  - 全面防范 `NSNull`/畸形 JSON 崩溃（`SA_JsonBool` / `SA_JsonUInt`、`bundle[@"format"]` 类型校验、读后 32 MB 限额校验、`importBackupFromURL:` 仅落盘引用文件）。
  - `carrierObjectForSlot:` 兼容 iOS 13+ 服务键并过滤 `65535`/`--` 占位值；`statusWithSlot:` 优先按激活软链判定，防止非激活兄弟文件掩盖软链回退；`SA_ApplyDirMode` 保留 `v1.4.1` 真实 `uchg errno` 日志。
  - `ViewController.m` 修复 `logHandler` 字素簇安全截断、`runInstallSlot:` 条件格式串、PLMN 菜单补齐 `46013`/`46012` 与未知运营商联动、`onChangeCarrier:` 主线程 `_isBusy` 保护、弹窗弱引用、动态版本号、`LogsViewController` 合并 `crash_signal.log`；`CBNExportDiagnostics` 纳入 `engine_log.txt` 与 `deep_diag_latest.txt`（末尾 256 KB 限额）。
- **门禁升级**：`scripts/verify_repo.py` 融合上游 `v1.4.3` 全部断言与本仓库严格门禁（底稿归一化一致性、静态 C 声明顺序、完整多段 `@selector`、禁 `__attribute__((cleanup(` / `ws->` / `@available` / `*errOut = SA_MakeError(`、纯 LF 行尾），修复 `telecom_official_base.plist` 期望值。
- **图文教程**：新增 4 张 3:4 竖版中文图文教程（`docs/tutorial/01_～04_*.jpg`）。

## [1.4.3] (build 17) - 2026-12-29

全面翻新原生玻璃质感 UI 与自动深色模式、修复写入等待阶段卡住与进度条跳变、动态适配未来 iOS Overlay 版本，并新增二级强力重置、旧快照清理与安装包自检。

### 新增与视觉升级
- **原生 UI 焕新与自动深色模式**：移除浅色锁定，全面适配系统深浅色切换；主界面、赞赏页、日志页统一铺设纯 UIKit 环境光晕毛玻璃底（`SA_InstallAmbientBackdrop`）与高光细边磨砂卡片（`SA_GlassCard`，`UIBlurEffectStyleSystemThinMaterial`），搭配原生胶囊 `UIButtonConfiguration` 按钮、SF Symbols 图标、触觉反馈、原生 `UIMenu`（含 PLMN 二级菜单）及 `UISheetPresentationController` 半屏赞赏弹层（赞赏二维码深色模式下保留纯白底确保扫码正常）。零新增系统框架、零图片资源膨胀，安装包较初版仅增约 6 KB。
- **动态 Overlay 版本匹配**：除预设 `73.0 / 74.0 / 74.0.2` 外，自动识别当前软链与目录内同运营商出现的任意新版本号（如后续系统升级的 `74.1 / 75.0`），同步写入并适配手动 PLMN 软链。
- **卡片副行直显生效版本与防回写锁**：启用后简洁展示如 `74.0.2 · 独立5G · VoNR · 已锁`（异常时高亮提示 `⚠️ 独立5G隐藏` / `⚠️ 未锁`）。
- **二级「强力重置」**：在「官方纯净底稿（兜底）」内提供「常规还原（推荐）」与「强力重置（清除自建 PRI 目录与失效/自建 prefs 软链，有锁卡贴机慎用）」。
- **清理旧自动快照**：备份管理页新增一键清理，始终保留 `original_baseline`、全部手动备份与最近 3 份自动快照。
- **安装包自检入口**：新增 `verifyBundledAssets`，启动时后台轻量自检一次（异常即弹窗提醒重下）；日志页底部新增「自检」按钮。

### 修复与体验优化
- **修复等待授权阶段「写入文件 6/6 卡住」与进度条体验**：权限重试由无上限循环收敛为最多 `3 × 1.0s`（总预算 `15s`，按 `100ms` 切片响应取消），等待授权阶段显示内联「取消」按钮；进度条改为 `5% → 20% → 100%` 连续过渡，点击状态行刷新改为单次授权尝试（`ensureSystemAccessOnce`）。
- **修复光晕底图导致导航栏大标题重叠**：`SA_InstallAmbientBackdrop` 占用 `self.view.subviews[0]` 后，恢复 `_scrollView.topAnchor` 至 `safeAreaLayoutGuide.topAnchor` 并显式绑定 `[self setContentScrollView:_scrollView forEdge:NSDirectionalRectEdgeAll]`，确保 iOS 15–27 大标题留白及滚动收起材质切换正常。
- **轮询减负**：主页 3 秒定时刷新缓存进程级授权状态，仅在未获授权、读不到 Overlay 或手动点击刷新时重新申请授权。
- **文案全面更新**：清理残留的「第 1 步 / 手动选择 ▾」「插数据线」「刚恢复显示」「新安全备份管理」等旧提示，统一改为右上角「更改」与免数据线分享 `.txt` 指引；`README.md` 更新为四家运营商均有正常可用样本。

## [1.4.2] (build 16) - 2026-12-28

修复备份/恢复系统多个真实隐患，新增官方纯净底稿兜底还原，并细化内置素材校验诊断。

### 新增
- **内置版权与开源声明**（随 commit `a2207fb` 合入本版发布包）：源码文件头、`Info.plist` (`NSHumanReadableCopyright`)、可执行文件版权常量、随包 `LICENSE` / `NOTICE.txt` / `STATEMENT.md`、主页「开源协议与版权声明」入口及日志/体检报告头部均标明作者 `biglod` 与官方仓库地址。
- **官方纯净底稿兜底还原**：在「安全备份与恢复 → 快捷操作」新增「恢复官方纯净底稿（兜底）」。当 `original_baseline` 已被旧版（`v1.3.4～v1.3.9`）或其他工具污染时，可不依赖历史备份直接写回官方 `iPhone17 74.0.2` 原生参数（去除跨目录 PRI 重定向、保留电信 `mnc011`、归位被误指到自建目录的 Bundle 软链、保留卡贴原有其它软链、重置该卡 PLMN 偏好到「自动」并解锁目录为 `0755`），执行前自动保存 `pre_restore_*` 安全点。
- **备份版本记录与轻量首页统计**：所有快照写入 `app_version`（旧版无版本的 `original_baseline` 在列表中明确标注 `旧版基线(可能已被旧版改动)`）；主页备份卡片改用 `backupCardSummary`，不再在主线程递归统计备份目录大小。
- **体检报告内置素材自检**：`deep_diag_latest.txt` 新增 `App 内置官方素材完整性自检` 小节，一次性核对四家全部 27 项内置素材。

### 修复
- **恢复过程不再静默吞错**：`restoreFromSnapshotDirUnlocked:` 检查并收集每条 `symlink` 与 `SA_WriteInPlace` 的失败原因，若任一项恢复失败则返回 `NO` 并明确报错（不再误弹「恢复完成 ✅」）。
- **首次 `original_baseline` 改为全量快照**：首次安装写入 `original_baseline` 时改为调用 `allKnownBackupDirs/Links/Overlays/ExtraFiles`，避免先装单卡后另一张卡原始文件缺失。
- **内置素材校验报错细分**（排查 `unicom_pri.der.pri` 报错）：提取 `SA_LoadAndVerifyBundledAsset`，严格区分「缺失/不可读（附系统错误）」「0 字节空文件」「长度/SHA-256 不符（附实得字节与前缀）」，并提示核对官方 Release 包与签名工具（不放宽 SHA-256 校验）。

## [1.4.1] (build 15) - 2026-12-28

针对 `v1.4.0` 发布后的用户反馈做的精准修复与诊断增强。

### 修复
- **恢复「独立 5G 语音（VoNR）」开关**：四家运营商 Overlay 底稿及广电/移动/联通/电信安装逻辑统一显式写入 `ShowVoNRSwitch = YES`、`SupportsVoNR = YES`；卡片副行同步提示 `VoNR已开` / `VoNR隐藏`（方便电信/联通通话异常用户手动关闭 VoNR 测试回退 VoLTE）。
- **覆盖 iOS `27.3.1` 的 `74.0` Overlay 文件**：`installOtherCarrierForSlot:` 必写清单由 `73.0 / 74.0.2` 扩展为 **`73.0 / 74.0 / 74.0.2`**；手动 PLMN 软链若原指 `74.0.plist` 则保留 `74.0` 后缀。
- **补全 `0555 + uchg` 防回写锁真实日志**：`SA_ApplyDirMode` 保存真实的 `chflags` `errno`（`e1`），不再被随后的 `SA_Lstat` 覆盖；移动/联通/电信与广电安装完成时均在 `engine_log.txt` 打印每个目录的 `mode`、`uchg` 状态与警告原因（仅在 `ok`/`writeOK` 时执行加锁）。
- **完善问题指南**：新增第 7 条「双卡 DSDS 通话无服务 / 30 秒无服务 / 提示无法上网 / 允许切换蜂窝数据与 VoNR 回退排查」。
- **门禁升级**：`scripts/verify_repo.py` 新增 `ShowVoNRSwitch` / `SupportsVoNR` 与 `74.0` 覆盖断言。
- **体验补全（保持 `1.4.1 build 15`）**：
  - 新增简洁蓝白 `5GA` 桌面图标（`AppIcon60x60@2x.png` 120×120、`AppIcon60x60@3x.png` 180×180，无透明通道 RGB PNG，配置 `CFBundleIcons`）。
  - `Info.plist` 补齐 `CFBundleLocalizations = ["zh_CN"]`，统一系统弹窗/分享/文件选择器中文按钮。
  - 「日志」页右上角新增 `.txt` 分享按钮，方便用户无数据线直接导出当前日志或深度体检报告。
  - 清理 `StandaloneEngine.m` `SA_PermDiag` 中未使用的 `fgid` 变量（自家源码零编译警告）。

## [1.4.0] (build 14) - 2026-12-27

基于稳定基线 `v1.3.3` 重新梳理与修复；此前 `v1.3.4～v1.3.9` 因稳定性与目录解锁回退问题已全部弃用。

### 新增
- **全新「安全备份与恢复」模块**：统一管理 `Documents/SafeBackups`（`safe_manual_v1`）与 `Documents/CBN5GA_Standalone_v6`（`original_baseline`、`install_*`、`pre_restore_*`）；支持创建备注快照、SHA-256 完整性校验、恢复前自动创建 `pre_restore_*` 安全点、单文件 `.cbnbackup.json` 导出与导入（32 MB 限额、单段文件名与 `dirs`/`links`/`overlays`/`extra_files` 越界拦截），兼容旧版 `dirs: {}` 手动备份并保护 `original_baseline` 不可删除。
- **双收款码赞赏切换**：新增 `Resources/donate_wechat.jpg`，主页赞赏卡与 `DonateViewController` 支持「支付宝 / 微信」切换并保存当前收款码。
- **Linux 云端自动构建与静态门禁**：新增 `.github/workflows/build-ipa.yml`、`scripts/build_ipa_linux.sh`、`stub_include/xpc/xpc.h`、`scripts/verify_repo.py` 及项目记忆文档（`AGENTS.md`、`docs/`、`CHANGELOG.md`）。

### 修复
- **四家运营商统一显式开启「独立 5G（SA）」开关**：覆盖移动 / 联通 / 电信 / 广电的 `73.0` 与 `74.0.2` Overlay（`Show5GStandaloneSwitch = YES`、`Enable5GStandaloneByDefault = YES`），保留 `NRCA`（5GA）标识；状态检测拆分 `sa_switch_on` / `sa_default_on` / `nrca_on` 并在卡片副行明确提示。
- **广电底稿缺失参数**：由官方 `CBN_cn.ipcc` 深度合并重建 `Resources/cbn_official_base.plist`，补齐缺失的 42 个 `IMSConfig` 子键；`cbn_73_fallback.plist` 补齐 `NRCA`。
- **中国移动非 `46000` 号段通话问题**：移除 `cmcc_official_742_clean.plist` 与自动模式中硬编码的 `IMSConfig.SIM.CarrierDomain`（`mnc000`），完全对齐官方 `CMCC_cn.ipcc`；PLMN 菜单补齐 `46004`。
- **双卡同运营商漏写共享 Overlay 与 `/var/mobile` 路径前缀误判**：`installOtherCarrierForSlot:` 不再通过 `otherRefs` 跳过同运营商共享的 `73.0`/`74.0.2`；全局引入 `SA_NormalizePrivateVar` 统一归一化 `/private/var/`。
- **UI 与安全细节**：统一 `安全备份与恢复` 与 `问题指南` 卡片节奏与内边距；去掉赞赏保存按钮硬编码 `250pt` 宽度；扩大 `更改` 热区；精简弹窗/菜单/日志页文案；备份页忙碌期间禁用侧滑返回；修复后台块直接解引用 `ws->_eng` 隐患。
- **CI 编译修复**：`build-ipa.yml` 改用 `ld64.lld-17 --version`；`stub_include/xpc/xpc.h` 补齐单一 `typedef const void *xpc_type_t;`；`build_ipa_linux.sh` 断言清单补入 `donate_wechat.jpg`。

## [1.3.4 ～ 1.3.9]（已弃用）
- 因引入过多异常（含手动关闭目录锁导致系统将广电软链改写至 `74.0.2.plist` 隐藏独立 5G 开关等）已全部弃用并停止提供。

## [1.3.3] (build 13) - 2026-12-27
- 移除联通自动模式硬编码 `mnc001`（修复 `46009` 等号码无法通话）。
- 新增手动「PLMN 归属域」选择器，联动对齐 `CarrierDomain`、`SupportedSIMs` 与 Overlay 软链。
- 修复「问题指南」整卡可点击区域。

## [1.3.2] (build 12) - 2026-12-27
- 修复部分设备因原生 Overlay 文件属主为 `root` 导致的 `EACCES (errno 13)`：新增同目录临时文件 + `rename` 原子替换兜底与权限诊断输出。

## [1.3.1] (build 11)
- 初始开源版本（GPL-3.0-or-later）：支持四家运营商官方纯净底稿与 PRI 对齐。
