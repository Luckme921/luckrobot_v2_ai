"""
Cross-platform table verifier for LuckRobot v1.4-paper reproducibility package.
Reads EXP-1..EXP-7 JSON artifacts directly (no hardcoded absolute paths) and prints
every quantitative metric reported in Tables 2-13 of the Autonomous Robots manuscript.
"""
import argparse
import json
from pathlib import Path


def resolve_results_dir(cli_dir: str | None = None) -> Path:
    if cli_dir:
        return Path(cli_dir)
    here = Path(__file__).resolve().parent
    for cand in (here / "results", here.parent / "results"):
        if (cand / "exp1_hsalof.json").exists():
            return cand
    raise FileNotFoundError("Could not locate results/exp1_hsalof.json relative to script")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", type=str, default=None)
    args = ap.parse_args()
    res_dir = resolve_results_dir(args.results_dir)

    d1_raw = json.loads((res_dir / "exp1_hsalof.json").read_text(encoding="utf-8"))
    d1 = d1_raw["results"]
    d2 = json.loads((res_dir / "exp2_lit_explore.json").read_text(encoding="utf-8"))
    d3 = json.loads((res_dir / "exp3_topp_cbf.json").read_text(encoding="utf-8"))["sweep"]
    d4 = json.loads((res_dir / "exp4_kast_map.json").read_text(encoding="utf-8"))
    d5 = json.loads((res_dir / "exp5_cerebrum.json").read_text(encoding="utf-8"))
    d6 = json.loads((res_dir / "exp6_stress_e2e.json").read_text(encoding="utf-8"))
    d7_path = res_dir / "exp7_physical_jetson_audit.json"
    d7 = json.loads(d7_path.read_text(encoding="utf-8")) if d7_path.exists() else None

    print("=== TABLE 4 (EXP-1 HS-ALOF: Recall / FalseClear / Ghosts / 2D A* 3D-Swept Safe / Consist / KiB) ===")
    for k in ["LiDAR-Only", "Naive-Merged-2D", "VoxelLayer-Decay", "VoxelLayer-Persistent",
              "HS-ALOF-NoObsClear", "HS-ALOF-Uncalib", "HS-ALOF"]:
        r = d1[k]
        cons = r.get("free_space_consistency_rate", r["collision_free_rate"])["mean"]
        print(f"  {k:22s} | Rec={r['overhang_recall']['mean']:5.1f}±{r['overhang_recall']['std']:.1f}% | "
              f"FC={r['false_clear_rate']['mean']:5.1f}% | Gh={r['ghost_cells']['mean']:5.1f} | "
              f"3DSafe(A*)={r['collision_free_rate']['mean']:5.1f}% | Cons={cons:5.1f}% | Mem={r['mem_kb']['mean']:5.1f} KiB")

    print("\n=== TABLE 6 (EXP-2 LIT-Explore Overall + Apt-2 Loop + Apt-4 DynRec + EXP-2B Warp Stress) ===")
    ha = d2.get("hungarian_audit", {})
    if ha:
        print(f"  Hungarian Audit (Apt-2): n={ha['n_loop_closures']}, acc={ha['match_acc_pct']:.1f}%, "
              f"mean_W={ha['mean_affinity_W']:.2f}, runtime={ha['mean_runtime_ms']:.3f} ms")
    for k in ["Nearest-Frontier", "Explore-Lite", "TARE-2D", "FAEL-2D",
              "LIT-NoLoopReassoc", "LIT-NoBranchDFS", "LIT-NoOcclusionFSM", "LIT-Explore"]:
        ov = d2["overall"][k]
        a2 = d2["apartments"]["Apt2_Large3BRLoop"][k]
        a4 = d2["apartments"]["Apt4_DynamicDoor"][k]
        print(f"  {k:20s} | Cov={ov['final_cov']['mean']:5.1f}% | R95={ov['reached_95_pct']:5.1f}% | "
              f"T95={ov['time_to_95']['mean']:5.1f}s | Len={ov['path_len_m']['mean']:5.1f}m | "
              f"Bk={ov['backtracks']['mean']:4.1f} | Apt2_R95={a2['reached_95_pct']:5.1f}% | Apt4_DynRec={a4['dyn_recovery_pct']:5.1f}%")
    if "exp2b_reassoc_stress" in d2:
        print("  EXP-2B Severe Loop-Closure Warp & Merge Stress (100 trials):")
        for k, v in d2["exp2b_reassoc_stress"].items():
            print(f"    {k:22s}: MatchAcc={v['room_match_acc_pct']:5.1f}% | DupColl={v['dup_collision_rate_pct']:4.1f}% | FalseCovLeak={v['false_covered_leak_pct']:5.1f}%")

    print("\n=== TABLE 7 (EXP-3 VP-DBSF at tau=0, 150, 250 ms; Exact Zero-Delay Queue + Mean/Worst Clr) ===")
    for k in ["PP", "RPP", "DWB", "Ours-NoDelay", "Ours-NoCBF", "Ours-TOPP-CBF"]:
        r0, r150, r250 = d3[k]["0"], d3[k]["150"], d3[k]["250"]
        print(f"  {k:15s} | 0ms: {r0['cte_p50_cm']:5.2f}cm {r0['collision_free_pct']:5.1f}% {r0['mean_vel']:.2f}m/s | "
              f"150ms: {r150['cte_p50_cm']:5.2f}cm {r150['collision_free_pct']:5.1f}% {r150['mean_vel']:.2f}m/s | "
              f"250ms: {r250['cte_p50_cm']:5.2f}cm {r250['collision_free_pct']:5.1f}% {r250['mean_vel']:.2f}m/s "
              f"(Clr250 mean={r250.get('mean_min_clear_cm', r250['min_clear_cm']):.2f}/worst={r250.get('worst_min_clear_cm', 0.0):.2f}cm)")

    print("\n=== TABLES 8 & 9 (EXP-4 / 4B / 4C / 4C-Stress KAST-Map) ===")
    pa = d4["pillar_a"]["KAST-Map"]
    print(f"  Pillar A KAST-Map: {pa['vlm_frames']:.1f} frames (-{pa['token_reduction_pct']:.1f}% vs 2-cam, "
          f"-{pa['vs_single_rgb_save_pct']:.1f}% vs 1-cam), PostLC={pa['post_lc_err_cm']:.2f} cm, "
          f"F1={pa['cluster_f1_pct']:.1f}%, JSON={pa['actual_graph_json_kb']:.1f} KB, Total={pa['map_mb']:.2f} MB")
    for k, v in d4["pillar_b"].items():
        print(f"  Pillar B {k:14s}: Amb={v['ambiguous_acc_pct']:5.1f}% (n={v['amb_n']}: {v.get('amb_door_n',0)}d+{v.get('amb_table_n',0)}t) | "
              f"All={v['overall_acc_pct']:5.1f}% (n={v['total_n']}) | Unnec={v['unnecessary_ask_pct']:5.1f}% | Turns={v['avg_turns']:.2f}")
    for k, v in d4["pillar_c"].items():
        print(f"  Pillar C {k:16s}: WallFail={v['wall_backside_fail_pct']:5.2f}% | Valid(All355)={v['valid_dock_rate_pct']:6.2f}% ({v.get('valid_poses',0)}/{v.get('total_queries',355)}) | "
              f"CondValid={v.get('conditional_valid_pct', v['valid_dock_rate_pct']):6.2f}% | NoFeas={v.get('no_feasible_pose_pct',0.0):5.2f}% | Dist={v['dist_err_m']:.3f}m | Ang={v['ang_err_deg']:.1f}deg")
    eb = d4["exp4b_open_set_rejection"]
    print(f"  EXP-4B Open-Set ROC (@tau={eb['default_tau_reject']}): UnrelRej={eb['absent_unrelated_safe_reject_pct']:.1f}%, "
          f"NearMissRej={eb['near_miss_distractor_safe_reject_pct']:.1f}% (FAR={eb['near_miss_far_pct']:.1f}%), "
          f"ValidFRR={eb['valid_in_map_frr_pct']:.1f}%, PersistAbort={eb['persistent_ambig_kast_safe_abort_pct']:.1f}%")
    r4s = d4["exp4c_hard_disambiguation"]["r4_split"]
    print(f"  EXP-4C (R4 split: {r4s['clean_replies']} clean / {r4s['corrupted_replies']} corrupted):")
    for pol, v in d4["exp4c_hard_disambiguation"]["policies"].items():
        print(f"    {pol:15s} | R1={v['r1_qualified_unnec_ask_pct']:5.1f}% | R2={v['r2_underspec_acc_pct']:5.1f}% | "
              f"R3={v['r3_skewed_synonym_acc_pct']:5.1f}% | R4 C/W/SA/UA={v['r4_correct_disp_pct']:4.1f}/{v['r4_wrong_disp_pct']:4.1f}/{v['r4_safe_abort_pct']:4.1f}/{v['r4_unnec_abort_pct']:4.1f}% | "
              f"R5={v['r5_low_conf_safe_reject_pct']:5.1f}% | Turns={v['avg_turns_500q']:.2f}")
    if "exp4c_reply_stress" in d4:
        print("  EXP-4C-Stress (600 NL / Colloquial / ASR / Negation / Conditional Read-Back Queries):")
        for reg, vv in d4["exp4c_reply_stress"].items():
            if reg == "negation_unit_audit_500":
                print(f"    Negation 5-Phrase Unit Audit (500): {vv}")
                continue
            r1, r2 = vv["KAST-Full-1R"], vv["KAST-Full-2R"]
            rb_str = ""
            if "readback_catch_rate_sensitivity_sweep" in vv:
                sw = vv["readback_catch_rate_sensitivity_sweep"]
                exp_w = "/".join(f"{sw[k]['theoretical_expected_wrong_pct']:.1f}" for k in ("p_catch_0pct","p_catch_50pct","p_catch_80pct","p_catch_95pct"))
                sim_w = "/".join(f"{sw[k]['sim_wrong_pct']:.0f}" for k in ("p_catch_0pct","p_catch_50pct","p_catch_80pct","p_catch_95pct"))
                rb_str = f" | RB sweep (0/50/80/95%): exp={exp_w}%, sim={sim_w}%"
            print(f"    {reg:30s} | 1R C/W/A={r1['correct_pct']:5.1f}/{r1['wrong_pct']:4.1f}/{r1['abort_pct']:4.1f}% | "
                  f"2R C/W/A={r2['correct_pct']:5.1f}/{r2['wrong_pct']:4.1f}/{r2['abort_pct']:4.1f}% (T={r2['avg_turns']:.2f}){rb_str}")

    print("\n=== TABLE 10 (EXP-5 Cerebrum ToolBatch + Streaming TTS) ===")
    for k, v in d5["tool_batch"].items():
        print(f"  ToolBatch k={k}: seq={v['seq_mean_ms']:.1f}ms -> ours={v['batch_mean_ms']:.1f}ms ({v['speedup_x']:.2f}x), race={v['unsafe_race_pct']:.1f}% -> {v['batch_race_pct']:.1f}%")
    tts = d5["streaming_tts"]
    print(f"  TTS: Blocking={tts['blocking_ttfa_ms']['mean']:.1f}ms -> Stream={tts['stream_3w_ttfa_ms']['mean']:.1f}ms (-{tts['ttfa_reduction_pct']:.1f}%), "
          f"DecErr={tts['naive_decimal_corrupt_pct']:.1f}%->{tts['safe_decimal_corrupt_pct']:.1f}%, "
          f"Stall@0.85={tts['rtf_contention_sweep']['0.85']['stall_1w_pct']:.1f}%->{tts['rtf_contention_sweep']['0.85']['stall_3w_pct']:.1f}%, "
          f"Stall@1.15={tts['rtf_contention_sweep']['1.15']['stall_1w_pct']:.1f}%->{tts['rtf_contention_sweep']['1.15']['stall_3w_pct']:.1f}%")

    print("\n=== TABLES 11 & 12 (EXP-6A Unified 150/200ms & EXP-6D Margin + a_eff Sweep) ===")
    for lat_key in ("unified_150ms", "unified_200ms"):
        if lat_key in d6["exp6a_e2e"]:
            print(f"  EXP-6A [{lat_key}]:")
            for k, v in d6["exp6a_e2e"][lat_key].items():
                print(f"    {k:24s}: Succ={v['success']:5.1f}% | Exp={v['fail_explore']:4.1f} | Amb={v['fail_ambig']:4.1f} | Dock={v['fail_wall_dock']:4.1f} | OH={v['fail_overhang']:4.1f} | Ctrl={v['fail_ctrl']:4.1f}")
    for reg in ("in_assumption_H1_H3", "out_of_assumption_stress"):
        sub = d6["exp6d_highspeed_cbf"][reg]
        print(f"  EXP-6D [{reg}]:")
        for ctrl in ("RPP", "RPP-Tuned", "Ours-NoDelay", "Ours-TOPP-CBF"):
            c0, c150, c250 = sub[ctrl]["0"], sub[ctrl]["150"], sub[ctrl]["250"]
            extra = f" H1-H3@250={c250.get('h1_h2_h3_met')}" if "h1_h2_h3_met" in c250 else ""
            print(f"    {ctrl:14s} | CF 0/150/250={c0['safe_pct']:5.1f}/{c150['safe_pct']:5.1f}/{c250['safe_pct']:5.1f}% | "
                  f"Margin={c0['margin_ok_pct']:5.1f}/{c150['margin_ok_pct']:5.1f}/{c250['margin_ok_pct']:5.1f}% | "
                  f"w250={c250['worst_clr_cm']:+6.2f}cm | v={c0['mean_v']:.3f}/{c150['mean_v']:.3f}/{c250['mean_v']:.3f} m/s{extra}")
    if "adversarial_boundary_1000" in d6["exp6d_highspeed_cbf"]:
        adv = d6["exp6d_highspeed_cbf"]["adversarial_boundary_1000"]
        print(f"  EXP-6D [adversarial_boundary_1000]: trials={adv['trials']}, pre_steps={adv['pre_trigger_steps_checked']}, "
              f"dispV={adv['single_step_disp_bound_violations']}, invV={adv['inductive_I_violations']}, "
              f"rsafeV={adv['rsafe_violations']}, minI={adv['min_inductive_margin_mm']}mm, worstClr={adv['worst_robot_surface_clearance_mm']}mm")
    if "aeff_sensitivity_sweep" in d6["exp6d_highspeed_cbf"]:
        print("  EXP-6D [aeff_sensitivity_sweep]:")
        for sk, sv in d6["exp6d_highspeed_cbf"]["aeff_sensitivity_sweep"].items():
            o250 = sv["results"]["Ours-TOPP-CBF"]["250"]
            r250 = sv["results"]["RPP-Tuned"]["250"]
            print(f"    {sk:25s} | d_req={sv['d_sense_stat_250ms_m']:.3f}m | CF/M={o250['safe_pct']:.0f}/{o250['margin_ok_pct']:.0f}% | "
                  f"w250={o250['worst_clr_cm']:+5.2f}cm | H1-H3={o250['h1_h2_h3_met']} | sp250={o250['mean_v']/r250['mean_v']:.2f}x")

    if d7 and "full_16bag_closed_loop_navigation_campaign" in d7:
        c16 = d7["full_16bag_closed_loop_navigation_campaign"]
        print("\n=== FULL 16-BAG LIVE ROS 2 CLOSED-LOOP PHYSICAL NAVIGATION CAMPAIGN (Table 13 / Sec. 6.8) ===")
        print(f"  {c16['total_bags']} live bags | {c16['total_duration_s']:.1f} s ({c16['total_duration_s']/3600:.2f} h) | "
              f"path={c16['total_wheel_path_m']:.2f} m | plans={c16['total_global_plans']} | "
              f"eps={c16['total_closed_loop_episodes_reached']}/{c16['total_closed_loop_episodes']} ({c16['all16_episode_reach_rate_pct']}%, med CTE p90={c16['all16_episode_cte_p90_median_cm']} cm) | "
              f"cam_int={c16['camera_compliant_intervals_le_350ms']}/{c16['total_camera_adjacent_intervals']} ({c16['camera_interframe_compliance_pct']:.3f}%, mov_gaps={c16['camera_active_motion_gaps_gt_350ms']}, max_mov={c16['camera_active_motion_max_gap_s']}s) | "
              f"CM_unified={c16['cm_unified_all16_changed_total']} ({c16['cm_unified_all16_pct']}%, Oct25={c16['cm_unified_oct25_4bag_changed_total']}) | "
              f"tegra={c16['total_tegrastats_s']} s (CPU p50={c16['cpu_p50_range_pct']}%, peak={c16['cpu_peak_pct']}%)")
    if d7 and "physical_braking_16bag_audit" in d7:
        br = d7["physical_braking_16bag_audit"]
        print("\n=== PHYSICAL 16-BAG BRAKING DISTRIBUTION (Suite 9 / Table 2) ===")
        print(f"  Scanned {br['total_bags_scanned']} live bags ({br['total_duration_s']:.1f} s), max_vx={br['max_ekf_vx_ms']:.3f} m/s, "
              f"n_stops>=0.25m/s={br['n_stops_from_ge_025_ms']}, peak200ms_all22={br['peak_200ms_decel_all22_summary_ms2']}, "
              f"top2={br['peak_200ms_motor_decel_range_top2_ms2']}, e2e_all22={br['e2e_avg_decel_all22_summary_ms2']}, CM_zero_cuts={len(br['collision_monitor_zero_cut_stops'])}")


if __name__ == "__main__":
    main()
