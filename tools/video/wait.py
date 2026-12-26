import os,time
def run(cmd):
    d=os.environ["KC_DONE"]                # made when ffmpeg has all frames
    while not os.path.exists(d): time.sleep(.5)
