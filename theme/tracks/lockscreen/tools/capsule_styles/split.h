// B. Static decoration only. Time, weekday and both dates come from the manifest.
static void splitArt(double shift) {
    int night = 0x101d26, flash = 0xffde69;
    fade(0, 720, night, .75, .63);
    fade(720, 1020, night, .63, 0);
    fade(1370, 1820, night, 0, .78);
    fade(1820, 2400, night, .78, .91);
    type(@"时", THICK, 44, 410, 464 + shift, .5, 0, WHITE);
    type(@"分", THICK, 44, 410, 731 + shift, .5, 0, flash);
    box(452, 272 + shift, 3, 488, 1, WHITE, .58);
    box(496, 272 + shift, 78, 12, 1, flash, 1);
    type(@"农历", HEAVY, 83, 62, 1610, 0, 6, flash);
    sprig(302, 1610, 1, flash);
    box(65, 1693, 950, 3, 1, WHITE, .8);
}
