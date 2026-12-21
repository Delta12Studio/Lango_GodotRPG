"""At most 6 pictures are drawn at the same time on this computer, no matter how many scripts run, and always at the lowest priority."""
import os, time, tempfile
try: import ctypes, msvcrt
except ImportError: msvcrt = None; import fcntl                        # Linux and macOS
MAX = 6


def calm():
    import cv2; cv2.setNumThreads(1)
    if msvcrt is None: os.nice(19); return
    try: ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x40)
    except Exception: pass


def lock(fd):
    if msvcrt: msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
    else: fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def unlock(fd):
    if msvcrt: os.lseek(fd, 0, 0); msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    else: fcntl.flock(fd, fcntl.LOCK_UN)


class Slot:
    def __enter__(s):
        while True:
            for i in range(MAX):
                fd = os.open(os.path.join(tempfile.gettempdir(), f'em_draw_slot_{i}.lock'), os.O_RDWR | os.O_CREAT)
                try: lock(fd); s.fd = fd; return s
                except OSError: os.close(fd)
            time.sleep(.15)

    def __exit__(s, *a): unlock(s.fd); os.close(s.fd)
