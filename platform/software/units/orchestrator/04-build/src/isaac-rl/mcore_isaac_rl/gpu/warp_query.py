"""Warp kernels: lower bound of the signed distance from grouped point models to triangle meshes (MCORE-265).

Plane: [MCORE-265](https://plane.raybello.com/voltpak/browse/MCORE-265/) (SW-ORC)

A query triple is (env, moving model, target mesh); the model's points are mapped into the target's frame
(``inv(T_target) @ T_model``). Two flat launches, one thread per item, so the GPU is busy even for a few envs:

1. ``coarse_kernel`` over every (triple, group): ``d(c) - R`` bounds the whole group from below and ``d(c) + R``
   bounds the best member value from above;
2. ``fine_kernel`` over the members of the groups that can still hold the minimum below the triple's threshold
   (``evaluate`` selects them in torch): ``d(p) - r_p``, reduced with an atomic minimum.

Distances are signed (closest point from the BVH, sign by the generalised winding number, which is robust for the
overlapping part meshes of a unit). Signed distance is 1-Lipschitz, so every value is a lower bound of the true
model-to-mesh distance; the result is exact (to the covering radii) below the threshold.
"""

from __future__ import annotations

import warp as wp

BIG = 1.0e6


@wp.func
def _signed(mesh: wp.uint64, p: wp.vec3) -> float:
    q = wp.mesh_query_point_sign_winding_number(mesh, p, BIG, 2.0, 0.5)
    d = float(BIG)
    if q.result:
        cp = wp.mesh_eval_position(mesh, q.face, q.u, q.v)
        d = wp.length(p - cp) * q.sign
    return d


@wp.kernel
def coarse_kernel(
    item_tri: wp.array(dtype=wp.int32),
    item_group: wp.array(dtype=wp.int32),
    tri_env: wp.array(dtype=wp.int32),
    tri_model: wp.array(dtype=wp.int32),
    tri_target: wp.array(dtype=wp.int32),
    model_xf: wp.array(dtype=wp.mat44),      # [E * n_model] world <- model
    target_inv: wp.array(dtype=wp.mat44),    # [E * n_target] target <- world
    target_mesh: wp.array(dtype=wp.uint64),
    n_model: int,
    n_target: int,
    group_centre: wp.array(dtype=wp.vec3),
    group_radius: wp.array(dtype=wp.float32),
    out_d0: wp.array(dtype=wp.float32),
):
    i = wp.tid()
    t = item_tri[i]
    e = tri_env[t]
    k = tri_target[t]
    M = wp.mul(target_inv[e * n_target + k], model_xf[e * n_model + tri_model[t]])
    g = item_group[i]
    out_d0[i] = _signed(target_mesh[k], wp.transform_point(M, group_centre[g]))


@wp.kernel
def fine_kernel(
    item_tri: wp.array(dtype=wp.int32),
    item_point: wp.array(dtype=wp.int32),
    tri_env: wp.array(dtype=wp.int32),
    tri_model: wp.array(dtype=wp.int32),
    tri_target: wp.array(dtype=wp.int32),
    model_xf: wp.array(dtype=wp.mat44),
    target_inv: wp.array(dtype=wp.mat44),
    target_mesh: wp.array(dtype=wp.uint64),
    n_model: int,
    n_target: int,
    point_pos: wp.array(dtype=wp.vec3),
    point_radius: wp.array(dtype=wp.float32),
    out_lb: wp.array(dtype=wp.float32),      # [n_tri], atomic minimum
):
    i = wp.tid()
    t = item_tri[i]
    e = tri_env[t]
    k = tri_target[t]
    M = wp.mul(target_inv[e * n_target + k], model_xf[e * n_model + tri_model[t]])
    j = item_point[i]
    d = _signed(target_mesh[k], wp.transform_point(M, point_pos[j])) - point_radius[j]
    wp.atomic_min(out_lb, t, d)
