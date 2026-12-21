"""Travelling macro move. Values are frame, focus, direction, distance, roll and aperture."""

stage("09   |   Lens")
camdata = bpy.data.cameras.new("Macro 66 mm")
cam = obj("Drive Belt | continuous take", camdata)
s.camera = cam
cam.rotation_mode = "QUATERNION"
camdata.lens = 66
camdata.sensor_width = 36
camdata.clip_start = 0.031
camdata.clip_end = 220
camdata.dof.use_dof = True
camdata.dof.aperture_blades = 9
camdata.dof.aperture_ratio = 1.09
shot = [
    # f   focus X,Y,Z             back vector          distance  roll   f/
    (1, -0.38, -0.19, -0.137, -0.706, -0.58, 0.455, 11.89, -14.0, 0.64),
    (21, -0.44, -0.32, -0.078, -0.738, -0.52, 0.43, 9.42, -13.0, 0.55),
    (43, -0.156, -0.50, -0.096, -0.734, -0.52, 0.403, 8.77, -12.0, 0.475),
    (71, 0.125, -0.28, -0.087, -0.741, -0.537, 0.451, 7.59, -14.0, 0.47),
    (96, 0.161, -0.086, -0.048, -0.703, -0.586, 0.482, 7.03, -13.0, 0.476),
    (119, 0.272, -0.195, -0.073, -0.644, -0.597, 0.561, 6.94, -12.0, 0.648),
    (125, 0.35, -0.113, 0.065, -0.621, -0.66, 0.51, 7.64, -10.0, 0.95),
    (136, 0.498, -0.18, 0.25, -0.618, -0.674, 0.4, 8.96, -11.0, 1.26),
    (148, 1.255, -0.757, -0.947, -0.693, -0.648, 0.322, 10.74, -7.0, 0.91),
    (168, 1.57, -2.51, -2.887, -0.431, -0.869, 0.212, 8.47, -2.0, 0.73),
]
values = np.asarray(shot)
t = values[:, 0]
travel = values[:, 1:]


def sample_keys(f):
    i = max(0, min(len(shot) - 2, np.searchsorted(t, f) - 1))
    a = max(0, i - 1)
    b = min(len(shot) - 1, i + 2)
    dt = t[i + 1] - t[i]
    u = (f - t[i]) / dt
    ma = dt * (travel[i + 1] - travel[a]) / (t[i + 1] - t[a])
    mb = dt * (travel[b] - travel[i]) / (t[b] - t[i])
    return (1 - u) ** 2 * ((1 + 2 * u) * travel[i] + u * ma) + u * u * (
        (3 - 2 * u) * travel[i + 1] + (u - 1) * mb
    )


for f in range(1, N + 1):
    data = sample_keys(f)
    look = V(data[:3])
    normal = V(data[3:6]).normalized()
    d, roll, stop = data[6:]
    amps = sum(
        k * exp(-(f - frame) * 0.25)
        for frame, k in (
            (22, 0.008),
            (62, 0.011),
            (90, 0.017),
            (122, 0.049),
            (151, 0.021),
        )
        if f >= frame
    )
    shake = V((sin(1.462 * f), cos(1.853 * f), sin(2.01 * f))) * amps
    cam.location = look + normal * d + shake * 0.72
    cam.rotation_quaternion = (-normal * d + shake * 0.79).to_track_quat(
        "-Z", "Y"
    ) @ Quaternion(Z, rad(roll + 0.16 * sin(0.128 * f) + amps * 5))
    key(cam, f, "location", "rotation_quaternion")
    camdata.dof.focus_distance = float(d + 0.971 * exp(-(((f - 134.0) / 5.4) ** 2)))
    camdata.dof.aperture_fstop = float(stop)
    key(camdata.dof, f, "focus_distance", "aperture_fstop")
