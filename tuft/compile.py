"""Compile the shared link kernel to native RTX 5080 SASS using NVRTC 12.8+."""

import ctypes as c
import os
import sys
from pathlib import Path


def compile_kernel():
    folder = Path(__file__).resolve().parent
    paths = [os.getenv("NVRTC_LIBRARY"), "libnvrtc.so.12", "libnvrtc.so.13", "libnvrtc.so"]
    for p in sys.path:
        paths.extend(map(str, Path(p, "nvidia/cuda_nvrtc/lib").glob("libnvrtc.so*")))
    for p in filter(bool, paths):
        try:
            lib = c.CDLL(p)
            break
        except OSError:
            continue
    else:
        raise RuntimeError("Install CUDA Toolkit 12.8+ or set NVRTC_LIBRARY to libnvrtc.so")

    def run(name, *args):
        err = getattr(lib, "nvrtc" + name)(*args)
        if err:
            raise RuntimeError(f"NVRTC {name} failed with code {err}")

    program = c.c_void_p()
    run(
        "CreateProgram",
        c.byref(program),
        (folder / "kernel.h").read_bytes()
        + b"\n"
        + (folder.parent / "studio" / "engine.h")
        .read_bytes()
        .replace(b'#include "dense.h"', (folder.parent / "studio/dense.h").read_bytes())
        .replace(b'#include "volume.h"', (folder.parent / "studio/volume.h").read_bytes())
        .replace(b'#include "coupled.h"', (folder.parent / "studio/coupled.h").read_bytes()),
        b"kernel.cu",
        0,
        None,
        None,
    )
    try:
        flags = [b"--std=c++17", b"--gpu-architecture=sm_120", b"--fmad=false", b"--ptxas-options=-v"]
        err = lib.nvrtcCompileProgram(program, len(flags), (c.c_char_p * len(flags))(*flags))
        n = c.c_size_t()
        run("GetProgramLogSize", program, c.byref(n))
        log = c.create_string_buffer(n.value)
        run("GetProgramLog", program, log)
        print(log.value.decode())
        if err:
            raise RuntimeError(f"CUDA kernel failed to compile ({err})")
        run("GetCUBINSize", program, c.byref(n))
        buf = c.create_string_buffer(n.value)
        run("GetCUBIN", program, buf)
        if not buf.raw.startswith(b"\x7fELF"):
            raise RuntimeError("Invalid cubin")
        (folder / "sm_120.cubin").write_bytes(buf.raw)
        print("sm_120", n.value, "bytes")
    finally:
        run("DestroyProgram", c.byref(program))


if __name__ == "__main__":
    compile_kernel()
