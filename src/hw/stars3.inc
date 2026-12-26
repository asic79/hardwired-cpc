; stars.asm's third field: COUNT stars from DE on, on one side of the middle (TAB, LIM: how far they may be).  C >= B in the
; far ones' y: no sign to care for
        ld    ixl,COUNT
star:   ld    a,(de)              ; its depth now, the reciprocal, the shade
        inc   e
zlab:   add   a,0
        ld    l,a
        ld    h,T_R
        ld    c,(hl)
        inc   h
        ld    a,(hl)
        ld    iyl,a
        ld    a,(de)              ; y
        inc   e
        bit   7,l
ylab:   ld    h,0
        jp    z,s_near
        add   a,h
        jp    m,s_up
        ld    b,a                 ; C >= B here
        add   a,c
        ld    l,a
        ld    h,T_S / 2
        rl    h
        ld    a,c
        sub   b
        ld    b,(hl)
        ld    l,a
        ld    h,T_S
        ld    a,b
        sub   (hl)
        ld    b,a
        ld    a,129
        sub   b
        jp    s_x
s_up:   neg
        ld    b,a
        add   a,c
        ld    l,a
        ld    h,T_S / 2
        rl    h
        ld    a,c
        sub   b
        ld    b,(hl)
        ld    l,a
        ld    h,T_S
        ld    a,b
        sub   (hl)
        add   a,129
s_x:    ld    iyh,a               ; its line
        ld    a,(de)              ; x
        inc   e
        inc   de
        ld    b,a
        add   a,c
        ld    l,a
        ld    h,T_S / 2
        rl    h
        ld    a,c
        sub   b
        jr    nc,s_x1
        neg
s_x1:   ld    b,(hl)
        ld    l,a
        ld    h,T_S
        ld    a,b
        sub   (hl)
        cp    LIM
        jr    nc,s_next
s_plot: ld    l,a
        ld    h,TAB + 1
        ld    a,(hl)
        and   iyl
        ld    c,a
        dec   h
        ld    a,(hl)
        ld    b,iyh
        ld    l,b
plab:   ld    h,0
        add   a,(hl)
        ld    b,a
        dec   h
        ld    a,(hl)
        adc   a,0
        ld    h,a
        ld    l,b
        ld    (hl),c
        push  hl
s_next: dec   ixl
        jp    nz,star
        jp    s_done
s_near: inc   c                   ; behind us, or nearly.  (Its shade is always the first: IYL is how far it may be)
        dec   c
        jr    z,s_off
        add   a,h
        ld    iyh,a               ; (its sign)
        jp    p,s_n1
        neg
s_n1:   cp    iyl
        jr    nc,s_off
        ld    b,a
        add   a,c
        ld    l,a
        ld    h,T_F / 2
        rl    h
        ld    a,c
        sub   b
        jr    nc,s_n2
        neg
s_n2:   ld    b,(hl)
        ld    l,a
        ld    h,T_F
        ld    a,b
        sub   (hl)
        ld    b,a
        ld    a,iyh
        rla
        ld    a,b
        jr    c,s_n3
        neg
s_n3:   add   a,129
        ld    iyh,a
        ld    a,(de)
        inc   e
        inc   de
        ld    b,a
        srl   a
        cp    iyl
        jr    nc,s_next
        ld    iyl,0xF0
        ld    a,b
        add   a,c
        ld    l,a
        ld    h,T_F / 2
        rl    h
        ld    a,c
        sub   b
        jr    nc,s_n4
        neg
s_n4:   ld    b,(hl)
        ld    l,a
        ld    h,T_F
        ld    a,b
        sub   (hl)
        cp    LIM
        jr    nc,s_next
        jp    s_plot
s_off:  inc   e
        inc   de
        jp    s_next
s_done:
