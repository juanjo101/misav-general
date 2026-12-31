"""Supervisor Windows. El proceso de confianza espera la asignación al Job."""
import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import sys
import threading
import time


class Basic(c.Structure):
    _fields_ = [("process", c.c_int64), ("job", c.c_int64), ("flags", w.DWORD),
                ("minimum", c.c_size_t), ("maximum", c.c_size_t), ("active", w.DWORD),
                ("affinity", c.c_size_t), ("priority", w.DWORD), ("schedule", w.DWORD)]


class Extended(c.Structure):
    _fields_ = [("basic", Basic), ("io", c.c_uint64 * 6), ("memory", c.c_size_t * 4)]


def job_api():
    api = c.WinDLL("kernel32", use_last_error=True)
    api.CreateJobObjectW.argtypes = [w.LPVOID, w.LPCWSTR]
    api.CreateJobObjectW.restype = w.HANDLE
    api.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, w.LPVOID, w.DWORD]
    api.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
    api.CloseHandle.argtypes = [w.HANDLE]
    return api


def bounded(argv, root, env, timeout, limit):
    api = job_api()
    job = api.CreateJobObjectW(None, None)
    if not job:
        raise ValueError("No se pudo crear Job Object")
    proc = None
    output = bytearray()
    lock = threading.Lock()
    overflow = threading.Event()
    remaining = limit

    def consume(pipe, keep):
        nonlocal remaining
        while chunk := pipe.read(8192):
            with lock:
                remaining -= len(chunk)
                if remaining < 0:
                    overflow.set()
                    return
                if keep:
                    output.extend(chunk)

    deadline = time.monotonic() + timeout
    try:
        info = Extended()
        info.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        if not api.SetInformationJobObject(job, 9, c.byref(info), c.sizeof(info)):
            raise ValueError("No se puede limitar el árbol de procesos")
        proc = subprocess.Popen([sys.executable, "-I", "-S", "-B", str(Path(__file__).resolve()), *argv],
                                cwd=root, env=env, bufsize=0, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if not api.AssignProcessToJobObject(job, int(proc._handle)):
            raise ValueError("Asignación al Job rechazada. Use un runner externo compatible")
        readers = [threading.Thread(target=consume, args=(stream, keep), daemon=True)
                   for stream, keep in ((proc.stdout, True), (proc.stderr, False))]
        for reader in readers:
            reader.start()
        proc.stdin.write(b"1")
        proc.stdin.close()
        while proc.poll() is None or any(reader.is_alive() for reader in readers):
            if overflow.wait(0.01):
                return None, None, "limite_salida"
            if time.monotonic() >= deadline:
                return None, None, "timeout"
        if overflow.is_set():
            return None, None, "limite_salida"
        return proc.returncode, output, None
    finally:
        api.CloseHandle(job)
        if proc:
            if proc.poll() is None:
                proc.kill()
            proc.wait()
            for stream in (proc.stdin, proc.stdout, proc.stderr):
                stream.close()


if __name__ == "__main__":
    if sys.stdin.buffer.read(1) != b"1":
        sys.exit(2)
    sys.exit(subprocess.call(sys.argv[1:], stdin=subprocess.DEVNULL, shell=False))
