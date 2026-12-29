"""Zero-dependency HTML + inline SVG executive dashboard for demo_synthetic/.

Emits a single self-contained file `demo_synthetic/dashboard.html` that opens
straight in Chrome/Edge offline, unmistakably labeled SYNTHETIC DATA ONLY.
"""

from __future__ import annotations

import html
from typing import Dict, List


def _waterfall_svg(bars: List[Dict[str, object]], total_pp: float) -> str:
    width, height = 760, 260
    pad_l, pad_r, pad_t, pad_b = 58, 28, 30, 62
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    # Compute running cumulative waterfall positions
    steps = []
    cum = 0.0
    for b in bars:
        val = float(b["impact_pp"])
        steps.append((str(b["cause"]), val, cum, cum + val, False))
        cum += val
    steps.append(("TOTAL Q2->Q3", float(total_pp), 0.0, float(total_pp), True))

    vals = [0.0, float(total_pp)] + [s[2] for s in steps] + [s[3] for s in steps]
    y_min = min(vals) - 1.2
    y_max = max(vals) + 1.2
    if y_max - y_min < 2.0:
        y_min, y_max = -2.0, 2.0

    def y_px(v: float) -> float:
        return pad_t + (y_max - v) / (y_max - y_min) * plot_h

    zero_y = y_px(0.0)
    n = len(steps)
    slot = plot_w / n
    bw = min(78.0, slot * 0.62)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Revenue Bridge Waterfall">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="#0f172a"/>',
        f'<line x1="{pad_l}" y1="{zero_y:.1f}" x2="{width-pad_r}" y2="{zero_y:.1f}" stroke="#475569" stroke-width="1.2" stroke-dasharray="4 4"/>',
        f'<text x="{pad_l-8}" y="{zero_y+4:.1f}" text-anchor="end" fill="#94a3b8" font-size="11">0.0</text>',
    ]

    for i, (label, val, start, end, is_total) in enumerate(steps):
        cx = pad_l + i * slot + slot / 2.0
        x = cx - bw / 2.0
        y1, y2 = y_px(start), y_px(end)
        top = min(y1, y2)
        h = max(3.0, abs(y2 - y1))
        color = "#38bdf8" if is_total else ("#10b981" if val > 0 else "#f43f5e")
        parts.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="5" fill="{color}"/>')

        lbl_y = top - 7 if (val >= 0 and not is_total) else top + h + 14
        if is_total and val < 0:
            lbl_y = top + h + 14
        parts.append(
            f'<text x="{cx:.1f}" y="{lbl_y:.1f}" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700">{val:+.2f} pp</text>'
        )

        short = (
            "TOTAL" if is_total else
            label.replace("Legacy annual renewals timing/churn", "Legacy Annual")
                 .replace("Legacy monthly base (churn, refunds, failed charges, EU Sep price rise)", "Legacy Monthly")
                 .replace("New customer annual plan shift (fewer upfront annual prepayments)", "New Annual Shift")
                 .replace("New customer monthly volume (+22% sign-ups offset by lower conversion)", "New Monthly Vol")
                 .replace("Rounding / unexplained residual", "Residual")
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{height-26}" text-anchor="middle" fill="#cbd5e1" font-size="11">{html.escape(short)}</text>'
        )
        if not is_total and i < n - 2:
            nx = pad_l + (i + 1) * slot + slot / 2.0 - bw / 2.0
            parts.append(
                f'<line x1="{x+bw:.1f}" y1="{y2:.1f}" x2="{nx:.1f}" y2="{y2:.1f}" stroke="#64748b" stroke-width="1" stroke-dasharray="2 2"/>'
            )

    parts.append("</svg>")
    return "\n".join(parts)


def _retention_svg(q2_core: float, q3_core: float, q3_inflated: float) -> str:
    width, height = 520, 220
    pad_l, pad_r, pad_t, pad_b = 46, 20, 26, 48
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    items = [
        ("Q2 Core\n(Mature)", q2_core, "#38bdf8"),
        ("Q3 Core\n(Mature)", q3_core, "#10b981"),
        ("Q3 Inflated\n(w/ Auto-Event)", q3_inflated, "#f59e0b"),
    ]
    y_max = max(80.0, q3_inflated + 10.0)
    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Retention Paradox Comparison">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="12" fill="#0f172a"/>',
    ]
    for g in (0, 25, 50, 75):
        gy = pad_t + (y_max - g) / y_max * plot_h
        parts.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{width-pad_r}" y2="{gy:.1f}" stroke="#1e293b" stroke-width="1"/>')
        parts.append(f'<text x="{pad_l-8}" y="{gy+4:.1f}" text-anchor="end" fill="#64748b" font-size="10">{g}%</text>')

    slot = plot_w / len(items)
    bw = 74.0
    for i, (label, val, color) in enumerate(items):
        cx = pad_l + i * slot + slot / 2.0
        h = val / y_max * plot_h
        top = pad_t + plot_h - h
        parts.append(f'<rect x="{cx-bw/2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="6" fill="{color}"/>')
        parts.append(f'<text x="{cx:.1f}" y="{top-8:.1f}" text-anchor="middle" fill="#f8fafc" font-size="13" font-weight="700">{val:.1f}%</text>')
        for li, ln in enumerate(label.split("\n")):
            parts.append(f'<text x="{cx:.1f}" y="{height-26+li*14}" text-anchor="middle" fill="#cbd5e1" font-size="11">{html.escape(ln)}</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def render_dashboard_html(results: Dict[str, object]) -> str:
    rev = results["revenue"]
    bridge = results["bridge"]
    sig = results["signups"]
    exp = results["initiatives"]["onboarding_experiment"]
    eu = results["initiatives"]["europe_price_increase_did"]
    ref = results["initiatives"]["referral_programme"]
    dash = results["dashboards"]
    tks = results["support_tickets"]
    arpu = results["arpu_mix_rate_by_plan"]

    q2_ret = float(dash["retention_q2_core_mature"]["retention_rate_pct"])
    q3_ret = float(dash["retention_q3_core_mature"]["retention_rate_pct"])
    q3_inf = float(dash["retention_q3_with_auto_events"]["retention_rate_pct"])

    wf_svg = _waterfall_svg(bridge["bars"], float(bridge["total_change_pp"]))
    ret_svg = _retention_svg(q2_ret, q3_ret, q3_inf)
    did = eu["did_hc1"]
    srm = exp["srm_check"]
    ref_ci = ref["bootstrap_rev_minus_payout_per_ws"]

    table_rows = "\n".join(
        f"<tr><td>{html.escape(str(b['cause']))}</td>"
        f"<td class='num {'neg' if b['impact_pp']<0 else 'pos'}'>{b['impact_pp']:+.2f} pp</td>"
        f"<td class='num'>[{b['range_low_pp']:+.2f}, {b['range_high_pp']:+.2f}]</td>"
        f"<td>{html.escape(str(b['confidence']))}</td>"
        f"<td>{html.escape(str(b['evidence']))}</td></tr>"
        for b in bridge["bars"]
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Nexgile Revenue Investigation — Synthetic Demo Dashboard</title>
<style>
  :root {{
    --bg: #020617; --card: #0f172a; --border: #1e293b;
    --text: #e2e8f0; --muted: #94a3b8; --accent: #38bdf8;
    --pos: #10b981; --neg: #f43f5e; --warn: #f59e0b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: var(--bg); color: var(--text); line-height: 1.5;
  }}
  .banner {{
    background: #78350f; color: #fef3c7; text-align: center; padding: 10px 16px;
    font-weight: 700; font-size: 13px; letter-spacing: 0.4px; border-bottom: 1px solid #f59e0b;
  }}
  .wrap {{ max-width: 1120px; margin: 0 auto; padding: 28px 20px 56px; }}
  h1 {{ margin: 0 0 6px; font-size: 28px; color: #f8fafc; }}
  .sub {{ color: var(--muted); font-size: 14px; margin-bottom: 22px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin-bottom: 22px; }}
  .kpi {{
    background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 16px 18px;
  }}
  .kpi .lbl {{ font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.6px; }}
  .kpi .val {{ font-size: 26px; font-weight: 800; margin: 6px 0 2px; color: #f8fafc; }}
  .kpi .delta {{ font-size: 12px; font-weight: 600; }}
  .pos {{ color: var(--pos); }} .neg {{ color: var(--neg); }} .warn {{ color: var(--warn); }}
  .grid2 {{ display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; margin-bottom: 22px; }}
  .cards3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 16px; margin-bottom: 22px; }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: 18px 20px;
  }}
  .card h2 {{ margin: 0 0 10px; font-size: 16px; color: #f8fafc; }}
  .badge {{
    display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 11px; font-weight: 700;
    margin-bottom: 10px;
  }}
  .b-keep {{ background: rgba(16,185,129,.18); color: #34d399; border: 1px solid rgba(16,185,129,.4); }}
  .b-chg {{ background: rgba(245,158,11,.18); color: #fbbf24; border: 1px solid rgba(245,158,11,.4); }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; margin-top: 8px; }}
  th, td {{ padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ color: var(--muted); font-weight: 600; font-size: 12px; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .foot {{ color: var(--muted); font-size: 12px; margin-top: 26px; border-top: 1px solid var(--border); padding-top: 14px; }}
  @media (max-width: 860px) {{ .grid2 {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<div class="banner">SYNTHETIC ILLUSTRATIVE DATASET — NOT REAL NEXGILE COMPANY DATA &nbsp;|&nbsp; Official REPORT.md remains honestly BLOCKED until starter files arrive</div>
<div class="wrap">
  <h1>Q2 → Q3 Revenue Decline Investigation (Pipeline Demo)</h1>
  <div class="sub">Generated live by <code>python demo_synthetic/run_demo.py</code> · {html.escape(str(results['generated_at']))} · Peak RSS: <strong>{results['memory_mb']['process_rss_mb']} MB</strong> (4 GB RAM-safe)</div>

  <div class="kpis">
    <div class="kpi">
      <div class="lbl">Net Cash Collected</div>
      <div class="val">${rev['q3']['net_cash_collected']:,.0f}</div>
      <div class="delta neg">{rev['net_cash_change_pct']:+.2f}% vs Q2 (${rev['q2']['net_cash_collected']:,.0f})</div>
    </div>
    <div class="kpi">
      <div class="lbl">Sign-Ups (Q2 → Q3)</div>
      <div class="val">{sig['q3']:,}</div>
      <div class="delta pos">+{sig['change_pct']:.1f}% vs Q2 ({sig['q2']:,})</div>
    </div>
    <div class="kpi">
      <div class="lbl">30d Retention Paradox</div>
      <div class="val">{q3_ret:.1f}% <span style="font-size:14px;color:#f59e0b">(vs {q3_inf:.1f}%)</span></div>
      <div class="delta warn">Real mature core vs auto-event inflated</div>
    </div>
    <div class="kpi">
      <div class="lbl">Failed Payments Rate</div>
      <div class="val">{rev['q3']['failed_rate_pct']:.2f}%</div>
      <div class="delta neg">Up from {rev['q2']['failed_rate_pct']:.2f}% in Q2</div>
    </div>
  </div>

  <div class="grid2">
    <div class="card">
      <h2>Q2 → Q3 Revenue Bridge (Exact Additive Waterfall)</h2>
      {wf_svg}
    </div>
    <div class="card">
      <h2>Dashboard Retention Paradox Check</h2>
      {ret_svg}
      <div style="font-size:12px;color:#94a3b8;margin-top:8px;">
        Mature cohort check excluded <strong>{dash['retention_q3_with_auto_events']['excluded_immature']}</strong> immature late-Q3 sign-ups.
        ARPU Mix vs Rate: <strong>${arpu['total_delta']:+.2f}</strong> = Rate <strong>${arpu['rate_effect']:+.2f}</strong> + Mix <strong>${arpu['mix_effect']:+.2f}</strong>.
      </div>
    </div>
  </div>

  <div class="cards3">
    <div class="card">
      <span class="badge b-chg">CHANGE / HOLD</span>
      <h2>1. New Onboarding Flow (1 Aug)</h2>
      <p style="font-size:13px;margin:0 0 8px;">Deduped <strong>{exp['unique_workspaces']}</strong> workspaces ({exp['crossover_workspaces']} crossover). SRM check: <code>chi2={srm['chi2_stat']:.2f}, p={srm['p_value']:.4g}</code>.</p>
      <p style="font-size:12px;color:#94a3b8;margin:0;">{html.escape(str(exp['outcome_tests']['conversion']['plain_english']))}</p>
    </div>
    <div class="card">
      <span class="badge b-keep">KEEP · MONITOR Q4</span>
      <h2>2. Europe 15% Price Increase (1 Sep)</h2>
      <p style="font-size:13px;margin:0 0 8px;">2×2 DiD (HC1): <strong>{did['did_estimate']:+.2f}</strong> (95% CI [{did['ci_low']:+.2f}, {did['ci_high']:+.2f}]).</p>
      <p style="font-size:12px;color:#94a3b8;margin:0;">Price lifted revenue per surviving invoice. Watch EU Sep support tickets (<code>{tks['theme_counts_by_month']['price_increase']}</code>) before any rollback.</p>
    </div>
    <div class="card">
      <span class="badge b-chg">CHANGE · REDESIGN PAYOUT</span>
      <h2>3. Partner Referral Programme (1 Aug)</h2>
      <p style="font-size:13px;margin:0 0 8px;">Net contribution: <strong class="neg">${ref['net_contribution_after_payout']:,.2f}</strong> (95% bootstrap CI [${ref_ci['ci_low']:+.2f}, ${ref_ci['ci_high']:+.2f}]/ws).</p>
      <p style="font-size:12px;color:#94a3b8;margin:0;">Caught <strong>{ref['duplicate_referred_workspace_rows']}</strong> duplicate referral claim(s) = <strong>${ref['duplicate_payout_exposure']:,.2f}</strong> excess payout exposure.</p>
    </div>
  </div>

  <div class="card">
    <h2>Detailed Revenue Bridge Table (Check Sum = {bridge['check_sum_pp']:+.2f} pp)</h2>
    <table>
      <thead><tr><th>Cause</th><th style="text-align:right">Impact</th><th style="text-align:right">Uncertainty Range</th><th>Confidence</th><th>Evidence</th></tr></thead>
      <tbody>
        {table_rows}
        <tr><td><strong>TOTAL (Q2 → Q3)</strong></td><td class="num"><strong>{bridge['check_sum_pp']:+.2f} pp</strong></td><td class="num">Target {bridge['total_change_pp']:+.2f} pp</td><td>—</td><td>Exact additivity verified (residual {bridge['unexplained_pp']:+.2f} pp)</td></tr>
      </tbody>
    </table>
  </div>

  <div class="foot">
    <strong>Transparency notice:</strong> This visual dashboard was generated strictly from synthetic CSVs inside <code>demo_synthetic/sample_data/</code> to demonstrate the live end-to-end capabilities of <code>analysis/</code>.
    For the official Nexgile assessment submission, drop the real starter dataset into the repository root and run <code>python run_all.py</code>. Zero external CDN assets or new Python dependencies used.
  </div>
</div>
</body>
</html>
"""
