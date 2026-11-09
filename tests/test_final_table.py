from scripts.final_table_b1 import fmt_cell, fmt_gain, best_idx, parse_table1

ROW = ("| Large model (Qwen 397B) | Plan openly in chat | 48 / 387 | 0.985 [0.97,0.99] | 0.989 [0.98,1.00] "
       "| 0.979 [0.95,0.99] | 0.814 [0.74,0.89] | +0.004 [-0.001,+0.009] |")


def test_fmt_cell_two_decimals_with_spaced_ci():
    assert fmt_cell("0.985 [0.97,0.99]") == "0.99 [0.97, 0.99]"  # point rounds to 2 dp
    assert fmt_cell("0.886 [0.82,0.94]") == "0.89 [0.82, 0.94]"


def test_fmt_gain_keeps_sign():
    assert fmt_gain("+0.081 [+0.034,+0.139]") == "+0.08 [+0.03, +0.14]"
    assert fmt_gain("+0.001 [-0.002,+0.004]") == "+0.00 [-0.00, +0.00]"


def test_best_uses_unrounded_point_and_skips_nothing():
    assert best_idx(["0.985 [0,1]", "0.989 [0,1]", "0.979 [0,1]", "0.814 [0,1]"]) == 1


def test_parse_table1_drops_all_modes_rows_and_maps_styles():
    rows = parse_table1("| h |\n|---|\n" + ROW + "\n| Large model (Qwen 397B) | All modes | 144 / 387 | 0.986 [0.98,0.99] | 0.988 [0.98,0.99] | 0.986 [0.98,0.99] | 0.724 [0.67,0.77] | +0.002 [-0.001,+0.006] |\n")
    assert len(rows) == 1 and rows[0]["style"] == "Open chat" and rows[0]["n"] == "48 / 387"
