# iphone18promax5ga（运营商 5GA 助手 · 增强加固版）

美版 iPhone 18 Pro Max（X80 基带）运营商 5G / 5GA 参数配置工具，纯本地运行、无联网上报，遵循 **GPL-3.0-or-later** 开源协议发布。

## 特别致谢与来源声明

> 本项目完全基于大佬 **[@biglod](https://github.com/biglod)** 的开源项目 **[biglod/iphone18promax5ga](https://github.com/biglod/iphone18promax5ga)**（`v1.4.0 (build 14)` 基线）进行学习、代码审计与工程化加固。

在此向原作者 **@biglod** 致以最诚挚的敬意与感谢：

- 大佬率先完成了美版 iPhone X80 基带官方 `PRI 6.2.162` 适配与签名对齐、官方 `74.0.2` IPCC 深度合并还原（完整保留 `IMSConfig.Signaling` 信令参数）、四家运营商「独立 5G（SA）」开关显式开启、以及双卡隔离与 `SafeBackups` 安全备份架构。
- 整个项目的核心思路、底层原理、参数研究与稳定基线均归功于 **@biglod** 的硬核钻研与无私开源分享。没有大佬的铺路，就没有这个工具。

同时感谢以下底层开源组件与社区项目作者（保留完整署名与协议声明，详见 `NOTICE.txt` 与 `LICENSE`）：

- **biglod/iphone18promax5ga（原作上游）** — by [@biglod](https://github.com/biglod), GPL-3.0-or-later  
  来源：https://github.com/biglod/iphone18promax5ga
- **hotd0g** — by Simon Münch ([@lostfnm](https://github.com/lostfnm)), GPL-3.0-or-later  
  来源：https://github.com/lostfnm/hotd0g
- **worse_query / WQ Files (WQAccess)** — by Taj C ([@forcequitOS](https://github.com/forcequitOS)), GPL-3.0-or-later  
  来源：https://github.com/forcequitOS/worse_query
- 运营商 Bundle / Overlay 软链与配置适配思路亦参考自 **CarrierLab**、**LockIPCC** 等社区开源项目。

## 适用说明

- **已实测（原作基线）**：中国移动（46000，n41 频段跑出 5GA）、中国广电（46015）5GA 正常激活与驻留。
- **适配备用（未经真机插卡实测）**：中国联通、中国电信按相同原理完成官方参数适配，不保证所有环境可用。
- **适用前提**：美版**有锁**机器仍需配合原有可用的卡贴/解锁环境，**本工具不破解运营商网络锁**。

## 本仓库在原作 v1.4.0 基础上的优化与加固

在完全保留原作核心方案与 27 项 SHA-256 锁定官方原件不动的前提下，本仓库做了以下工程化修复与安全加固：

1. **运营商 Overlay 底稿归一化**
   - 新增 `scripts/normalize_carrier_configs.py`，以 SHA-256 锁定的官方 `carrier.plist` + `overrides_V53_V54_V57.plist` 为唯一数据源生成 Overlay 底稿。
   - 清理合并残留的 `_Exclude` 指令键与被排除字段（联通 `EnableLTEAfterUpgrade`；电信 `CDMAInternationalRoaming`、`EnableLTEAfterUpgrade`、`AttachAPN.3GPP2`）。
   - 补齐四家完整 `SupportedSIMs`（移动 `46004/46013`、联通 `46006/46010`、电信 `46003/46005/46012`），`cbn_73_fallback.plist` 与 52 键 `cbn_official_base.plist` 保持完全一致。
2. **底层写入与并发安全修复**
   - 修复 `SA_WriteInPlace` 中 `errOut` 指针类型误用（`NSError *` → `NSString *`）与 `S_ISREG(st.st_mode)` 误判旧 `stat` 结构体的问题；新建文件遇 `EACCES/EPERM` 时自动解锁父目录重试。
   - 将 `log:` 中 `NSDateFormatter` 移入 `@synchronized (self)`，`usbTaskRunning` 改为 `atomic`。
   - 全量移除 arm64 ARC 异常展开可能永久死锁 `_opLock` 的 `__attribute__((cleanup(...)))`，改为 `@try / @finally` 解锁（`installForSlot:` 同步改用 `tryLock` 防重入）。
   - 补齐 `SA_SafeSingleFilename`、`SA_FormatBackupStamp` 前向声明，消除 `clang-17` 严格 C 编译顺序报错。
3. **双卡隔离与备份恢复加固**
   - 广电 `installForSlot:` 补齐异网副卡 `otherRefs` 隔离保护；修复 `installOtherCarrierForSlot:` 预写入未创建软链/文件污染 `original_baseline/created.json` 的 Bug，改为实际创建成功后登记。
   - 首次生成 `original_baseline` 改为覆盖双卡全部 Overlay、目录与素材；安装失败时不再加锁目录或污染 `last_install_snapshot.txt`，并在回滚前落盘 `created.json`。
   - `restoreFromSnapshotDirUnlocked:` 增加全路径边界校验（经 `SA_NormalizePrivateVar` 归一化）并如实上报失败项（失败时保留目录可写便于重试）；单卡恢复增加 `created.json` 护栏（绝不误删系统原生 Overlay）、双卡同运营商保留共享 PRI 素材并自动保存 `pre_restore_*` 安全点。
   - 修复 `installOtherCarrierForSlot:` 末尾 `JSONObjectWithData:nil` 崩溃风险；新增 `SA_JsonBool` / `SA_JsonUInt` 与字符串类型校验防止 `NSNull` / 畸形 JSON 崩溃；`importBackupFromURL:` 加锁、读后 32 MB 限额校验并仅落盘 manifest 引用文件。
4. **状态检测、UI 与 CI 门禁完善**
   - `carrierObjectForSlot:` 兼容 iOS 13+ 服务键并过滤 `65535` / `--` 占位值；`statusWithSlot:carrierType:` 优先依据当前激活软链判定，防止非激活兄弟文件掩盖软链回退。
   - 修复 `TextDetailViewController` 标题行缺少换行导致的排版粘连；`DonateViewController` 移除 `(__bridge void *)sender` 并为主页赞赏保存添加防连点锁。
   - `LogsViewController` 异常页合并显示 `crash_signal.log` 并新增右上角「分享」导出诊断汇总（`CBNExportDiagnostics` 纳入 `engine_log.txt` 与 `deep_diag_latest.txt`，末尾 256 KB 限额）。
   - 版本展示动态读取 `Info.plist`；进度日志采用字素簇安全截断；跨线程同步 `_refreshInFlight` 与 `_manualType*`；PLMN 菜单补齐 `46013` / `46012` 并修复运营商切换与未知运营商联动。
   - `scripts/verify_repo.py` 升级编译器级静态门禁（静态 C 声明顺序、完整多段 `@selector`、禁 `__attribute__((cleanup(`、`ws->`、`@available`、`.sh/.yml/.yaml` 纯 LF 行尾、官方源合并一致性）；`scripts/build_ipa_linux.sh` 校验全部 23 个唯一官方源素材（27 项锁定部署项）。

## 未签名安装包获取

- **本仓库云端自动构建（GitHub Actions）**：  
  前往 [Actions 构建页](https://github.com/gelimujiao/iphone18promax5ga/actions/workflows/build-ipa.yml)，点击最新绿色构建记录即可下载 Artifact `Operator5GA_1.4.0_b14_unsigned.ipa`。
- **原仓库正式 Release 对照**：  
  [biglod/iphone18promax5ga v1.4.0 (build 14)](https://github.com/biglod/iphone18promax5ga/releases/tag/v1.4.0)
- **历史稳定版备用**：  
  [Operator5GA_1.3.3_unsigned.ipa](packages/Operator5GA_1.3.3_unsigned.ipa)

> 请使用爱思助手 Apple ID 签名、AltStore / SideStore 等方式**使用你自己的账号自签**后安装。请勿下载或使用他人代签安装包，严禁收费代刷或倒卖。

## 原理简述

美版 iPhone 18 Pro Max 采用与 iPhone 17 系列相同的 X80 基带。本工具利用 hotd0g / worse_query 获取系统运营商配置目录的临时访问权限，在**不修改基带固件、不破坏系统签名**的前提下：

1. 写入匹配基带的官方 **PRI** 文件（`6.2.162`）及配套官方签名；
2. 以官方 `74.0.2` IPCC（`carrier.plist` 与 `overrides` 递归深度合并）还原纯净配置底稿，完整保留 `IMSConfig.Signaling` 官方 IMS 信令参数；
3. 将 `73.0` 与 `74.0.2` Overlay 统一写入，统一显式开启「独立 5G」开关（`Show5GStandaloneSwitch = YES`、`Enable5GStandaloneByDefault = YES`、`DataIndicatorOverrideForNRMmwave = 'NRCA'`），并保持原生运营商 Bundle 软链指向；
4. 开启目录防回写锁（`0555 + uchg`），写入完成后持久保存在系统中，App 签名 7 天到期也不影响已生效配置。

## 使用方法

1. 使用你自己的 Apple ID 自签 `Operator5GA_1.4.0_b14_unsigned.ipa` 并安装。
2. 打开 App（纯本地运行，无任何联网上报），主页自动识别卡 1 / 卡 2 运营商。
3. 建议先在「安全备份与恢复」中创建一份手动备份兜底。
4. 点击对应卡片 **「开启 5G/5GA」**（若出现能上网但打不了电话，先确认「更改 → PLMN 归属域」为「自动」，或手动切换对应 PLMN 后重新写入）。
5. 写入成功后**手动关机再开机**（滑动关机，等屏幕全黑约 10 秒后再按电源键开机）。
6. 开机后进入「设置 → 蜂窝网络 → 对应 SIM → 蜂窝数据选项（语音与数据）」，选择「启用 5G」或「自动 5G」，等待 1～2 分钟网络注册。
7. 如需还原：点击对应卡片的「恢复配置」（单卡独立恢复，不回滚另一张卡配置），或进入「安全备份与恢复」恢复指定快照，再手动关机重启。

**从废弃旧版 `v1.3.6～v1.3.9` 变 LTE 自救步骤**：  
同包名覆盖安装 → 先在「安全备份与恢复」新建一份备份 → 确认「更改 → PLMN 归属域」为「自动」→ 点「开启 5G/5GA」→ 手动关机等 10 秒再开机（若仍不行，先在备份管理恢复最早的 `[基线]` 重启后再开）。

## 调试与日志

App 内置数据线 USB 日志通道（保持 App 在前台运行）：

- 沙盒 `Documents/engine_log.txt`：工具执行日志。
- 沙盒 `Documents/deep_diag_latest.txt`：详细配置体检报告（可在 App「日志 → 体检 → 生成体检」生成）。
- App「日志」页右上角支持一键「分享」导出诊断日志汇总。
- 可使用 `pymobiledevice3 apps pull <bundle_id> Documents/engine_log.txt ./engine_log.txt`（house_arrest 方式）或 Xcode / 爱思文件管理读取。

## 本地静态校验

```bash
python scripts/verify_repo.py
python scripts/normalize_carrier_configs.py --check
```

## 风险声明

- 修改系统运营商配置存在导致短暂无服务、配置回滚等风险；工具虽提供自动备份与失败回滚，但**刷机风险自负**。
- iOS 系统大版本升级、抹除设备后配置可能被还原或失效，请勿在配置异常时强行升级系统。

## 开源协议

本项目整体以 **GPL-3.0-or-later** 协议发布（详见 [LICENSE](LICENSE) 与 [NOTICE.txt](NOTICE.txt)）。二次使用与分发请遵循 GPL-3.0 协议，完整保留 **@biglod** 及所有上游原作者署名、本说明与许可证，并公开对应源代码。
