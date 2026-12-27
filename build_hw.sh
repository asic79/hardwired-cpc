#!/bin/sh
# Build Hardwired: build/hardwired.xpr (pages 0 / 32 / 64 = the kernel, 1-12 +
# 20-27 the intro's pictures, 13-19 its sound, 33-62 the music (the rest of it in the holes of 0, 32, 64, 84, 95), 82-84
# the credits, 85-93 the zoom logos, the wire box and the shade bobs, 94 the
# B-splines, 95 the glenz vectors, 28 the elastic spline and
# the bubbles' code, 29 their tables, 30, 31, 68, 69 the toilet, 71 the twist
# scroller and the torus, 70 the cube, 72 and 73 the motion-blur vectors, 74 the
# stars, 75 the chequered valley and the hand, 76 the ball of dots, 77 the vector ice, 78 the glass cubes, 79, 80 the light cubes, 63, 65-67, 81 the
# title SPACE and the pictures the ship flies through, 62 the big logo, 78 (behind the glass
# cubes) and the ends of a dozen pages the end credits).  SJASMPLUS=<path>: the assembler.
set -e
cd "$(dirname "$0")"
SJ=${SJASMPLUS:-tools/sjasmplus}
PY=python3
[ -x .venv/bin/python ] && PY=.venv/bin/python
mkdir -p build
[ -n "$FAST" ] || { $PY tools/hwmusic.py & m=$!; $PY tools/hwintro.py; $PY tools/hwshow.py; wait $m; $PY tools/hwcred.py & c=$!; $PY tools/hwzoom.py; $PY tools/hwbobs.py; $PY tools/hwspline.py; wait $c; }
# the B-splines' drawing code (its RAM bank), then the plan it is timed for
"$SJ" --nologo -Isrc/hw -Ibuild --raw=build/splbank.bin --sym=build/splbank.sym src/hw/splbank.asm >build/splbank_o.txt 2>&1 || { grep error build/splbank_o.txt; exit 1; }
grep -E '^s_pic: EQU' build/splbank.sym >build/splbank_s.inc
[ -n "$FAST" ] || $PY tools/hwspline.py plan
# the glenz vectors' two banks, then their page
[ -n "$FAST" ] || $PY tools/hwglenz.py
bank() {
    f=$1; shift
    "$SJ" --nologo -Isrc/hw -Ibuild --sym=build/$f.sym "$@" src/hw/$f.asm >build/${f}_o.txt 2>&1 || { grep error build/${f}_o.txt; exit 1; }
}
bank glzcalc --raw=build/glzcalc.bin; bank glzdraw
{ grep -E '^(g_step|g_calc|g_shp): EQU' build/glzcalc.sym; grep -E '^(g_pic|G_TOPS): EQU' build/glzdraw.sym; } >build/glz_s.inc
[ -n "$FAST" ] || { $PY tools/hwglenz.py pack; $PY tools/hwelastic.py; $PY tools/hwbubbles.py; $PY tools/hwtoilet.py; $PY tools/hwtorus.py; $PY tools/hwtwist.py; $PY tools/hwcube.py; $PY tools/hwblur.py; $PY tools/hwvalley.py; $PY tools/hwdots.py; $PY tools/hwhand.py; $PY tools/hwice.py; $PY tools/hwcubes.py; $PY tools/hwlight.py; $PY tools/hwship.py; $PY tools/hwlogo.py; $PY tools/hwend.py; $PY tools/hwstars.py; }
# the later parts' code, for the kernel whose symbols are in $1: build/$2 = it + the data
overlay() {
    grep -E '^(ASIC_|GA_|RMR2_|R_CUR|M_P[0-2]|C_ON|C_CLR|rm_set|crtc|cr_clr|next_f|mus_go|mus_build|up_start|up_step|up_gam|up_bit|map_page|bank_in|bank_out|U_PH|U_PAGE|U_BANK)[A-Z0-9_]*: EQU' $1 >build/kern.inc
    for o in zoom bobs spl glenz elastic bubbles toilet twist torus cube blur stars valley dots ice cubes light ship logo end; do
        "$SJ" --nologo -Isrc -Isrc/hw -Ibuild --raw=build/${o}_o.bin --sym=build/${o}_o.sym src/hw/$o.asm >build/${o}_o.txt 2>&1 ||
            { grep error build/${o}_o.txt; exit 1; }
        [ $o != spl ] || grep -E '^(s_int|s_unz|s_in|s_out): EQU' build/spl_o.sym >build/spl_s.inc
        [ $o != bobs ] || grep -E '^(b_int|b_text|b_rom|bi_hk|bi_sh|bi_md|bi_fr|bi_t1|bi_t2|bi_top|bi_bot|bi_out|bi_bo|hs_mv|B_ROM|B_MODE|B_F|B_EV|E_BUF): EQU' build/bobs_o.sym >build/bobs_s.inc
        [ $o != bubbles ] || {
            grep -E '^(V\.WOT|V\.ND|bi_sh|um_sd|um_dp|um_bd|um_ds|uw_s|ux_s|ux_y|us_x|us_pt|um_li|us_set|us_[tb]l?|us_q|MAG|CROSS|V\.M?TOPL|V\.M?BOTL|V\.MNUP|U_BALLS|UG_AT|UC_AT|U_LIST|U_TAB|U_WHO|U_MID|U_SLOT|U_RLO|U_DOTS|DM_.|ug_[0-9a-z]+): EQU' build/bubbles_o.sym >build/bub_s.inc
            "$SJ" --nologo -Isrc/hw -Ibuild --raw=build/bub_r.bin src/hw/bub_r.asm >build/bub_r.txt 2>&1 || { grep error build/bub_r.txt; exit 1; }
        }
        [ $o != ship ] || grep -E '^(s_ret|s_cfg|s_off|s_on|s_shp|s_dec|sd_pg|SH_SA|SH_SB|SH_SC|c_tabs|c_shape|ci_0|cu_4s|c_lut): EQU' build/ship_o.sym >build/ship_k.inc
        [ $o != valley ] || grep -E '^h_go: EQU' build/valley_o.sym >build/val_h.inc
        [ $o != twist ] || grep -E '^(W_SW|W_MB|W_FG|W_PN|W_ROM|w_out|wf_nc|wf_pg|wf_wc): EQU' build/twist_o.sym >build/twi_s.inc
    done
    $PY tools/hwbobs.py join build/$2
    [ $(wc -c <build/elastic_o.bin) -le 4480 ]
    { cat build/elastic_o.bin; head -c $((4480 - $(wc -c <build/elastic_o.bin))) /dev/zero; cat build/elad.bin; } >build/elastic.bin
    # its page's end: the bubbles' code (hwbubbles.py: CODE)
    [ $(wc -c <build/elastic.bin) -le 12224 ]
    { head -c $((12224 - $(wc -c <build/elastic.bin))) /dev/zero; cat build/bubbles_o.bin; } >>build/elastic.bin
    [ $(wc -c <build/elastic.bin) -le 16384 ]
    cat build/toilet_o.bin build/toi_30.bin >build/toilet.bin
    [ $(wc -c <build/toilet.bin) -le 16384 ]
    cat build/twist_o.bin build/twi_d.bin >build/twist.bin       # the torus is behind it, from 0xF000 (hwtorus.py: ORG)
    [ $(wc -c <build/twist.bin) -le 12288 ]
    { head -c $((12288 - $(wc -c <build/twist.bin))) /dev/zero; cat build/torus_o.bin; } >>build/twist.bin
    [ $(wc -c <build/twist.bin) -le 16384 ]
}
"$SJ" --nologo -Isrc -Isrc/hw -Ibuild --raw=build/hw.bin --sym=build/hw.sym --lst=build/hw.lst \
    src/hw/main.asm
if [ -n "$TESTS" ]; then             # music only, from order entry N: build/hwm_N.xpr
    for n in $TESTS; do
        if [ $n = 0 ]; then cp build/order.bin build/order_t.bin; else cp build/order_$n.bin build/order_t.bin; fi
        "$SJ" --nologo -Isrc -Isrc/hw -Ibuild --raw=build/hwm.bin -DSTART_ORD=$n -DNO_CRED src/hw/main.asm >build/hwm_o.txt 2>&1 || { grep error build/hwm_o.txt; exit 1; }
        $PY tools/mkxpr.py build/hwm_$n.xpr build/hwm.bin 33:build/music.bin $(cat build/mus_args.txt)
    done
    # the credits without the intro: build/hwc.xpr
    cp build/order.bin build/order_t.bin
    "$SJ" --nologo -Isrc -Isrc/hw -Ibuild --raw=build/hwm.bin --sym=build/hwm.sym -DSTART_ORD=0 src/hw/main.asm >build/hwm_o.txt 2>&1 || { grep error build/hwm_o.txt; exit 1; }
    overlay build/hwm.sym zoom_m.bin
    $PY tools/mkxpr.py build/hwc.xpr build/hwm.bin 20:build/show_20.bin 33:build/music.bin $(cat build/mus_args.txt) 82:build/cred.bin 85:build/zoom_m.bin 28:build/elastic.bin 29:build/bubd.bin 29+0x0:build/bub_r.bin 30:build/toilet.bin 31:build/toi_31.bin 68:build/toi_68.bin 69:build/toi_69.bin 70:build/cube_o.bin 72:build/blur_o.bin 73:build/blr_d.bin 74:build/stars_o.bin 75:build/valley_o.bin 76:build/dots_o.bin 77:build/ice_o.bin 77+0x3B70:build/cub_s.bin 78:build/cubes_o.bin 79:build/light_o.bin 80:build/light_p.bin 63:build/ship_o.bin 65:build/ship_65.bin 66:build/ship_66.bin 67:build/ship_67.bin 81:build/ship_81.bin 71:build/twist.bin $(cat build/logo_args.txt) $(cat build/end_args.txt) $(cat build/door_args.txt)
    exit
fi
overlay build/hw.sym zoom_h.bin
$PY tools/mkxpr.py build/hardwired.xpr build/hw.bin 1:build/show_1.bin 13:build/intro.bin \
    20:build/show_20.bin 33:build/music.bin $(cat build/mus_args.txt) 82:build/cred.bin 85:build/zoom_h.bin 28:build/elastic.bin 29:build/bubd.bin 29+0x0:build/bub_r.bin 30:build/toilet.bin 31:build/toi_31.bin 68:build/toi_68.bin 69:build/toi_69.bin 70:build/cube_o.bin 72:build/blur_o.bin 73:build/blr_d.bin 74:build/stars_o.bin 75:build/valley_o.bin 76:build/dots_o.bin 77:build/ice_o.bin 77+0x3B70:build/cub_s.bin 78:build/cubes_o.bin 79:build/light_o.bin 80:build/light_p.bin 63:build/ship_o.bin 65:build/ship_65.bin 66:build/ship_66.bin 67:build/ship_67.bin 81:build/ship_81.bin 71:build/twist.bin $(cat build/logo_args.txt) $(cat build/end_args.txt) $(cat build/door_args.txt)
