# Changelog

所有重要变更均记录于此。版本号遵循 `<CFBundleShortVersionString> (build <CFBundleVersion>)`。

## [Unreleased]

### 修复
- **运营商 Overlay 底稿按官方 override 语义重新归一化**：新增 `scripts/normalize_carrier_configs.py`，以 SHA-256 锁定的官方 `carrier.plist` + `overrides_V53_V54_V57.plist` 为唯一数据源重新生成四家 `*_official_742_clean.plist` / `*_official_base.plist` / `cbn_73_fallback.plist`。
- **清理合并残留的 `_Exclude` 指令键**：此前合并底稿把 `_Exclude` 标记与已被排除的键一起写进了 Overlay（联通 `EnableLTEAfterUpgrade`；电信顶层 `CDMAInternationalRoaming`、`EnableLTEAfterUpgrade` 以及 `AttachAPN.3GPP2`），现按 override 语义删除被排除键且不残留 `_Exclude`。
- **补全各运营商 `SupportedSIMs`**：按引擎已支持的完整 PLMN 列表写入（移动补 `46004`/`46013`；联通补 `46006`/`46010`；电信补 `46003`/`46005`/`46012`），避免用户手动选择这些 PLMN 或对应号段时被系统判为不支持的运营商标识。
- **`cbn_73_fallback.plist` 与 `cbn_official_base.plist` 对齐**：旧兜底文件仅 21 键且 `IMSConfig` 结构残缺、硬编码 `mnc015` 域名；现与 52 键官方底稿保持一致，并统一开启独立 5G 与 `NRCA`。
- **门禁加固**：`scripts/verify_repo.py` 新增底稿与官方源合并一致性、`_Exclude` 不泄漏、`SupportedSIMs` 全覆盖、`DerPriFileVersion` 校验；同时修复 `telecom_official_base.plist` 误写为 `None` 的期望值。
- **底层写入与并发安全修复**：修复 `SA_WriteInPlace` 将 `NSError *` 误赋给 `NSString **` 与 `S_ISREG(st.st_mode)` 误判旧 `stat` 结构体的问题，并在新建文件遇到 `EACCES/EPERM` 时补一次父目录解锁重试；`log:` 内 `NSDateFormatter` 移入 `@synchronized (self)`；`usbTaskRunning` 改为 `atomic`。
- **双卡检测、状态判定与恢复安全性加固**：`carrierObjectForSlot:` 兼容 iOS 13+ 服务键并过滤 `65535`/`--` 占位值；`statusWithSlot:carrierType:` 改为优先依据当前激活软链判定，防止兄弟文件掩盖软链回退，并全面使用 `SA_NormalizePrivateVar`；`original_baseline` 首次备份改为覆盖双卡全部 Overlay 与素材；`installForSlot:` / `installOtherCarrierForSlot:` 失败时不再锁目录或污染 `last_install_snapshot.txt`，且在回滚前落盘 `created.json`；`restoreFromSnapshotDirUnlocked:` 增加全路径边界校验并如实上报失败项（保留目录可写以便重试）；单卡恢复新增 `created.json` 护栏（绝不误删系统原生 Overlay）、双卡同运营商保留共享 PRI 素材并自动保存 `pre_restore_*` 安全点；`verifyBackupAtPath:` 增加路径边界校验、`importBackupFromURL:` 加操作锁与读后大小校验；清理 `installForSlot:` 内不可达的死代码分支。
- **UI、日志与 CI 完善**：修复 `TextDetailViewController` 标题行缺少换行导致的排版粘连；`DonateViewController` 移除 `(__bridge void *)sender` 并为主页赞赏保存添加防连点锁；`LogsViewController` 异常页合并展示 `crash_signal.log` 并新增右上角「分享」导出诊断汇总；`CBNExportDiagnostics` 纳入 `engine_log.txt` 与 `deep_diag_latest.txt`（单文件末尾 256KB 限额）；版本展示全部改为动态读取 `Info.plist`；进度日志改用字素簇安全截断；跨线程同步 `_refreshInFlight`（含 `isRefreshInFlight`）与 `_manualType*`；PLMN 菜单补齐 `46013`/`46012` 并修复切换运营商/未知运营商选择 PLMN 的联动；补齐 `SA_SafeSingleFilename`/`SA_FormatBackupStamp` 前向声明修复 `clang-17` 编译顺序错误；`SA_PrepareDirWritable`/`SA_ApplyDirMode`/`carrierTypeForSlotAuto:`/`restoreFromSnapshotDirUnlocked:`/`restoreForSlot:` 全面接入 `SA_NormalizePrivateVar`；`build-ipa.yml`、`build_ipa_linux.sh` 与 `verify_repo.py` 新增静态 C 声明顺序、完整多段 `@selector` 与 `.sh/.yml/.yaml` 纯 LF 行尾门禁。
- **第三轮深度审计 Bug 修复**：移除 arm64 ARC 下异常展开可能永久死锁 `_opLock` 的 `__attribute__((cleanup(SA_NSUnlockCleanup)))`，全量改为 `@try/@finally`（`installForSlot:` 改用 `tryLock` 防重入）；广电 `installForSlot:` 补齐异网副卡 `otherRefs` 隔离；修复 `installOtherCarrierForSlot:` 预写入未创建软链/文件污染 `original_baseline/created.json` 的 Bug，改为实际创建成功后登记；修复 `installOtherCarrierForSlot:` 末尾 `JSONObjectWithData:nil` 崩溃风险；新增 `SA_JsonBool`/`SA_JsonUInt` 与字符串类型校验全面防范 `NSNull`/异常 JSON 崩溃，`importBackupFromURL:` 仅落盘 manifest 引用文件；`pollUsbTaskTick` 安全解析 `grant` 并修正 `finished_at` 记录时机；修复 `BackupManagerViewController` 弹窗强引用循环与文件选择器忙碌重入，`onChangeCarrier:` 主线程刷新增加 `_isBusy` 保护；`verify_repo.py` 新增禁止 `__attribute__((cleanup(...)))` 门禁。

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
