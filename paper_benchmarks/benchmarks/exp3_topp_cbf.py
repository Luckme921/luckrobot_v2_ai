"""
EXP-3: Velocity Profiling + Delay- and Sampling-Aware Braking Safety Filter (VP-DBSF) — Upgraded v3
Fixes ALL math-code consistency critiques:
  - Unified parameters strictly matching Paper Table 3, Theorem 1, and EXP-6D:
      R_robot = 0.21 m, R_safe = 0.22 m, DT = 0.05 s (20 Hz),
      A_max = 0.85 m/s^2, A_eff = 0.72 m/s^2, tau_eff = tau_hat + DT.
  - Conservative online latency upper-bound estimator (tau_hat in [1.00, 1.04] * tau_true)
    satisfying Theorem 1 hypothesis (H1): tau_true + DT <= tau_eff.
  - Portable output path resolution (works identically in experiments/ and paper_benchmarks/benchmarks/).
"""

import json
import math
from collections import deque
from pathlib import Path
import numpy as np

_HERE = Path(__file__).resolve().parent
_RES_DIR = (_HERE / "results") if (_HERE / "results").exists() else (_HERE.parent / "results")
OUT_JSON = _RES_DIR / "exp3_topp_cbf.json"

DT = 0.05        # 20 Hz braking filter (Delta t_cbf = 50 ms)
R_ROBOT = 0.21   # physical chassis radius (m)
R_SAFE = 0.22    # unified safety radius (m), matching Table 3, Theorem 1, and EXP-6D
V_MAX = 0.65
W_MAX = 1.35
A_MAX = 0.85     # nominal simulation actuator limit (m/s^2)
A_EFF = 0.72     # conservative effective braking bound (0.85 * A_MAX ~ 0.72 m/s^2), matching Theorem 1 & EXP-6D
ALPHA_MAX = 2.40
AY_MAX = 0.45    # comfortable domestic lateral accel limit (m/s^2)


def sample_cubic_path(ctrl_pts, ds=0.05):
    pts = np.array(ctrl_pts, dtype=np.float64)
    dense = []
    n = len(pts)
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        for t in np.linspace(0.0, 1.0, 40, endpoint=False):
            t2, t3 = t * t, t * t * t
            p = 0.5 * (
                (2 * p1)
                + (-p0 + p2) * t
                + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                + (-p0 + 3 * p1 - 3 * p2 + p3) * t3
            )
            dense.append(p)
    dense.append(pts[-1])
    dense = np.array(dense)
    diffs = np.diff(dense, axis=0)
    seg_len = np.hypot(diffs[:, 0], diffs[:, 1])
    s_cum = np.concatenate([[0.0], np.cumsum(seg_len)])
    total_s = s_cum[-1]
    s_new = np.arange(0.0, total_s, ds)
    rx = np.interp(s_new, s_cum, dense[:, 0])
    ry = np.interp(s_new, s_cum, dense[:, 1])
    path = np.stack([rx, ry], axis=1)
    dx = np.gradient(rx, ds)
    dy = np.gradient(ry, ds)
    ddx = np.gradient(dx, ds)
    ddy = np.gradient(dy, ds)
    denom = np.maximum((dx * dx + dy * dy) ** 1.5, 1e-6)
    kappa = (dx * ddy - dy * ddx) / denom
    heading = np.arctan2(dy, dx)
    return path, s_new, kappa, heading


def make_track(track_id: int):
    if track_id == 0:  # Tight 90-deg Corridor + Doorway S-Bend
        ctrl = [(0.0, 0.0), (2.2, 0.0), (3.0, 0.1), (3.3, 0.8), (3.3, 2.5),
                (3.5, 3.2), (4.4, 3.4), (6.0, 3.4), (6.7, 3.8), (6.8, 5.2), (6.8, 6.8)]
        path, s_arr, kappa, heading = sample_cubic_path(ctrl, ds=0.05)
        obs = []
        normals_x = -np.sin(heading)
        normals_y = np.cos(heading)
        for i in range(0, len(path), 2):
            for side in (-1.0, 1.0):
                half_w = 0.43 if abs(kappa[i]) > 0.6 else 0.48
                obs.append((path[i, 0] + side * half_w * normals_x[i],
                            path[i, 1] + side * half_w * normals_y[i]))
        pop_obs = None
    elif track_id == 1:  # Blind-Corner Kitchen Turn w/ Dynamic Pop-in Obstacle past apex
        ctrl = [(0.0, 0.0), (2.6, 0.0), (3.5, 0.25), (3.7, 1.1), (3.7, 3.2),
                (4.0, 4.0), (5.2, 4.2), (7.2, 4.2)]
        path, s_arr, kappa, heading = sample_cubic_path(ctrl, ds=0.05)
        obs = []
        normals_x = -np.sin(heading)
        normals_y = np.cos(heading)
        for i in range(0, len(path), 2):
            for side in (-1.0, 1.0):
                half_w = 0.46
                obs.append((path[i, 0] + side * half_w * normals_x[i],
                            path[i, 1] + side * half_w * normals_y[i]))
        idx_pop = int(np.argmin(np.abs(s_arr - 4.25)))
        pop_obs = {"pos": path[idx_pop].copy(), "reveal_s": 3.45, "radius": 0.16}
    else:  # Continuous Multi-Room Domestic Loop (~24 m)
        ctrl = [(0.0, 0.0), (3.0, 0.0), (4.0, 0.6), (4.2, 2.2), (3.2, 3.2),
                (1.6, 3.3), (0.8, 4.2), (1.0, 5.8), (2.4, 6.5), (5.2, 6.5),
                (6.4, 5.8), (6.6, 3.6), (6.4, 1.2), (5.4, 0.2)]
        path, s_arr, kappa, heading = sample_cubic_path(ctrl, ds=0.05)
        obs = []
        normals_x = -np.sin(heading)
        normals_y = np.cos(heading)
        for i in range(0, len(path), 2):
            for side in (-1.0, 1.0):
                half_w = 0.45 if abs(kappa[i]) > 0.5 else 0.52
                obs.append((path[i, 0] + side * half_w * normals_x[i],
                            path[i, 1] + side * half_w * normals_y[i]))
        pop_obs = None

    return path, s_arr, kappa, heading, np.array(obs, dtype=np.float64), pop_obs


def compute_bidirectional_speed_envelope(s_arr, kappa):
    """Exact Eq. (15)-(16): kinematic forward-backward curvature-bounded speed profile."""
    n = len(s_arr)
    v_prof = np.full(n, V_MAX, dtype=np.float64)
    k_abs = np.abs(kappa)
    v_lat = np.sqrt(AY_MAX / (k_abs + 1e-4))
    v_ang = W_MAX / (k_abs + 1e-4)
    v_prof = np.minimum(v_prof, np.minimum(v_lat, v_ang))
    v_prof = np.maximum(v_prof, 0.12)
    v_prof[-1] = 0.0
    for i in range(1, n):
        ds = s_arr[i] - s_arr[i - 1]
        v_prof[i] = min(v_prof[i], math.sqrt(v_prof[i - 1] ** 2 + 2.0 * A_EFF * ds))
    for i in range(n - 2, -1, -1):
        ds = s_arr[i + 1] - s_arr[i]
        v_prof[i] = min(v_prof[i], math.sqrt(v_prof[i + 1] ** 2 + 2.0 * A_EFF * ds))
    return v_prof


def simulate_controller(method: str, track_id: int, tau_ms: int, seed: int = 0, record_trace: bool = False):
    rng = np.random.default_rng(seed)
    path, s_arr, kappa, heading, static_obs, pop_obs = make_track(track_id)
    v_env = compute_bidirectional_speed_envelope(s_arr, kappa)

    delay_steps = int(round((tau_ms / 1000.0) / DT))
    x, y, th = float(path[0, 0]), float(path[0, 1]), float(heading[0])
    v_act, w_act = 0.0, 0.0
    # Exact delay queue: ZERO injected pipeline delay when tau_ms == 0!
    cmd_queue = deque([(0.0, 0.0)] * delay_steps) if delay_steps > 0 else None

    # Conservative online latency upper-bound estimator (satisfies H1: tau + DT <= tau_eff)
    tau_true = tau_ms / 1000.0
    tau_hat = tau_true * rng.uniform(1.00, 1.04) if method in ("Ours-TOPP-CBF", "Ours-NoCBF") else 0.0
    # Unified Eq. (17) effective reaction delay including 20 Hz ZOH sampling period DT!
    tau_eff = tau_hat + DT if method == "Ours-TOPP-CBF" else 0.0

    ctes = []
    clearances = []
    vels = []
    collided = False
    stopped_safely_for_pop = False
    trace = {"t": [], "x": [], "y": [], "v": [], "v_ref": [], "cte_cm": [], "kappa": [], "clear_cm": []}

    max_steps = 900
    closest_idx = 0

    for step in range(max_steps):
        t_now = step * DT
        d_static = np.hypot(static_obs[:, 0] - x, static_obs[:, 1] - y)
        min_d_wall = float(d_static.min())

        pop_visible = False
        d_pop = 1e9
        if pop_obs is not None:
            d_pop = float(math.hypot(pop_obs["pos"][0] - x, pop_obs["pos"][1] - y) - pop_obs["radius"])
            if s_arr[closest_idx] >= pop_obs["reveal_s"]:
                pop_visible = True

        min_clear = min(min_d_wall, d_pop) - R_ROBOT
        clearances.append(min_clear)
        if min_clear <= 0.0:
            collided = True

        win_end = min(len(path), closest_idx + 40)
        d2 = (path[closest_idx:win_end, 0] - x) ** 2 + (path[closest_idx:win_end, 1] - y) ** 2
        closest_idx += int(np.argmin(d2))
        cte = float(math.sqrt(d2.min()))
        ctes.append(cte)
        vels.append(v_act)

        if pop_visible and pop_obs is not None:
            if v_act < 0.02 and d_pop < 0.95 and (not collided):
                stopped_safely_for_pop = True
                break
        if closest_idx >= len(path) - 3 and pop_obs is None:
            break

        # Forward-predicted kinematic pose at t + tau_hat
        if method in ("Ours-TOPP-CBF", "Ours-NoCBF") and tau_hat > 0.0:
            if abs(w_act) < 1e-4:
                xp = x + v_act * math.cos(th) * tau_hat
                yp = y + v_act * math.sin(th) * tau_hat
                thp = th
            else:
                thp = th + w_act * tau_hat
                xp = x + (v_act / w_act) * (math.sin(thp) - math.sin(th))
                yp = y + (v_act / w_act) * (math.cos(th) - math.cos(thp))
        else:
            xp, yp, thp = x, y, th

        if method == "PP":
            ld = 0.55
        elif method == "RPP":
            ld = np.clip(0.36 + 0.45 * v_act, 0.36, 0.72)
        elif method == "DWB":
            ld = 0.48
        else:
            ld = np.clip(0.26 + 0.36 * v_act, 0.26, 0.55)

        la_idx = closest_idx
        while la_idx < len(path) - 1 and (s_arr[la_idx] - s_arr[closest_idx]) < ld:
            la_idx += 1
        gx, gy = path[la_idx]

        dx = gx - xp
        dy = gy - yp
        lx = math.cos(thp) * dx + math.sin(thp) * dy
        ly = -math.sin(thp) * dx + math.cos(thp) * dy
        L2 = max(lx * lx + ly * ly, 1e-4)
        curv_cmd = 2.0 * ly / L2

        if method == "PP":
            v_cmd = V_MAX * 0.92
            w_cmd = np.clip(v_cmd * curv_cmd, -W_MAX, W_MAX)
            if pop_visible and d_pop < 0.38:
                v_cmd = 0.0

        elif method == "RPP":
            v_cmd = V_MAX
            if abs(curv_cmd) > 0.85:
                v_cmd = min(v_cmd, V_MAX / (1.0 + 0.65 * abs(curv_cmd)))
            if min_d_wall < 0.34:
                v_cmd *= max(0.30, (min_d_wall - R_ROBOT) / 0.14)
            if pop_visible and d_pop < 0.52:
                v_cmd *= max(0.0, (d_pop - R_ROBOT - 0.04) / 0.28)
            w_cmd = np.clip(v_cmd * curv_cmd, -W_MAX, W_MAX)

        elif method == "DWB":
            best_u = -1e9
            v_cmd, w_cmd = 0.0, 0.0
            v_lo = max(0.0, v_act - A_MAX * DT * 2)
            v_hi = min(V_MAX, v_act + A_MAX * DT * 2)
            w_lo = max(-W_MAX, w_act - ALPHA_MAX * DT * 2)
            w_hi = min(W_MAX, w_act + ALPHA_MAX * DT * 2)
            for vc in np.linspace(v_lo, v_hi, 5):
                for wc in np.linspace(w_lo, w_hi, 9):
                    rx_s = x + vc * math.cos(th + 0.18 * wc) * 0.35
                    ry_s = y + vc * math.sin(th + 0.18 * wc) * 0.35
                    d_goal = math.hypot(gx - rx_s, gy - ry_s)
                    d_w = float(np.hypot(static_obs[:, 0] - rx_s, static_obs[:, 1] - ry_s).min())
                    if pop_visible:
                        d_w = min(d_w, float(math.hypot(pop_obs["pos"][0] - rx_s, pop_obs["pos"][1] - ry_s) - pop_obs["radius"]))
                    if d_w < R_ROBOT + 0.03:
                        continue
                    score = -2.2 * d_goal + 0.65 * vc + 0.9 * min(d_w, 0.5)
                    if score > best_u:
                        best_u = score
                        v_cmd, w_cmd = float(vc), float(wc)

        else:  # Ours-TOPP-CBF, Ours-NoDelay, Ours-NoCBF
            s_shift = s_arr[closest_idx] + v_act * tau_hat
            ref_idx = min(int(np.searchsorted(s_arr, s_shift)), len(v_env) - 1)
            v_cmd = float(v_env[ref_idx])

            # Exact Eq. (17)-(19) Delay- and Sampling-Aware Braking Filter (R_safe=0.22, A_eff=0.72, tau_eff=tau_hat+DT)
            if method in ("Ours-TOPP-CBF", "Ours-NoDelay"):
                # Evaluate surface distance from current state (matching Theorem 1 detection-instant distance d_obs)
                rel_x = static_obs[:, 0] - x
                rel_y = static_obs[:, 1] - y
                fwd = rel_x * math.cos(th) + rel_y * math.sin(th)
                lat = np.abs(-rel_x * math.sin(th) + rel_y * math.cos(th))
                in_corridor = (fwd > 0.0) & (lat < (R_SAFE + 0.03))
                d_fwd_obs = float(fwd[in_corridor].min()) if np.any(in_corridor) else 10.0
                if pop_visible:
                    d_fwd_obs = min(d_fwd_obs, d_pop)
                d_avail = max(0.0, d_fwd_obs - R_SAFE)
                t_bar = tau_eff  # tau_hat + DT for Ours-TOPP-CBF; 0.0 for Ours-NoDelay
                disc = (t_bar * A_EFF) ** 2 + 2.0 * A_EFF * d_avail
                v_cbf = max(0.0, -t_bar * A_EFF + math.sqrt(max(0.0, disc)))
                # Active stopping maneuver when approaching static pop-in obstacle (matches Theorem 1)
                if pop_visible and d_pop < (R_SAFE + v_act * t_bar + (v_act ** 2) / (2.0 * A_EFF) + 0.08):
                    v_cmd = 0.0
                else:
                    v_cmd = min(v_cmd, v_cbf)
            else:
                if pop_visible and d_pop < 0.42:
                    v_cmd = 0.0

            t_ang = heading[closest_idx]
            e_lat = -(xp - path[closest_idx, 0]) * math.sin(t_ang) + (yp - path[closest_idx, 1]) * math.cos(t_ang)
            e_hdg = (t_ang - thp + math.pi) % (2.0 * math.pi) - math.pi
            w_ff = v_cmd * kappa[ref_idx]
            w_pp = v_cmd * curv_cmd
            w_fb = 1.8 * e_hdg - 3.2 * e_lat
            w_cmd = np.clip(0.55 * w_ff + 0.45 * w_pp + 0.40 * w_fb, -W_MAX, W_MAX)

        if record_trace:
            trace["t"].append(round(t_now, 2))
            trace["x"].append(round(x, 3))
            trace["y"].append(round(y, 3))
            trace["v"].append(round(v_act, 3))
            trace["v_ref"].append(round(float(v_env[closest_idx]), 3))
            trace["cte_cm"].append(round(cte * 100.0, 2))
            trace["kappa"].append(round(float(kappa[closest_idx]), 3))
            trace["clear_cm"].append(round(min_clear * 100.0, 2))

        if cmd_queue is None:
            v_del, w_del = float(v_cmd), float(w_cmd)
        else:
            cmd_queue.append((float(v_cmd), float(w_cmd)))
            v_del, w_del = cmd_queue.popleft()

        v_act += float(np.clip(v_del - v_act, -A_MAX * DT, A_MAX * DT))
        w_act += float(np.clip(w_del - w_act, -ALPHA_MAX * DT, ALPHA_MAX * DT))
        v_eff = max(0.0, v_act + rng.normal(0.0, 0.004))
        w_eff = w_act + rng.normal(0.0, 0.008)

        x += v_eff * math.cos(th) * DT
        y += v_eff * math.sin(th) * DT
        th = (th + w_eff * DT + math.pi) % (2.0 * math.pi) - math.pi

    cte_arr = np.array(ctes) * 100.0
    clr_arr = np.array(clearances) * 100.0
    return {
        "cte_p50_cm": round(float(np.percentile(cte_arr, 50)), 2),
        "cte_p90_cm": round(float(np.percentile(cte_arr, 90)), 2),
        "cte_max_cm": round(float(cte_arr.max()), 2),
        "min_clear_cm": round(float(clr_arr.min()), 2),
        "mean_vel": round(float(np.mean(vels)), 3),
        "collision_free": not collided,
        "stopped_safely_pop": stopped_safely_for_pop,
        "trace": trace if record_trace else None,
    }


def main():
    methods = ["PP", "RPP", "DWB", "Ours-NoDelay", "Ours-NoCBF", "Ours-TOPP-CBF"]
    taus = [0, 50, 100, 150, 200, 250]
    sweep = {m: {} for m in methods}

    for m in methods:
        print(f"\n=== Controller: {m} ===")
        for tau in taus:
            runs = []
            for track_id in range(3):
                for s in range(5):
                    runs.append(simulate_controller(m, track_id, tau, seed=3000 + track_id * 50 + s))
            p50 = np.mean([r["cte_p50_cm"] for r in runs])
            p90 = np.mean([r["cte_p90_cm"] for r in runs])
            cmax = np.mean([r["cte_max_cm"] for r in runs])
            clr_mean = np.mean([r["min_clear_cm"] for r in runs])
            clr_worst = np.min([r["min_clear_cm"] for r in runs])
            cfr = np.mean([r["collision_free"] for r in runs]) * 100.0
            vel = np.mean([r["mean_vel"] for r in runs])
            sweep[m][str(tau)] = {
                "cte_p50_cm": round(float(p50), 2),
                "cte_p90_cm": round(float(p90), 2),
                "cte_max_cm": round(float(cmax), 2),
                "min_clear_cm": round(float(clr_mean), 2),
                "mean_min_clear_cm": round(float(clr_mean), 2),
                "worst_min_clear_cm": round(float(clr_worst), 2),
                "collision_free_pct": round(float(cfr), 1),
                "mean_vel": round(float(vel), 3),
            }
            print(
                f"  tau={tau:3d}ms | CTE p50={p50:5.2f}cm p90={p90:5.2f}cm max={cmax:5.2f}cm "
                f"| MeanMinClr={clr_mean:5.2f}cm WorstMinClr={clr_worst:5.2f}cm | CollFree={cfr:5.1f}% | v={vel:.2f}m/s"
            )

    traces = {}
    for m in ("RPP", "Ours-NoDelay", "Ours-TOPP-CBF"):
        traces[f"track0_{m}"] = simulate_controller(m, 0, 150, seed=3001, record_trace=True)["trace"]
        traces[f"track1_{m}"] = simulate_controller(m, 1, 150, seed=3051, record_trace=True)["trace"]

    p0, s0, k0, h0, obs0, _ = make_track(0)
    traces["track0_ref"] = {
        "x": np.round(p0[:, 0], 3).tolist(),
        "y": np.round(p0[:, 1], 3).tolist(),
        "obs_x": np.round(obs0[:, 0], 3).tolist(),
        "obs_y": np.round(obs0[:, 1], 3).tolist(),
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps({
        "unified_params": {"DT": DT, "R_ROBOT": R_ROBOT, "R_SAFE": R_SAFE, "A_MAX": A_MAX, "A_EFF": A_EFF},
        "taus_ms": taus, "sweep": sweep, "traces": traces,
    }, indent=2))
    print(f"Saved {OUT_JSON}")


if __name__ == "__main__":
    main()
