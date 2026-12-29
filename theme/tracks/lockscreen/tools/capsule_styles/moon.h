// C. Amber arc under the live lunar date.
static void moonArt(double shift) {
    int indigo = 0x101b40, amber = 0xffbf5f;
    fade(0, 755, indigo, .90, .74);
    fade(755, 1100, indigo, .74, 0);
    fade(1325, 1700, indigo, 0, .75);
    fade(1700, 2400, indigo, .75, .98);
    type(@"农历", THICK, 64, 540, 302 + shift, .5, 12, amber);
    sprig(432, 305 + shift, -1, amber);
    sprig(648, 305 + shift, 1, amber);
    NSBezierPath *arc = [NSBezierPath bezierPath];
    double y = height - 544 - shift;
    [arc moveToPoint:NSMakePoint(110, y)];
    [arc curveToPoint:NSMakePoint(970, y)
        controlPoint1:NSMakePoint(315, y - 40)
        controlPoint2:NSMakePoint(765, y - 40)];
    [color(amber, .97) setStroke];
    arc.lineWidth = 4;
    [arc stroke];
    box(526, 560 + shift, 28, 28, 14, amber, 1);
}
