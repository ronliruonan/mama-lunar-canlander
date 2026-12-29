// D. Leave a darker strip behind system indicators without drawing a fake lock.
static void paperArt(double shift) {
    int paper = 0xfff3db, night = 0x21160d, red = 0xb52d1e, gold = 0xffe1a0;
    fade(0, 265 + shift, night, .59, 0);
    fade(0, 285 + shift, paper, 0, .66);
    fade(285 + shift, 750 + shift, paper, .66, .74);
    fade(750 + shift, 1010 + shift, paper, .74, 0);
    fade(1310, 1630, night, 0, .63);
    fade(1630, 2400, night, .63, .90);
    box(36, 286 + shift, 14, 500, 3, red, 1);
    for (int x = 80; x < 1002; x += 36)
        box(x, 544 + shift, 15, 4, 2, red, .72);
    type(@"农历", HEAVY, 78, 802, 1610, .5, 5, gold);
    sprig(702, 1610, -1, gold);
    sprig(902, 1610, 1, gold);
}
