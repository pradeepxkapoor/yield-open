"""Vulkan ray-query renderer, linear supersampled sensor and optical print."""

import os, sys, time
from pathlib import Path
import numpy as np
import slangpy as s
from forge import *
from PIL import Image

BP = s.BufferUsage
BUF = BP.shader_resource
RW = BP.unordered_access
AS = BP.acceleration_structure_build_input


class Sensor:
    def __init__(self, w, h, world):
        self.w = w
        self.h = h
        self.world = world
        self.id = 0
        self.dn = None
        if os.getenv("DENOISE", "") and Path("cache/filter.so").exists():
            import ctypes as C

            self.dn = C.CDLL("./cache/filter.so")
            self.dn.apply.argtypes = [C.c_void_p, C.c_int, C.c_float]
            if self.dn.prepare(w, h) != 0:
                raise RuntimeError("No OIDN CUDA available")
            import atexit

            atexit.register(self.dn.finish)
            print(
                "Using Open Image Denoise on CUDA. Detail retained",
                os.environ["DENOISE"],
                flush=True,
            )
        self.d = d = s.Device(
            type=s.DeviceType.vulkan,
            enable_debug_layers=False,
            compiler_options={"include_paths": [str(Path(__file__).parent.absolute())]},
        )
        print("Device:", d.info.adapter_name, flush=True)
        assert d.has_feature(s.Feature.ray_query)

        def kernel(name, file):
            return d.create_compute_kernel(d.load_program(file, [name]))

        self.geom = kernel("transformMain", "trace.slang")
        self.trace = kernel("renderMain", "trace.slang")
        self.finish = kernel("finishMain", "print.slang")
        self.glow = kernel("haloMain", "print.slang")
        self.defocus = kernel("blurMain", "print.slang")
        self.grade = kernel("gradeMain", "print.slang")
        self.prim = d.create_buffer(data=world.tri, usage=BUF)
        self.idx = d.create_buffer(data=world.tri[:, :3].copy(), usage=BUF | AS)
        self.vbuf = d.create_buffer(data=world.vert, usage=BUF)
        self.xform = d.create_buffer(data=world.nodes, usage=BUF)
        self.vout = d.create_buffer(size=len(world.vert) * 32, usage=BUF | RW | AS)
        self.cfg = d.create_buffer(size=64 * 16, usage=BUF)
        self.film = d.create_buffer(size=16 * w * h, usage=BUF | RW)
        self.clean = d.create_buffer(size=16 * w * h, usage=BUF | RW)
        self.lights = d.create_buffer(
            size=16 * ((w + 3) // 4) * ((h + 3) // 4), usage=BUF | RW
        )
        self.blur = d.create_buffer(size=self.lights.size, usage=BUF | RW)
        self.out = d.create_buffer(size=4 * w * h, usage=BUF | RW)
        self.mkacc()
        # A tile of independent 3D random fields. The filters sample at different world-space wavelengths.
        rng = np.random.default_rng(1605)
        field = rng.integers(0, 256, size=(128, 128, 128, 4), dtype=np.uint8)
        self.noise = d.create_texture(
            type=s.TextureType.texture_3d,
            format=s.Format.rgba8_unorm,
            width=128,
            height=128,
            depth=128,
            usage=s.TextureUsage.shader_resource,
            data=field,
        )
        self.samp = d.create_sampler(
            min_filter=s.TextureFilteringMode.linear,
            mag_filter=s.TextureFilteringMode.linear,
            address_u=s.TextureAddressingMode.wrap,
            address_v=s.TextureAddressingMode.wrap,
            address_w=s.TextureAddressingMode.wrap,
        )
        self.volume(None)
        d.wait()

    def volume(self, arr):
        d = self.d
        if arr is None:
            arr = np.zeros((2, 2, 2, 2), np.float16)
        z, y, x = arr.shape[:3]
        self.vol = d.create_texture(
            type=s.TextureType.texture_3d,
            format=s.Format.rg16_float,
            width=x,
            height=y,
            depth=z,
            usage=s.TextureUsage.shader_resource,
            data=np.ascontiguousarray(arr, dtype=np.float16),
        )

    def mkacc(self):
        d = self.d
        geo = s.AccelerationStructureBuildInputTriangles(
            {
                "vertex_buffers": [self.vout],
                "vertex_format": s.Format.rgb32_float,
                "vertex_count": len(self.world.vert),
                "vertex_stride": 32,
                "index_buffer": self.idx,
                "index_format": s.IndexFormat.uint32,
                "index_count": len(self.world.tri) * 3,
                "flags": s.AccelerationStructureGeometryFlags.opaque,
            }
        )
        self.desc = s.AccelerationStructureBuildDesc({"inputs": [geo]})
        b = d.get_acceleration_structure_sizes(self.desc)
        self.work = d.create_buffer(size=b.scratch_size, usage=RW)
        self.blas = d.create_acceleration_structure(
            kind=s.AccelerationStructureKind.bottom_level,
            size=b.acceleration_structure_size,
        )
        il = d.create_acceleration_structure_instance_list(1)
        il.write(
            0,
            {
                "transform": s.float3x4.identity(),
                "instance_id": 0,
                "instance_mask": 255,
                "instance_contribution_to_hit_group_index": 0,
                "flags": s.AccelerationStructureInstanceFlags.none,
                "acceleration_structure": self.blas.handle,
            },
        )
        self.il = il
        self.td = s.AccelerationStructureBuildDesc(
            {"inputs": [il.build_input_instances()]}
        )
        t = d.get_acceleration_structure_sizes(self.td)
        self.tw = d.create_buffer(size=t.scratch_size, usage=RW)
        self.tlas = d.create_acceleration_structure(
            kind=s.AccelerationStructureKind.top_level,
            size=t.acceleration_structure_size,
        )

    def assemble(self, modified=False):
        if modified:
            self.vbuf.copy_from_numpy(self.world.vert)
        self.xform.copy_from_numpy(self.world.nodes)
        enc = self.d.create_command_encoder()
        self.geom.dispatch(
            thread_count=[len(self.world.vert), 1, 1],
            vars=dict(
                src=self.vbuf,
                xf=self.xform,
                vertices=self.vout,
                count=len(self.world.vert),
            ),
            command_encoder=enc,
        )
        enc.build_acceleration_structure(
            desc=self.desc, dst=self.blas, src=None, scratch_buffer=self.work
        )
        enc.build_acceleration_structure(
            desc=self.td, dst=self.tlas, src=None, scratch_buffer=self.tw
        )
        self.d.submit_command_buffer(enc.finish())

    def settings(self, camera, frame, samples):
        w = self.world
        v = np.zeros((64, 4), F)
        v[:5] = camera
        v[5] = [self.w, self.h, frame, samples]
        v[6] = [w.haze, w.env, w.atmo, w.bounce]
        v[7] = [*w.ambient, len(w.lights)]
        v[8] = [*w.grade, w.noise]
        v[9] = [*w.fogcol, w.kind]
        for i, l in enumerate(w.lights):
            v[10 + 4 * i : 14 + 4 * i] = l
        if w.media is not None:
            v[40:43] = w.media
        v[43] = [
            w.heat,
            getattr(w, "scale", 1),
            getattr(w, "t", 0),
            getattr(w, "contrast", 1),
        ]
        if hasattr(w, "sparklight"):
            v[46:50] = w.sparklight
        if hasattr(w, "bulb"):
            v[50:53] = (
                w.bulb
            )  # point light (pos, power), (colour, clearance), filament glow
        self.cfg.copy_from_numpy(v)

    def shoot(
        self, camera, spp, frame=0, modified=False, offset=0, total=None, chunk=6
    ):
        self.assemble(modified)
        self.settings(camera, frame, spp if total is None else total)
        for k in range(0, spp, chunk):
            n = min(spp - k, chunk)
            self.trace.dispatch(
                thread_count=[self.w, self.h, 1],
                vars=dict(
                    scene=self.tlas,
                    src=self.vbuf,
                    mesh=self.vout,
                    prims=self.prim,
                    cfg=self.cfg,
                    noiseTex=self.noise,
                    linearRepeat=self.samp,
                    volumeTex=self.vol,
                    film=self.film,
                    startSample=k + offset,
                    numSamples=n,
                ),
            )
        self.id += 1

    def result(self):
        w, h = self.w, self.h
        p = [w, h, 1]
        q = [(w + 3) // 4, (h + 3) // 4, 1]
        enc = self.d.create_command_encoder()
        self.finish.dispatch(
            thread_count=p,
            vars=dict(film=self.film, clean=self.clean, cfg=self.cfg),
            command_encoder=enc,
        )
        if self.dn:
            self.d.submit_command_buffer(enc.finish())
            buf = self.clean.to_numpy().view(np.float32)
            assert (
                self.dn.apply(buf.ctypes.data, w * h, float(os.environ["DENOISE"])) == 0
            )
            self.clean.copy_from_numpy(buf)
            enc = self.d.create_command_encoder()
        self.glow.dispatch(
            thread_count=q,
            vars=dict(dev=self.clean, halo=self.lights, cfg=self.cfg),
            command_encoder=enc,
        )
        self.defocus.dispatch(
            thread_count=q,
            vars=dict(bright=self.lights, halo=self.blur, cfg=self.cfg),
            command_encoder=enc,
        )
        self.grade.dispatch(
            thread_count=p,
            vars=dict(
                dev=self.clean, bright=self.blur, cfg=self.cfg, outputPix=self.out
            ),
            command_encoder=enc,
        )
        self.d.submit_command_buffer(enc.finish())
        v = self.out.to_numpy().view(np.uint8).reshape(h, w, 4)[:, :, :3].copy()
        return v

    def still(self, path, camera, spp=16, frame=0, mod=True):
        t = time.monotonic()
        self.shoot(camera, spp, frame, mod)
        arr = self.result()
        Image.fromarray(arr).save(path, compress_level=1)
        print(
            path,
            arr.min(),
            round(arr.mean(), 2),
            arr.max(),
            "elapsed",
            round(time.monotonic() - t, 3),
            flush=True,
        )
