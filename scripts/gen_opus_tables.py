#!/usr/bin/env python3
"""Generates pkg/waaudio/opus_tables.blood from the constant tables of the public Opus reference.

The numbers are part of the format (RFC 6716) and come from libopus under its BSD licence; see
THIRD_PARTY_NOTICES.md. Needs the `gh` command and network, and only runs when the tables change.
"""
import base64
import re
import subprocess
import sys

TAG = "v1.5.2"
OUT = "pkg/waaudio/opus_tables.blood"
# Named numbers used inside the tables (silk/define.h).
NAMED = {"OFFSET_VL_Q10": 32, "OFFSET_VH_Q10": 100, "OFFSET_UVL_Q10": 100, "OFFSET_UVH_Q10": 240}
# file: [(name there, name here, element type)]
WANT = {
    "celt/static_modes_float.h": [("logN400", "LOG_N", "i64"), ("cache_index50", "CACHE_INDEX", "i64"), ("cache_bits50", "CACHE_BITS", "u8"), ("cache_caps50", "CACHE_CAPS", "u8")],
    "celt/modes.c": [("eband5ms", "BAND_EDGES", "i64"), ("band_allocation", "BAND_ALLOCATION", "u8")],
    "celt/quant_bands.c": [("eMeans", "BAND_MEANS", "f32"), ("e_prob_model", "ENERGY_MODEL", "u8"), ("small_energy_icdf", "SMALL_ENERGY_ICDF", "u8")],
    "celt/celt.c": [("tf_select_table", "TF_SELECT", "i8")],
    "celt/celt.h": [("trim_icdf", "TRIM_ICDF", "u8"), ("spread_icdf", "SPREAD_ICDF", "u8"), ("tapset_icdf", "TAPSET_ICDF", "u8")],
    "celt/rate.c": [("LOG2_FRAC_TABLE", "LOG2_FRAC", "u8")],
    "celt/bands.c": [("ordery_table", "ORDERY", "u8")],
    "silk/tables_gain.c": [("silk_gain_iCDF", "GAIN_ICDF", "u8"), ("silk_delta_gain_iCDF", "DELTA_GAIN_ICDF", "u8")],
    "silk/tables_LTP.c": [("silk_LTP_per_index_iCDF", "LTP_PERIOD_ICDF", "u8"), ("silk_LTP_gain_iCDF_0", "LTP_GAIN_ICDF_0", "u8"), ("silk_LTP_gain_iCDF_1", "LTP_GAIN_ICDF_1", "u8"),
                          ("silk_LTP_gain_iCDF_2", "LTP_GAIN_ICDF_2", "u8"), ("silk_LTP_gain_vq_0", "LTP_GAIN_VQ_0", "i8"), ("silk_LTP_gain_vq_1", "LTP_GAIN_VQ_1", "i8"), ("silk_LTP_gain_vq_2", "LTP_GAIN_VQ_2", "i8")],
    "silk/tables_NLSF_CB_NB_MB.c": [("silk_NLSF_CB1_NB_MB_Q8", "NB_CB1", "u8"), ("silk_NLSF_CB1_Wght_Q9", "NB_WEIGHT", "i16"), ("silk_NLSF_CB1_iCDF_NB_MB", "NB_CB1_ICDF", "u8"), ("silk_NLSF_CB2_SELECT_NB_MB", "NB_CB2_SELECT", "u8"),
                                    ("silk_NLSF_CB2_iCDF_NB_MB", "NB_CB2_ICDF", "u8"), ("silk_NLSF_PRED_NB_MB_Q8", "NB_PRED", "u8"), ("silk_NLSF_DELTA_MIN_NB_MB_Q15", "NB_DELTA_MIN", "i16")],
    "silk/tables_NLSF_CB_WB.c": [("silk_NLSF_CB1_WB_Q8", "WB_CB1", "u8"), ("silk_NLSF_CB1_WB_Wght_Q9", "WB_WEIGHT", "i16"), ("silk_NLSF_CB1_iCDF_WB", "WB_CB1_ICDF", "u8"), ("silk_NLSF_CB2_SELECT_WB", "WB_CB2_SELECT", "u8"),
                                 ("silk_NLSF_CB2_iCDF_WB", "WB_CB2_ICDF", "u8"), ("silk_NLSF_PRED_WB_Q8", "WB_PRED", "u8"), ("silk_NLSF_DELTA_MIN_WB_Q15", "WB_DELTA_MIN", "i16")],
    "silk/tables_other.c": [("silk_stereo_pred_quant_Q13", "STEREO_PRED", "i16"), ("silk_stereo_pred_joint_iCDF", "STEREO_JOINT_ICDF", "u8"), ("silk_stereo_only_code_mid_iCDF", "MID_ONLY_ICDF", "u8"), ("silk_LBRR_flags_2_iCDF", "LBRR_2_ICDF", "u8"),
                            ("silk_LBRR_flags_3_iCDF", "LBRR_3_ICDF", "u8"), ("silk_lsb_iCDF", "LSB_ICDF", "u8"), ("silk_LTPscale_iCDF", "LTP_SCALE_ICDF", "u8"), ("silk_type_offset_VAD_iCDF", "TYPE_ACTIVE_ICDF", "u8"),
                            ("silk_type_offset_no_VAD_iCDF", "TYPE_QUIET_ICDF", "u8"), ("silk_NLSF_interpolation_factor_iCDF", "NLSF_MIX_ICDF", "u8"), ("silk_Quantization_Offsets_Q10", "QUANT_OFFSETS", "i16"), ("silk_LTPScales_table_Q14", "LTP_SCALES", "i16"),
                            ("silk_uniform3_iCDF", "UNIFORM3_ICDF", "u8"), ("silk_uniform4_iCDF", "UNIFORM4_ICDF", "u8"), ("silk_uniform5_iCDF", "UNIFORM5_ICDF", "u8"), ("silk_uniform6_iCDF", "UNIFORM6_ICDF", "u8"), ("silk_uniform8_iCDF", "UNIFORM8_ICDF", "u8"),
                            ("silk_NLSF_EXT_iCDF", "NLSF_EXT_ICDF", "u8")],
    "silk/tables_pitch_lag.c": [("silk_pitch_lag_iCDF", "PITCH_LAG_ICDF", "u8"), ("silk_pitch_delta_iCDF", "PITCH_DELTA_ICDF", "u8"), ("silk_pitch_contour_iCDF", "CONTOUR_ICDF", "u8"), ("silk_pitch_contour_NB_iCDF", "CONTOUR_NB_ICDF", "u8"),
                                ("silk_pitch_contour_10_ms_iCDF", "CONTOUR_10_ICDF", "u8"), ("silk_pitch_contour_10_ms_NB_iCDF", "CONTOUR_10_NB_ICDF", "u8")],
    "silk/tables_pulses_per_block.c": [("silk_pulses_per_block_iCDF", "PULSES_ICDF", "u8"), ("silk_rate_levels_iCDF", "RATE_LEVELS_ICDF", "u8"), ("silk_shell_code_table0", "SHELL_0", "u8"), ("silk_shell_code_table1", "SHELL_1", "u8"),
                                       ("silk_shell_code_table2", "SHELL_2", "u8"), ("silk_shell_code_table3", "SHELL_3", "u8"), ("silk_shell_code_table_offsets", "SHELL_OFFSETS", "u8"), ("silk_sign_iCDF", "SIGN_ICDF", "u8")],
    "silk/pitch_est_tables.c": [("silk_CB_lags_stage2_10_ms", "LAGS_NB_10", "i8"), ("silk_CB_lags_stage3_10_ms", "LAGS_10", "i8"), ("silk_CB_lags_stage2", "LAGS_NB", "i8"), ("silk_CB_lags_stage3", "LAGS", "i8")],
    "silk/table_LSF_cos.c": [("silk_LSFCosTab_FIX_Q12", "LSF_COS", "i16")],
    "silk/resampler_rom.c": [("silk_resampler_frac_FIR_12", "FRAC_FIR", "i16")],
    "silk/resampler.c": [("delay_matrix_dec", "RESAMPLER_DELAY", "i8")],
}


def read(path):
    done = subprocess.run(["gh", "api", f"repos/xiph/opus/contents/{path}?ref={TAG}", "--jq", ".content"], capture_output=True, text=True, timeout=60, check=True)
    source = base64.b64decode(done.stdout).decode()
    return re.sub(r"//[^\n]*", "", re.sub(r"/\*.*?\*/", "", source, flags=re.S))


def numbers(source, name):
    at = re.search(r"\b" + name + r"\s*(\[[^;{}=]*\])+\s*=\s*\{", source)
    # Float builds come second where a table exists for both.
    if name == "eMeans":
        at = list(re.finditer(r"\beMeans\s*\[[^\]]*\]\s*=\s*\{", source))[-1]
    depth, end = 1, at.end()
    while depth:
        depth += {"{": 1, "}": -1}.get(source[end], 0)
        end += 1
    body = re.sub(r"#if[^\n]*CUSTOM[^\n]*\n.*?#endif", "", source[at.end():end - 1], flags=re.S)
    body = re.sub(r"\b\d+\s*\)\s*\*|QCONST\w+\(", "", body)
    return [eval(x.strip().rstrip("f"), {"__builtins__": {}}, NAMED) for x in re.sub(r"[{}\n]", ",", body).split(",") if x.strip()]


def main():
    out = ["/// Generated by scripts/gen_opus_tables.py from the Opus reference; do not edit.", "/// Copyright 2001-2023 Xiph.Org, Skype Limited, Octasic and others, BSD licence.", "namespace waaudio", ""]
    for path, names in WANT.items():
        source = read(path)
        for there, here, kind in names:
            values = numbers(source, there)
            rows, row = [], ""
            for v in values:
                text = f"{v}{'' if kind == 'f32' else kind}, "
                if len(row) + len(text) > 150:
                    rows.append("    " + row.rstrip())
                    row = ""
                row += text
            rows.append("    " + row.rstrip())
            out.append(f"const {here}: [{kind}; {len(values)}] = [\n" + "\n".join(rows) + "\n]")
            print(f"{here:18s} {len(values):4d} {values[:3]} .. {values[-2:]}", file=sys.stderr)
    with open(OUT, "w") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
