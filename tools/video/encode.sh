#!/bin/bash
# H.265 for the web: encode.sh IN.mkv OUT.mp4 [START_S DURATION_S QP TOP]: H.265 on the Intel GPU, 2834x2160 (a CPC frame's shape on a 4:3 PAL screen), 50 fps
# 768x272 pixels of 1/16 us; a square PAL pixel is 1/14.75 us: 768 * 14.75 / 16 = 708 to 544 lines.  Shown: 270 lines from TOP, 8 times; across: 8 times, then the mean
# 50.08 -> 50 fps: the sound is slowed by the same 0.16 % (asetrate); 1120 samples the emulator leaves out at power-on are put back
S=${3:-0}; D=${4:-99999}
ffmpeg -y -v error -stats_period 60 -vaapi_device /dev/dri/renderD128 -threads 3 -i "$1" -filter_complex "
[0:v]setpts=N/50/TB,fps=50,trim=start=$S:duration=$D,setpts=PTS-STARTPTS${FADE:+,fade=t=out:st=$FADE:d=3},crop=768:270:0:${6:-1},scale=6144:270:flags=neighbor,scale=2834:270:flags=area,scale=2834:2160:flags=neighbor:out_color_matrix=bt709:out_range=tv,setsar=1,format=nv12,hwupload[v];
[0:a]adelay=delays=1120S:all=1,asetrate=44029,aresample=48000:resampler=swr:precision=28,atrim=start=$S:duration=$D,asetpts=PTS-STARTPTS${FADE:+,afade=t=out:st=$FADE:d=3}[a]" -map "[v]" -map "[a]" \
 -c:v hevc_vaapi -profile:v main -rc_mode CQP -qp ${5:-16} -g 100 -r 50 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv -tag:v hvc1 -c:a aac -b:a 384k -movflags +faststart "$2"
