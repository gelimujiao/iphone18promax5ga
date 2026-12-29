# iphone18promax5ga（运营商 5GA 助手 · v1.4.3 融合加固版）

美版 iPhone 18 Pro Max（X80 基带）运营商 5G / 5GA 参数配置工具，纯本地运行、无联网上报，遵循 **GPL-3.0-or-later** 开源协议发布。

## 特别致谢与来源声明

> 本项目完全基于大佬 **[@biglod](https://github.com/biglod)** 的开源项目 **[biglod/iphone18promax5ga](https://github.com/biglod/iphone18promax5ga)**（已同步至上游 **`v1.4.3 (build 17)`**，commit `758bde1`）进行学习、代码审计、融合优化与工程化加固。

在此向原作者 **@biglod** 致以最诚挚的敬意与感谢：

- 大佬率先完成了美版 iPhone X80 基带官方 `PRI 6.2.162` 适配与签名对齐、官方 `74.0.2` IPCC 深度合并还原（完整保留 `IMSConfig.Signaling` 信令参数）、四家运营商「独立 5G（SA）」与「VoNR」开关开启、原生毛玻璃 UI 与自动深色模式、动态 Overlay 版本匹配、官方纯净兜底还原与强力重置、27 项素材自检、以及双卡隔离与 `SafeBackups` 安全备份架构。
- 整个项目的核心思路、底层原理、参数研究与稳定版本迭代均归功于 **@biglod** 的硬核钻研与无私开源分享。

请同时阅读随仓与随包附带的上游声明文件：[STATEMENT.md](STATEMENT.md)、[NOTICE.txt](NOTICE.txt) 与 [LICENSE](LICENSE)。

底层开源组件致谢：

- **biglod/iphone18promax5ga（上游原作）** — by [@biglod](https://github.com/biglod), GPL-3.0-or-later  
  来源：https://github.com/biglod/iphone18promax5ga
- **hotd0g** — by Simon Münch ([@lostfnm](https://github.com/lostfnm)), GPL-3.0-or-later  
  来源：https://github.com/lostfnm/hotd0g
- **worse_query / WQ Files (WQAccess)** — by Taj C ([@forcequitOS](https://github.com/forcequitOS)), GPL-3.0-or-later  
  来源：https://github.com/forcequitOS/worse_query
- 运营商 Bundle / Overlay 软链与配置适配思路亦参考自 **CarrierLab** 等社区开源项目。

## 图文使用教程

| 1. 安装与安全备份 | 2. 一键开启 5G/5GA |
| :---: | :---: |
| ![教程 1/4：安装与安全备份](docs/tutorial/01_install_and_backup.jpg) | ![教程 2/4：一键开启 5G/5GA](docs/tutorial/02_enable_5ga.jpg) |

| 3. 关机重启与独立 5G | 4. 常见问题与安全恢复 |
| :---: | :---: |
| ![教程 3/4：关机重启与独立 5G](docs/tutorial/03_reboot_and_settings.jpg) | ![教程 4/4：常见问题与安全恢复](docs/tutorial/04_troubleshooting_and_restore.jpg) |

## 未签名安装包获取

- **本仓库云端自动构建（GitHub Actions）**：  
  前往 [Actions 构建页](https://github.com/gelimujiao/iphone18promax5ga/actions/workflows/build-ipa.yml)，下载最新绿色构建记录下的 Artifact **`Operator5GA_1.4.3_b17_unsigned.ipa`**。
- **原仓库正式 Release 对照**：  
  [biglod/iphone18promax5ga v1.4.3 (build 17)](https://github.com/biglod/iphone18promax5ga/releases/tag/v1.4.3)
- **历史稳定版备用**：  
  [Operator5GA_1.3.3_unsigned.ipa](packages/Operator5GA_1.3.3_unsigned.ipa)

> 请使用爱思助手 Apple ID 签名、AltStore / SideStore 等方式**使用你自己的账号自签**后安装。请勿下载或使用他人代签安装包，严禁收费代刷或倒卖。

## 本仓库相对上游 v1.4.3 (build 17) 的改动说明（2026-12-29）

依据 GPL-3.0 第 5(a) 条及 `STATEMENT.md` 声明要求，明确列出本仓库在完整融合上游 `v1.4.3 (build 17)` 后叠加的修改（所有改动均不暗示由原作者背书）：

1. **运营商 Overlay 底稿归一化（补齐 VoNR）**：更新 `scripts/normalize_carrier_configs.py`，在保持 `Show5GStandaloneSwitch = YES`、`Enable5GStandaloneByDefault = YES`、`ShowVoNRSwitch = YES`、`SupportsVoNR = YES`、`NRCA` 前提下，清理合并残留 `_Exclude` 指令键、补齐四家完整 `SupportedSIMs`（移动 `46004/46013`、联通 `46006/46010`、电信 `46003/46005/46012`），并让 `cbn_73_fallback.plist` 与 52 键 `cbn_official_base.plist` 对齐。
2. **修复上游仍存在的锁、写入与兜底恢复隐患**：
   - 7 处 `__attribute__((cleanup(SA_NSUnlockCleanup)))` 全部改为异常安全的 `@try / @finally` 解锁（消除 arm64 ARC 抛异常时 `_opLock` 永久死锁风险），`importBackupFromURL:` 与 `installForSlot:` 统一使用 `tryLock`。
   - 修复 `SA_WriteInPlace` 两处 `*errOut = SA_MakeError(...)` 类型误用与 `S_ISREG(st.st_mode)` 旧 `stat` 误判，补齐新建文件遇 `EACCES/EPERM` 父目录解锁重试。
   - 修复 `restoreOfficialCleanFallbackUnlocked:` 在 `useSlot == nil` 时可能误改异网副卡自建目录软链的隐患，并修复 `preDir/manifest.json` 缺少 `nil` 保护的问题。
   - 修复 `installOtherCarrierForSlot:` 预写入未创建软链污染 `original_baseline/created.json` 与末尾 `JSONObjectWithData:nil` 风险；广电分支补齐 `otherRefs` 异网隔离；单卡恢复补齐 `created.json` 护栏、双卡同运营商保留共享 PRI 与 `pre_restore_*` 自动安全点。
   - 新增 `SA_JsonBool` / `SA_JsonUInt` 与 `NSString` 类型校验防 `NSNull`/畸形 JSON 崩溃；`importBackupFromURL:` 仅落盘 manifest 引用文件；`carrierObjectForSlot:` 兼容 iOS 13+ 服务键并过滤 `65535`/`--`；`statusWithSlot:` 优先按当前激活软链判定状态。
3. **UI、诊断与静态门禁完善**：
   - 修复指南标题换行、赞赏页 `(__bridge void *)sender`、授权失败日志条件格式串、进度日志字素簇安全截断、跨线程 `_refreshInFlight` 同步、PLMN 菜单补齐 `46013/46012` 与联动修复、动态读取 `Info.plist` 版本号；`LogsViewController` 异常页合并 `crash_signal.log`；`CBNExportDiagnostics` 纳入 `engine_log.txt` 与 `deep_diag_latest.txt`（末尾 256 KB 限额）。
   - `scripts/verify_repo.py` 融合上游 `v1.4.3` 全部检查与本仓库编译器级门禁（底稿归一化、静态 C 声明顺序、完整多段 `@selector`、禁 `cleanup`/`ws->`/`@available`、纯 LF 行尾）。
   - 新增 4 张图文使用教程（`docs/tutorial/`）。

## 使用要点

- **适用前提**：美版**有锁**机器仍需配合原有可用的卡贴/解锁环境，**本工具不破解运营商网络锁**。
- **核心流程**：自签安装 → 先在「安全备份与恢复」新建备份 → 点对应卡片「开启 5G/5GA」 → **手动关机等屏幕全黑 10 秒再开机** → 设置「语音与数据」选择「启用 5G」或「自动 5G」→ 等待 1～2 分钟注册网络。
- **排障与日志**：点右上角日志图标 →「生成体检」→「分享」可直接导出诊断 `.txt`；「安全备份与恢复」内置「官方纯净底稿（兜底）」与「强力重置」（有锁卡贴机慎用）。
- **风险声明**：修改系统运营商配置存在导致短暂无服务等风险，**刷机风险自负**。

## 本地静态校验

```bash
python scripts/verify_repo.py
python scripts/normalize_carrier_configs.py --check
```

## 开源协议

本项目整体以 **GPL-3.0-or-later** 协议发布（详见 [LICENSE](LICENSE)、[NOTICE.txt](NOTICE.txt) 与 [STATEMENT.md](STATEMENT.md)）。二次使用与分发请遵循 GPL-3.0 协议，完整保留 **@biglod** 及所有上游原作者署名与对应源代码。
