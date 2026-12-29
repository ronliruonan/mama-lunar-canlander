// Private build directory supplied by build_capsule_theme.py. Coordinates use a 1080 px design width.
#import <AppKit/AppKit.h>
#import <CoreText/CoreText.h>
#define F(s, ...) [NSString stringWithFormat:(s), __VA_ARGS__]

#define WHITE 0xffffff
#define INK 0x101d27
NSColor *color(int rgb, double a) {
    return [NSColor colorWithSRGBRed:((rgb >> 16) & 255) / 255.0
                               green:((rgb >> 8) & 255) / 255.0
                                blue:(rgb & 255) / 255.0
                               alpha:a];
}
NSBitmapImageRep *start(int w, int h) {
    NSBitmapImageRep *b = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
                                                                  pixelsWide:w
                                                                  pixelsHigh:h
                                                               bitsPerSample:8
                                                             samplesPerPixel:4
                                                                    hasAlpha:YES
                                                                    isPlanar:NO
                                                              colorSpaceName:NSDeviceRGBColorSpace
                                                                 bytesPerRow:0
                                                                bitsPerPixel:0];
    [NSGraphicsContext saveGraphicsState];
    [NSGraphicsContext setCurrentContext:[NSGraphicsContext graphicsContextWithBitmapImageRep:b]];
    [NSGraphicsContext currentContext].imageInterpolation = NSImageInterpolationHigh;
    return b;
}
CGFloat height;
void finish(NSBitmapImageRep *b, NSString *file) {
    [NSGraphicsContext restoreGraphicsState];
    NSData *d = [b representationUsingType:NSBitmapImageFileTypeJPEG
                                properties:@{
                                    NSImageCompressionFactor : @0.96
                                }];
    if (![d writeToFile:file atomically:YES])
        abort();
}
void box(double x, double y, double w, double h, double r, int rgb, double a) {
    [color(rgb, a) setFill];
    [[NSBezierPath bezierPathWithRoundedRect:NSMakeRect(x, height - y - h, w, h) xRadius:r
                                     yRadius:r] fill];
}
void photo(NSString *path, double x, double y, double w, double h, double r) {
    NSImage *im = [[NSImage alloc] initWithContentsOfFile:path];
    if (!im)
        abort();
    [NSGraphicsContext saveGraphicsState];
    NSRect frame = NSMakeRect(x, height - y - h, w, h);
    [[NSBezierPath bezierPathWithRoundedRect:frame xRadius:r yRadius:r] addClip];
    [im drawInRect:frame fromRect:NSZeroRect operation:NSCompositingOperationSourceOver fraction:1];
    [NSGraphicsContext restoreGraphicsState];
}
void type(NSString *text, NSString *face, double size, double x, double cy, double anchor, double kern,
          int ink) {
    NSFont *font = [NSFont fontWithName:face size:size];
    if (!font) {
        NSLog(@"Missing %@", face);
        abort();
    }
    NSAttributedString *att =
        [[NSAttributedString alloc] initWithString:text
                                        attributes:@{
                                            NSFontAttributeName : font,
                                            NSForegroundColorAttributeName : color(ink, 1),
                                            NSKernAttributeName : @(kern)
                                        }];
    CTLineRef line = CTLineCreateWithAttributedString((__bridge CFAttributedStringRef)att);
    CGRect rect = CTLineGetBoundsWithOptions(line, kCTLineBoundsUseGlyphPathBounds);
    double xx = x - anchor * rect.size.width, yy = height - cy - rect.size.height / 2;
    CGContextRef c = NSGraphicsContext.currentContext.CGContext;
    CGContextSaveGState(c);
    CGContextSetTextMatrix(c, CGAffineTransformIdentity);

    CGContextSetTextPosition(c, xx - rect.origin.x, yy - rect.origin.y);
    CTLineDraw(line, c);
    CGContextRestoreGState(c);
    CFRelease(line);
}
void sprig(double ox, double cy, int dir, int rgb) {
    [NSGraphicsContext saveGraphicsState];
    NSAffineTransform *tr = [NSAffineTransform transform];
    [tr translateXBy:ox yBy:height - cy];
    [tr scaleXBy:dir yBy:1];
    [tr concat];
    [color(rgb, .94) set];
    NSBezierPath *stem = [NSBezierPath bezierPath];
    stem.lineWidth = 4;
    stem.lineCapStyle = NSLineCapStyleRound;
    [stem moveToPoint:NSMakePoint(0, -15)];
    [stem curveToPoint:NSMakePoint(115, 13)
         controlPoint1:NSMakePoint(32, -14)
         controlPoint2:NSMakePoint(82, -7)];
    [stem stroke];
    for (int i = 0; i < 4; i++)
        for (int sign = -1; sign <= 1; sign += 2) {
            double x = 23 + i * 20, y = -14 + 27 * (x / 115) * (x / 115);
            [NSGraphicsContext saveGraphicsState];
            NSAffineTransform *t = [NSAffineTransform transform];
            [t translateXBy:x yBy:y];
            [t rotateByDegrees:sign * 39 + 10 + i * 4];
            [t concat];
            NSBezierPath *leaf = [NSBezierPath bezierPath];
            [leaf moveToPoint:NSMakePoint(0, 0)];
            [leaf curveToPoint:NSMakePoint(29, 0)
                 controlPoint1:NSMakePoint(10, 8)
                 controlPoint2:NSMakePoint(23, 6)];
            [leaf curveToPoint:NSMakePoint(0, 0)
                 controlPoint1:NSMakePoint(21, -7)
                 controlPoint2:NSMakePoint(10, -7)];
            [leaf fill];
            [NSGraphicsContext restoreGraphicsState];
        }
    [NSGraphicsContext restoreGraphicsState];
}

static double linear(double a) { return a < .04045 ? a / 12.92 : pow((a + .055) / 1.055, 2.4); }
static double luma(double r, double g, double b) {
    return .2126 * linear(r) + .7152 * linear(g) + .0722 * linear(b);
}
// Feather only the areas needing contrast correction, at 60% of the calculated correction.
static void veil(NSBitmapImageRep *base, int left, int right, int top, int bottom, BOOL brighten) {
    const double strength = .60, target = brighten ? 1 : 0;
    const double limit =
        brighten ? 4.65 * (luma(13. / 255, 24. / 255, 35. / 255) + .05) - .05 : 1.05 / 5.5 - .05;
    const int pad = 82;
    int x0 = MAX(0, left - pad), y0 = top - pad, x1 = MIN(1080, right + pad), y1 = bottom + pad;
    int w = x1 - x0, h = y1 - y0;
    NSBitmapImageRep *layer = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
                                                                      pixelsWide:w
                                                                      pixelsHigh:h
                                                                   bitsPerSample:8
                                                                 samplesPerPixel:4
                                                                        hasAlpha:YES
                                                                        isPlanar:NO
                                                                  colorSpaceName:NSDeviceRGBColorSpace
                                                                     bytesPerRow:0
                                                                    bitsPerPixel:0];
    CGContextFlush(NSGraphicsContext.currentContext.CGContext);
    for (int y = y0; y < y1; y++)
        for (int x = x0; x < x1; x++) {
            unsigned char *c = base.bitmapData + y * base.bytesPerRow + 4 * x;
            unsigned char *dst = layer.bitmapData + (y - y0) * layer.bytesPerRow + (x - x0) * 4;
            memset(dst, 0, 4);
            double r = c[0] / 255., g = c[1] / 255., b = c[2] / 255.;
            if (brighten ? luma(r, g, b) >= limit : luma(r, g, b) <= limit)
                continue;
            double gap = hypot(MAX(0, MAX(left - x, x - right)), MAX(0, MAX(top - y, y - bottom)));
            double t = MAX(0, 1 - gap / pad);
            if (!t)
                continue;
            double u = t * t * (3 - 2 * t), lo = 0, hi = 1;
            for (int i = 0; i < 8; i++) {
                double a = (lo + hi) / 2;
                double l = luma(r + a * (target - r), g + a * (target - g), b + a * (target - b));
                if (brighten ? l < limit : l > limit)
                    lo = a;
                else
                    hi = a;
            }
            dst[3] = lrint(255 * strength * hi * u * (brighten ? .30 + .70 * u : 1));
            if (brighten)
                dst[0] = dst[1] = dst[2] = dst[3];
        }
    CGContextDrawImage(NSGraphicsContext.currentContext.CGContext, CGRectMake(x0, height - y1, w, h),
                       layer.CGImage);
}

#define HEAVY @"SourceHanSansCN-Heavy"
#define THICK @"SourceHanSansCN-Bold"

void batteryFrame(double x, double y, double w, double h, double r, double sw, int ink) {
    [color(ink, 1) setStroke];
    NSBezierPath *path = [NSBezierPath bezierPathWithRoundedRect:NSMakeRect(x, height - y - h, w, h)
                                                         xRadius:r
                                                         yRadius:r];
    path.lineWidth = sw;
    [path stroke];
}
#import <CoreImage/CoreImage.h>

static void blurUnder(NSBitmapImageRep *b, NSRect rect) {
    CGContextRef c = NSGraphicsContext.currentContext.CGContext;
    CGContextFlush(c);
    CGContextSaveGState(c);
    [[NSBezierPath bezierPathWithRoundedRect:rect xRadius:50 yRadius:50] addClip];
    NSBitmapImageRep *snapshot = [[NSBitmapImageRep alloc] initWithBitmapDataPlanes:NULL
                                                                         pixelsWide:1080
                                                                         pixelsHigh:height
                                                                      bitsPerSample:8
                                                                    samplesPerPixel:4
                                                                           hasAlpha:YES
                                                                           isPlanar:NO
                                                                     colorSpaceName:NSDeviceRGBColorSpace
                                                                        bytesPerRow:b.bytesPerRow
                                                                       bitsPerPixel:0];
    memcpy(snapshot.bitmapData, b.bitmapData, (int)height * b.bytesPerRow);
    CIImage *input = [CIImage imageWithCGImage:snapshot.CGImage];
    CIImage *result = [input imageByApplyingFilter:@"CIGaussianBlur"
                               withInputParameters:@{
                                   @"inputRadius" : @12
                               }];
    static CIContext *renderer = nil;
    if (!renderer)
        renderer = [CIContext contextWithOptions:@{kCIContextUseSoftwareRenderer : @YES}];
    CGImageRef cropped = [renderer createCGImage:result fromRect:rect];
    CGContextDrawImage(c, rect, cropped);
    CGImageRelease(cropped);
    CGContextRestoreGState(c);
}

void savePNG(NSBitmapImageRep *b, NSString *file) {
    [NSGraphicsContext restoreGraphicsState];
    NSData *d = [b representationUsingType:NSBitmapImageFileTypePNG properties:@{}];
    if (![d writeToFile:F(@"art/%@.png", file) atomically:YES])
        abort();
}
void capsule(int s, int width) {
    height = 100;
    NSBitmapImageRep *b = start(width, height);
    int left = 0, x = 28, y = 50;
    NSString *desc = @[ @"", @"低电量", @"充电中", @"已充满" ][s];
    box(left, y - 50, width, 100, 50, s == 1 ? 0x8c1d18 : 0x141414, s == 1 ? .78 : .60);
    NSBezierPath *border =
        [NSBezierPath bezierPathWithRoundedRect:NSMakeRect(left + .5, height - y - 49.5, width - 1, 99)
                                        xRadius:49.5
                                        yRadius:49.5];
    [color(WHITE, .18) setStroke];
    border.lineWidth = 1;
    [border stroke];
    batteryFrame(x + 2, y - 20, 72, 40, 6, 4, WHITE);
    box(x + 78, y - 8, 6, 16, 3, WHITE, 1);

    if (s)
        type(desc, THICK, 48, x + 102, y, 0, 0, WHITE);
    savePNG(b, F(@"lc_b%dw%d", s, width));
}
void icons(int s) {
    height = 28;
    NSBitmapImageRep *b = start(60, height);
    box(0, 0, 60, 28, 2, s == 0 ? WHITE : s == 1 ? 0xff5a52 : 0x4ade80, 1);
    savePNG(b, F(@"lc_fill%d", s));
    if (!s)
        return;
    height = 44;
    b = start(84, height);
    int x = 0, y = 22;
    if (s == 1)
        type(@"!", HEAVY, 37, x + 40, y, .5, 0, WHITE);
    if (s == 2) {
        NSBezierPath *bolt = [NSBezierPath bezierPath];
        int points[][2] = {{50, -18}, {35, 3}, {45, 3}, {40, 18}, {61, -5}, {50, -5}};
        for (int i = 0; i < 6; i++) {
            NSPoint q = NSMakePoint(x + points[i][0], height - y - points[i][1]);
            if (i)
                [bolt lineToPoint:q];
            else
                [bolt moveToPoint:q];
        }
        [bolt closePath];
        [color(0xffd166, 1) setFill];
        [bolt fill];
    } else if (s == 3) {
        NSBezierPath *check = [NSBezierPath bezierPath];
        check.lineWidth = 5;
        check.lineJoinStyle = NSLineJoinStyleRound;
        check.lineCapStyle = NSLineCapStyleRound;
        [check moveToPoint:NSMakePoint(x + 27, height - y + 1)];
        [check lineToPoint:NSMakePoint(x + 35, height - y - 7)];
        [check lineToPoint:NSMakePoint(x + 50, height - y + 8)];
        [color(0x101010, 1) setStroke];
        [check stroke];
    }

    savePNG(b, F(@"lc_mark%d", s));
}
static void fade(int top, int bottom, int ink, double a, double b) {
    NSGradient *g = [[NSGradient alloc] initWithStartingColor:color(ink, a)
                                                 endingColor:color(ink, b)];
    [g drawInRect:NSMakeRect(0, height - bottom, 1080, bottom - top) angle:-90];
}

#import "capsule_styles/split.h"
#import "capsule_styles/paper.h"
#import "capsule_styles/moon.h"

// Scale the decorative layer only. The photo is already cropped to the exact screen ratio.
static void decorate(char style) {
    double actual = height, factor = actual / 2400.;
    [NSGraphicsContext saveGraphicsState];
    NSAffineTransform *tr = [NSAffineTransform transform];
    [tr scaleXBy:1 yBy:factor];
    [tr concat];
    height = 2400;
    double shift = MAX(0, 260 / factor - 260);
    switch (style) {
    case 'B': splitArt(shift); break;
    case 'C': moonArt(shift); break;
    case 'D': paperArt(shift); break;
    default: abort();
    }
    height = actual;
    [NSGraphicsContext restoreGraphicsState];
}

static void samples(void) {
    NSData *data = [NSData dataWithContentsOfFile:@"samples.json"];
    NSArray *plans = [NSJSONSerialization JSONObjectWithData:data options:0 error:nil];
    if (!plans.count)
        abort();
    for (NSDictionary *plan in plans) {
        @autoreleasepool {
            height = 2400;
            NSBitmapImageRep *b = start(1080, height);
            photo(F(@"art/%@", plan[@"src"]), 0, 0, 1080, height, 0);
            for (NSDictionary *layer in plan[@"layers"]) {
                double x = [layer[@"x"] doubleValue], y = [layer[@"y"] doubleValue];
                if (layer[@"src"])
                    photo(F(@"art/%@", layer[@"src"]), x, y, [layer[@"w"] doubleValue],
                          [layer[@"h"] doubleValue], 0);
                else
                    type(layer[@"text"], [layer[@"bold"] boolValue] ? THICK : HEAVY,
                         [layer[@"size"] doubleValue], x, y, [layer[@"anchor"] doubleValue], 0,
                         [layer[@"ink"] intValue]);
            }
            finish(b, plan[@"file"]);
        }
    }
}

// The XML uses the same per-photo ink decision as this local contrast pass.
void frame(NSString *file, BOOL avoidLock, NSString *inks, char style) {
    NSString *src = F(@"frames/%@", file);
    NSImage *im = [[NSImage alloc] initWithContentsOfFile:src];
    height = [im.representations.firstObject pixelsHigh];
    NSBitmapImageRep *b = start(1080, height);
    photo(src, 0, 0, 1080, height, 0);
    if (style != 'S') {
        decorate(style);
    } else {
        int index = [file hasPrefix:@"lcphoto"] ? [[file substringFromIndex:7] intValue] : 1;
        BOOL darkInk = [inks characterAtIndex:index - 1] == '1';
        double factor = height / 2400.;
        int shift = avoidLock ? MAX(120, 270 - (int)height / 16) : 0;
        int dateShift = avoidLock ? shift + 10 : 0;
        veil(b, 130, 950, round(144 * factor) + shift, round(371 * factor) + shift, YES);
        if (avoidLock) {
            veil(b, 215, 865, round(356 * factor) + shift, round(464 * factor) + shift, YES);
            veil(b, 265, 815, round(469 * factor) + dateShift, round(549 * factor) + dateShift, YES);
        } else if (index == 2) {
            // A single feathered pass on the date instead of the mockup's two passes.
            veil(b, 265, 815, round(469 * factor), round(549 * factor), YES);
        } else {
            veil(b, 51, 1030, round(389 * factor), round(558 * factor), YES);
            if (darkInk)
                veil(b, 332, 760, round(370 * factor), round(534 * factor), YES);
        }
        veil(b, 284, 796, round(1598 * factor), round(1682 * factor), NO);
        if (darkInk)
            veil(b, 300, 715, round(1780 * factor), round(1930 * factor), YES);
        else
            veil(b, 76, 1004, round(1780 * factor), round(1996 * factor), NO);
        blurUnder(b, NSMakeRect(391, height - round(618 * factor) - dateShift - 50, 298, 100));
    }

    // The sample is rendered separately. Real date, time and level stay live.
    if ([file isEqualToString:@"default_lock_wallpaper.png"])
        savePNG(b, @"default_lock_wallpaper");
    else
        finish(b, F(@"art/%@", file));
}
// Store thumbnail only. Static samples never go into a runtime wallpaper.
void preview(BOOL avoidLock, BOOL darkInk) {
    height = 2400;
    NSBitmapImageRep *b = start(1080, height);
    photo(@"art/default_lock_wallpaper.png", 0, 0, 1080, height, 0);
    type(@"10:30", HEAVY, 256, 540, avoidLock ? 366 : 246, .5, -6, INK);
    type(@"星期四", HEAVY, 104, 540, avoidLock ? 531 : 411, .5, 0, 0xa3201b);
    type(@"2026年10月29日", THICK, 68, 540, avoidLock ? 640 : 510, .5, 0, INK);
    type(@"农历", HEAVY, 84, 540, 1640, .5, 10, 0xffedc0);
    sprig(413, 1640, -1, 0xffedc0);
    sprig(667, 1640, 1, 0xffedc0);
    type(@"九月二十", HEAVY, 220, 540, 1888, .5, 4, darkInk ? INK : WHITE);
    int left = 391, x = left + 28, y = avoidLock ? 748 : 618, width = 298;
    box(left, y - 50, width, 100, 50, 0x141414, .60);
    NSBezierPath *border =
        [NSBezierPath bezierPathWithRoundedRect:NSMakeRect(left + .5, height - y - 49.5, width - 1, 99)
                                        xRadius:49.5
                                        yRadius:49.5];
    [color(WHITE, .18) setStroke];
    border.lineWidth = 1;
    [border stroke];
    batteryFrame(x + 2, y - 20, 72, 40, 6, 4, WHITE);
    box(x + 78, y - 8, 6, 16, 3, WHITE, 1);
    box(x + 8, y - 14, 60. * 78 / 100., 28, 2, WHITE, 1);

    type(@"78%", THICK, 68, x + 102, y, 0, 0, WHITE);
    finish(b, @"preview.jpg");
}
void scaled(NSString *spec) {
    NSArray *d = [spec componentsSeparatedByString:@"-"];
    BOOL isPreview = [d[0] intValue];
    NSArray *size = [d[1] componentsSeparatedByString:@"x"];
    int w = [size[0] intValue];
    height = [size[1] intValue];
    NSBitmapImageRep *b = start(w, height);
    if (isPreview)
        photo(@"preview.jpg", 0, 0, w, height, 0);
    else {
        float k = MAX(w / 1080., height / 2400.);
        photo(@"frames/default_lock_wallpaper.png", (w - 1080 * k) / 2, (height - 2400 * k) / 2,
              1080 * k, 2400 * k, 0);
    }
    finish(b, F(@"%@.jpg", spec));
}
int main(int argc, const char **argv) {
    @autoreleasepool {
        if (argc < 4)
            return 1;
        char style = argv[3][0];
        BOOL avoidLock = atoi(argv[1]) != 0;
        for (NSString *weight in @[ @"Bold", @"Heavy" ]) {
            NSString *name = F(@"SourceHanSansCN-%@", weight);
            NSURL *u = [NSURL fileURLWithPath:[[NSFileManager.defaultManager currentDirectoryPath]
                                                  stringByAppendingPathComponent:
                                                      [name stringByAppendingString:@".otf"]]];
            CFErrorRef err = NULL;
            if (!CTFontManagerRegisterFontsForURL((__bridge CFURLRef)u, kCTFontManagerScopeProcess,
                                                  &err))
                NSLog(@"%@", err);
        }

        for (int s = 0; s < 4; s++) {
            icons(s);
            capsule(s, (int[]){298, 458, 458, 498}[s]);
        }
        capsule(0, 338);
        capsule(2, 498);
        height = 100;
        NSBitmapImageRep *grain = start(540, 100);
        sprig(143, 50, -1, 0xffedc0);
        sprig(397, 50, 1, 0xffedc0);
        type(@"农历", HEAVY, 84, 270, 50, .5, 10, 0xffedc0);
        savePNG(grain, @"lc_grain");
        for (NSString *file in [NSFileManager.defaultManager contentsOfDirectoryAtPath:@"frames"
                                                                                 error:nil]) {
            @autoreleasepool {
                frame(file, avoidLock, [NSString stringWithUTF8String:argv[2]], style);
            }
        }
        samples();
        if (style == 'S')
            preview(avoidLock, argv[2][0] == '1');
        else if (![NSFileManager.defaultManager copyItemAtPath:@"photo-1.jpg"
                                                       toPath:@"preview.jpg" error:nil])
            abort();
        for (int i = 4; i < argc; i++) {
            @autoreleasepool {
                scaled([NSString stringWithUTF8String:argv[i]]);
            }
        }
        return 0;
    }
}
