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

#import <UIKit/UIKit.h>
#import "AppDelegate.h"
#import "CBNTrace.h"

__attribute__((used)) static const char kCBN5GCopyrightNotice[] =
    "iphone18promax5ga | Copyright (C) 2026 biglod <biglod@163.com> | "
    "https://github.com/biglod/iphone18promax5ga | SPDX-License-Identifier: GPL-3.0-or-later";

int main(int argc, char * argv[]) {
    CBNTraceInit();
    CBNTraceLog(@"main() calling UIApplicationMain");
    @autoreleasepool {
        return UIApplicationMain(argc, argv, nil, NSStringFromClass([AppDelegate class]));
    }
}
