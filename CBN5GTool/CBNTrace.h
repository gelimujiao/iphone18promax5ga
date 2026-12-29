/*
 * iphone18promax5ga (Operator 5GA Helper / 运营商5GA助手)
 * Copyright (C) 2026 biglod <biglod@163.com>
 * Official Repository: https://github.com/biglod/iphone18promax5ga
 * SPDX-License-Identifier: GPL-3.0-or-later
 *
 * This file is part of Operator 5GA Helper, distributed under the GNU General
 * Public License v3.0 or later (see LICENSE and NOTICE.txt in the repository).
 * Third-party components in Vendor/WQAccess remain under their respective authors'
 * copyrights (see NOTICE.txt).
 *
 * Redistribution or modification (including commercial/bundled distribution)
 * must preserve all copyright/license notices and provide Corresponding Source
 * per GPL-3.0 Sections 4-6. Misrepresenting origin or removing legal notices
 * terminates the license per Section 8 and may violate applicable law.
 */

#import <Foundation/Foundation.h>

#ifdef __cplusplus
extern "C" {
#endif

// 在 main() 第一行调用：初始化启动日志与全局崩溃兜底（写入 App 的 Documents 目录）
void CBNTraceInit(void);
// 记录关键步骤：立即追加写入 Documents/boot_trace.log，并更新当前步骤指针供崩溃信号记录
void CBNTraceLog(NSString *fmt, ...) NS_FORMAT_FUNCTION(1, 2);
// 生成一份汇总诊断文件到 Documents/诊断日志汇总.txt，方便用户在「文件」App 中直接分享
NSString *CBNExportDiagnostics(void);

#ifdef __cplusplus
}
#endif
