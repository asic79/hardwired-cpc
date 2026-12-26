#!/bin/bash
# Record a cart without loss: capture.sh CART NAME FRAMES -> cache/video/NAME.mkv (FFV1 RGB + PCM), straight from the machine, checked bit by bit.
# Needs an own build of konCePCja as tools/emu/konCePCja/koncepcja.rec (its licence does not allow publishing changes, so in words): where a
# frame is complete, write its RGB24 framebuffer (768 x 272) to the file $KC_RAW_VIDEO names, where a frame's sound is ready its samples to
# $KC_RAW_AUDIO, both with blocking writes, $KC_RAW_FRAMES times, then close them.  So the reader sets the pace and no frame is lost.
cd "$(dirname "$0")/../.."; T=$PWD/tools/video; V=$PWD/cache/video; mkdir -p $V; C=$(realpath "$OLDPWD/$1" 2>/dev/null || realpath "$1"); shift; O=$V/$1; rm -f $O.*; mkfifo $O.v
( tee >(md5sum | cut -c1-32 > $O.in.md5) < $O.v | ffmpeg -y -v error -f rawvideo -pix_fmt rgb24 -s 768x272 -r 1000000/19968 -i - -c:v ffv1 -level 3 -coder 1 -context 0 -g 50 -slices 4 -slicecrc 1 -threads 4 -pix_fmt bgr0 $O.pic.mkv; touch $O.done ) &
KCBIN=$PWD/tools/emu/konCePCja/koncepcja.rec KC_RAW_VIDEO=$O.v KC_RAW_AUDIO=$O.s16 KC_RAW_FRAMES=$2 KC_DONE=$O.done .venv/bin/python tools/emuharness/kcrun.py "$C" $T/wait.py || { echo "capture failed"; kill %1; exit 1; }
wait; B=$(stat -c %s $O.s16); echo "sound: $B bytes, $((B/4)) samples, per frame $(python3 -c "print($B/4/$2)")"
ffmpeg -y -v error -i $O.pic.mkv -f s16le -ar 44100 -ac 2 -i $O.s16 -c copy -c:a pcm_s16le $O.mkv && rm $O.pic.mkv $O.v
ffmpeg -v error -i $O.mkv -map 0:v -f rawvideo -pix_fmt rgb24 - | md5sum | cut -c1-32 > $O.out.md5 &
A=$(ffmpeg -v error -i $O.mkv -map 0:a -f s16le - | md5sum); C=$(md5sum < $O.s16); wait
cmp $O.in.md5 $O.out.md5 && echo "picture identical to the machine's: $(cat $O.out.md5)"; [ "$A" = "$C" ] && echo "sound identical"
ffprobe -v error -count_packets -show_entries stream=codec_name,width,height,pix_fmt,r_frame_rate,avg_frame_rate,nb_read_packets,sample_rate,channels:format=duration,size -of compact $O.mkv
