"""Executive-grade, zero-dependency HTML + inline SVG dashboard for demo_synthetic/.

Features:
- Large, high-contrast, CEO-readable titles and chart typography.
- Inline SVG charts: Revenue Waterfall, Retention Paradox (with 95% Wilson CI whiskers),
  Payment Health comparison bars, and Monthly Support Tickets spike chart.
- Pure-JS interactive hover tooltips + Executive / Analyst view toggle.
- Zero external CDNs or Python dependencies; works fully offline.
- Unmistakably labeled SYNTHETIC ILLUSTRATIVE DATASET — NOT REAL NEXGILE DATA.
"""

from __future__ import annotations

import html
from typing import Dict, List


def _waterfall_svg(bars: List[Dict[str, object]], total_pp: float) -> str:
    width, height = 820, 320
    pad_l, pad_r, pad_t, pad_b = 64, 28, 38, 72
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b

    short_map = {
        "Legacy annual renewals timing/churn": "Legacy Annual",
        "Legacy monthly base (churn, refunds, failed charges, EU Sep price rise)": "Legacy Monthly",
        "New customer annual plan shift (fewer upfront annual prepayments)": "Annual Shift",
        "New customer monthly volume (+22% sign-ups offset by lower conversion)": "New Monthly",
        "Rounding / unexplained residual": "Residual",
    }

    steps = []
    cum = 0.0
    for b in bars:
        val = float(b["impact_pp"])
        steps.append((
            short_map.get(str(b["cause"]), str(b["cause"])[:18]),
            str(b["cause"]),
            val,
            cum,
            cum + val,
            f"[{b['range_low_pp']:+.2f}, {b['range_high_pp']:+.2f}] pp",
            str(b["evidence"]),
            False,
        ))
        cum += val
    steps.append((
        "TOTAL Q2→Q3",
        "Total Q2-to-Q3 Net Cash Change",
        float(total_pp),
        0.0,
        float(total_pp),
        f"Exact sum = {total_pp:+.2f} pp",
        "Additive total across every verified revenue bridge bar.",
        True,
    ))

    vals = [0.0, float(total_pp)] + [s[3] for s in steps] + [s[4] for s in steps]
    y_min = min(vals) - 1.4
    y_max = max(vals) + 1.4
    if y_max - y_min < 2.0:
        y_min, y_max = -2.0, 2.0

    def y_px(v: float) -> float:
        return pad_t + (y_max - v) / (y_max - y_min) * plot_h

    zero_y = y_px(0.0)
    n = len(steps)
    slot = plot_w / n
    bw = min(92.0, slot * 0.62)

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Revenue Bridge Waterfall">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#0b1220"/>',
    ]

    # Horizontal gridlines every 2 pp
    start_g = int(y_min // 2) * 2
    end_g = int(y_max // 2) * 2 + 2
    for g in range(start_g, end_g + 1, 2):
        if y_min <= g <= y_max:
            gy = y_px(float(g))
            dash = 'stroke-dasharray="5 5" stroke="#475569" stroke-width="1.4"' if g == 0 else 'stroke="#1e293b" stroke-width="1"'
            parts.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{width-pad_r}" y2="{gy:.1f}" {dash}/>')
            parts.append(f'<text x="{pad_l-10}" y="{gy+4:.1f}" text-anchor="end" fill="#94a3b8" font-size="12" font-weight="600">{g:+.0f}</text>')

    for i, (short, full, val, start, end, rng, ev, is_total) in enumerate(steps):
        cx = pad_l + i * slot + slot / 2.0
        x = cx - bw / 2.0
        y1, y2 = y_px(start), y_px(end)
        top = min(y1, y2)
        h = max(4.0, abs(y2 - y1))
        color = "#38bdf8" if is_total else ("#10b981" if val > 0 else ("#64748b" if abs(val) < 1e-6 else "#f43f5e"))
        tip = html.escape(f"{full}: {val:+.2f} pp ({rng}) — {ev}", quote=True)

        parts.append(
            f'<g class="chart-bar" data-tip="{tip}">'
            f'<rect x="{x:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="6" fill="{color}"/>'
        )
        lbl_y = top - 10 if (val >= 0 and not is_total) else top + h + 19
        if is_total:
            lbl_y = (top + h + 19) if val < 0 else (top - 10)
        parts.append(
            f'<text x="{cx:.1f}" y="{lbl_y:.1f}" text-anchor="middle" fill="#f8fafc" font-size="13.5" font-weight="800">{val:+.2f} pp</text>'
        )
        parts.append(
            f'<text x="{cx:.1f}" y="{height-28}" text-anchor="middle" fill="#e2e8f0" font-size="13" font-weight="700">{html.escape(short)}</text>'
        )
        parts.append("</g>")

        if not is_total and i < n - 2:
            nx = pad_l + (i + 1) * slot + slot / 2.0 - bw / 2.0
            parts.append(
                f'<line x1="{x+bw:.1f}" y1="{y2:.1f}" x2="{nx:.1f}" y2="{y2:.1f}" stroke="#64748b" stroke-width="1.2" stroke-dasharray="3 3"/>'
            )

    parts.append(f'<text x="{pad_l}" y="{height-8}" fill="#64748b" font-size="11.5">Units: percentage points (pp) relative to Q2 net cash collected · Hover bars for detail</text>')
    parts.append("</svg>")
    return "\n".join(parts)


def _retention_svg(q2: Dict[str, object], q3: Dict[str, object], q3_inf: Dict[str, object]) -> str:
    width, height = 560, 320
    pad_l, pad_r, pad_t, pad_b = 54, 24, 38, 72
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    items = [
        ("Q2 Core", "Mature", float(q2["retention_rate_pct"]), float(q2["ci_95_low_pct"]), float(q2["ci_95_high_pct"]), "#38bdf8", int(q2["mature_eligible"])),
        ("Q3 Core", "Mature", float(q3["retention_rate_pct"]), float(q3["ci_95_low_pct"]), float(q3["ci_95_high_pct"]), "#10b981", int(q3["mature_eligible"])),
        ("Q3 Inflated", "Auto-Event", float(q3_inf["retention_rate_pct"]), float(q3_inf["ci_95_low_pct"]), float(q3_inf["ci_95_high_pct"]), "#f59e0b", int(q3_inf["mature_eligible"])),
    ]
    y_max = max(75.0, float(q3_inf["ci_95_high_pct"]) + 10.0)
    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Retention Paradox Comparison">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#0b1220"/>',
    ]
    for g in (0, 20, 40, 60, 80):
        if g <= y_max:
            gy = pad_t + (y_max - g) / y_max * plot_h
            parts.append(f'<line x1="{pad_l}" y1="{gy:.1f}" x2="{width-pad_r}" y2="{gy:.1f}" stroke="#1e293b" stroke-width="1"/>')
            parts.append(f'<text x="{pad_l-10}" y="{gy+4:.1f}" text-anchor="end" fill="#94a3b8" font-size="12" font-weight="600">{g}%</text>')

    slot = plot_w / len(items)
    bw = 86.0
    for i, (l1, l2, val, lo, hi, color, n_elig) in enumerate(items):
        cx = pad_l + i * slot + slot / 2.0
        h = val / y_max * plot_h
        top = pad_t + plot_h - h
        y_lo = pad_t + plot_h - (lo / y_max * plot_h)
        y_hi = pad_t + plot_h - (hi / y_max * plot_h)
        tip = html.escape(f"{l1} ({l2}): {val:.2f}% | 95% Wilson CI [{lo:.2f}%, {hi:.2f}%] | n={n_elig} mature workspaces", quote=True)
        parts.append(
            f'<g class="chart-bar" data-tip="{tip}">'
            f'<rect x="{cx-bw/2:.1f}" y="{top:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="7" fill="{color}"/>'
            # 95% Wilson CI whisker
            f'<line x1="{cx:.1f}" y1="{y_hi:.1f}" x2="{cx:.1f}" y2="{y_lo:.1f}" stroke="#f8fafc" stroke-width="2.2"/>'
            f'<line x1="{cx-10:.1f}" y1="{y_hi:.1f}" x2="{cx+10:.1f}" y2="{y_hi:.1f}" stroke="#f8fafc" stroke-width="2.2"/>'
            f'<line x1="{cx-10:.1f}" y1="{y_lo:.1f}" x2="{cx+10:.1f}" y2="{y_lo:.1f}" stroke="#f8fafc" stroke-width="2.2"/>'
            f'<text x="{cx:.1f}" y="{y_hi-10:.1f}" text-anchor="middle" fill="#f8fafc" font-size="15" font-weight="800">{val:.1f}%</text>'
            f'<text x="{cx:.1f}" y="{height-34}" text-anchor="middle" fill="#e2e8f0" font-size="13.5" font-weight="700">{html.escape(l1)}</text>'
            f'<text x="{cx:.1f}" y="{height-16}" text-anchor="middle" fill="#94a3b8" font-size="12">{html.escape(l2)}</text>'
            f'</g>'
        )
    parts.append("</svg>")
    return "\n".join(parts)


def _tickets_svg(tks: Dict[str, object]) -> str:
    months = sorted(tks["monthly_totals"].keys())
    price_map = tks["theme_counts_by_month"].get("price_increase", {})
    bill_map = tks["theme_counts_by_month"].get("billing_payment", {})

    width, height = 560, 260
    pad_l, pad_r, pad_t, pad_b = 50, 22, 34, 52
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_t - pad_b
    max_val = max(int(tks["monthly_totals"][m]) for m in months) + 12

    parts = [
        f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Monthly Support Tickets">',
        f'<rect x="0" y="0" width="{width}" height="{height}" rx="14" fill="#0b1220"/>',
    ]
    slot = plot_w / max(1, len(months))
    bw = min(78.0, slot * 0.56)
    for i, m in enumerate(months):
        tot = int(tks["monthly_totals"][m])
        pr = int(price_map.get(m, 0))
        bl = int(bill_map.get(m, 0))
        other = max(0, tot - pr - bl)
        cx = pad_l + i * slot + slot / 2.0
        x = cx - bw / 2.0
        y_cursor = pad_t + plot_h
        tip = html.escape(f"{m}: {tot} total tickets (Price rise: {pr}, Billing/failed: {bl}, Other: {other})", quote=True)
        parts.append(f'<g class="chart-bar" data-tip="{tip}">')
        for val, color in [(other, "#334155"), (bl, "#f59e0b"), (pr, "#f43f5e")]:
            if val > 0:
                h = val / max_val * plot_h
                y_cursor -= h
                parts.append(f'<rect x="{x:.1f}" y="{y_cursor:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="3" fill="{color}"/>')
        parts.append(f'<text x="{cx:.1f}" y="{y_cursor-8:.1f}" text-anchor="middle" fill="#f8fafc" font-size="14" font-weight="800">{tot}</text>')
        parts.append(f'<text x="{cx:.1f}" y="{height-20}" text-anchor="middle" fill="#e2e8f0" font-size="13" font-weight="700">{html.escape(m)}</text>')
        parts.append("</g>")

    # Legend
    lx = pad_l
    for label, color in [("Price rise", "#f43f5e"), ("Billing/failed", "#f59e0b"), ("Other", "#334155")]:
        parts.append(f'<rect x="{lx}" y="12" width="12" height="12" rx="3" fill="{color}"/>')
        parts.append(f'<text x="{lx+18}" y="22" fill="#cbd5e1" font-size="12" font-weight="600">{label}</text>')
        lx += 118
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

    q2_ret = dash["retention_q2_core_mature"]
    q3_ret = dash["retention_q3_core_mature"]
    q3_inf = dash["retention_q3_with_auto_events"]

    wf_svg = _waterfall_svg(bridge["bars"], float(bridge["total_change_pp"]))
    ret_svg = _retention_svg(q2_ret, q3_ret, q3_inf)
    tk_svg = _tickets_svg(tks)
    did = eu["did_hc1"]
    srm = exp["srm_check"]
    ref_ci = ref["bootstrap_rev_minus_payout_per_ws"]

    q2_ref, q3_ref = float(rev["q2"]["refunds_and_chargebacks"]), float(rev["q3"]["refunds_and_chargebacks"])
    max_ref = max(q2_ref, q3_ref, 1.0)
    q2_fp, q3_fp = float(rev["q2"]["failed_rate_pct"]), float(rev["q3"]["failed_rate_pct"])
    max_fp = max(q2_fp, q3_fp, 1.0)

    table_rows = "\n".join(
        f"<tr><td><strong>{html.escape(str(b['cause']))}</strong></td>"
        f"<td class='num {'neg' if b['impact_pp']<0 else ('pos' if b['impact_pp']>0 else '')}'>{b['impact_pp']:+.2f} pp</td>"
        f"<td class='num analyst-only'>[{b['range_low_pp']:+.2f}, {b['range_high_pp']:+.2f}] pp</td>"
        f"<td><span class='conf'>{html.escape(str(b['confidence']))}</span></td>"
        f"<td class='muted-cell'>{html.escape(str(b['evidence']))}</td></tr>"
        for b in bridge["bars"]
    )

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Nexgile Revenue Investigation — Executive Demo Dashboard</title>
<style>
  :root {{
    --bg: #020617; --card: #0f172a; --card-alt: #111c32; --border: #23304a;
    --text: #e2e8f0; --muted: #94a3b8; --accent: #38bdf8;
    --pos: #10b981; --neg: #f43f5e; --warn: #f59e0b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", sans-serif;
    background: radial-gradient(circle at top right, #0f1d38 0%, var(--bg) 52%);
    color: var(--text); line-height: 1.5;
  }}
  .banner {{
    background: linear-gradient(90deg, #92400e, #b45309, #92400e);
    color: #fef3c7; text-align: center; padding: 12px 18px;
    font-weight: 800; font-size: 14px; letter-spacing: 0.5px;
    border-bottom: 2px solid #f59e0b;
  }}
  .wrap {{ max-width: 1240px; margin: 0 auto; padding: 34px 24px 64px; }}
  .hero {{
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
    gap: 18px; margin-bottom: 28px; padding-bottom: 20px; border-bottom: 1px solid var(--border);
  }}
  h1 {{ margin: 0 0 8px; font-size: 36px; line-height: 1.15; letter-spacing: -0.6px; color: #f8fafc; }}
  .hero-sub {{ color: var(--muted); font-size: 15px; margin: 0; }}
  .toggle {{
    display: inline-flex; background: #0b1220; border: 1px solid var(--border); border-radius: 10px; padding: 4px;
  }}
  .toggle button {{
    border: 0; background: transparent; color: var(--muted); padding: 9px 16px;
    font-size: 14px; font-weight: 700; border-radius: 8px; cursor: pointer;
  }}
  .toggle button.active {{ background: #1e293b; color: #f8fafc; }}
  .section-title {{
    font-size: 22px; font-weight: 800; color: #f8fafc; margin: 30px 0 14px;
    letter-spacing: -0.3px; display: flex; align-items: center; gap: 10px;
  }}
  .section-title::before {{
    content: ""; width: 5px; height: 22px; border-radius: 3px; background: var(--accent); display: inline-block;
  }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; margin-bottom: 26px; }}
  .kpi {{
    background: linear-gradient(160deg, var(--card-alt), var(--card));
    border: 1px solid var(--border); border-radius: 16px; padding: 20px 22px;
    box-shadow: 0 10px 30px rgba(2, 6, 23, 0.35);
  }}
  .kpi .lbl {{ font-size: 13px; font-weight: 700; color: #cbd5e1; text-transform: uppercase; letter-spacing: 0.7px; }}
  .kpi .val {{ font-size: 36px; font-weight: 900; margin: 8px 0 4px; color: #f8fafc; letter-spacing: -0.5px; }}
  .kpi .delta {{ font-size: 14px; font-weight: 700; }}
  .kpi .note {{ font-size: 12.5px; color: var(--muted); margin-top: 4px; }}
  .pos {{ color: var(--pos); }} .neg {{ color: var(--neg); }} .warn {{ color: var(--warn); }}
  .grid2 {{ display: grid; grid-template-columns: 1.42fr 1fr; gap: 20px; margin-bottom: 22px; }}
  .grid2-eq {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 22px; }}
  .cards3 {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 18px; margin-bottom: 22px; }}
  .card {{
    background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 22px 24px;
    box-shadow: 0 10px 26px rgba(2, 6, 23, 0.28);
  }}
  .card h2 {{ margin: 0 0 14px; font-size: 20px; font-weight: 800; color: #f8fafc; letter-spacing: -0.2px; }}
  .card h3 {{ margin: 0 0 8px; font-size: 20px; font-weight: 800; color: #f8fafc; }}
  .big-stat {{ font-size: 28px; font-weight: 900; margin: 6px 0 10px; color: #f8fafc; }}
  .badge {{
    display: inline-block; padding: 5px 12px; border-radius: 999px; font-size: 12.5px; font-weight: 800;
    letter-spacing: 0.4px; margin-bottom: 12px;
  }}
  .b-keep {{ background: rgba(16,185,129,.18); color: #34d399; border: 1px solid rgba(16,185,129,.5); }}
  .b-chg {{ background: rgba(245,158,11,.18); color: #fbbf24; border: 1px solid rgba(245,158,11,.5); }}
  .chip {{
    display: inline-block; background: #1e293b; color: #e2e8f0; border: 1px solid #334155;
    padding: 4px 10px; border-radius: 8px; font-size: 12.5px; font-weight: 600; margin-top: 10px;
  }}
  .health-row {{ margin-bottom: 18px; }}
  .health-head {{ display: flex; justify-content: space-between; font-size: 14px; font-weight: 700; margin-bottom: 6px; }}
  .bar-bg {{ height: 14px; background: #0b1220; border-radius: 999px; overflow: hidden; margin-bottom: 8px; border: 1px solid #1e293b; }}
  .bar-fill {{ height: 100%; border-radius: 999px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; margin-top: 8px; }}
  th, td {{ padding: 12px 12px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ color: #cbd5e1; font-weight: 700; font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; font-weight: 700; }}
  td.muted-cell {{ color: #cbd5e1; }}
  .conf {{ background: #1e293b; padding: 3px 9px; border-radius: 6px; font-size: 12px; font-weight: 700; }}
  .chart-bar {{ cursor: pointer; transition: opacity .15s ease; }}
  .chart-bar:hover {{ opacity: 0.85; }}
  #tooltip {{
    position: fixed; pointer-events: none; z-index: 99; display: none;
    max-width: 360px; background: #020617; color: #f8fafc;
    border: 1px solid #38bdf8; border-radius: 10px; padding: 10px 12px;
    font-size: 13px; box-shadow: 0 12px 30px rgba(0,0,0,.6);
  }}
  body.exec-mode .analyst-only {{ display: none !important; }}
  body:not(.exec-mode) .exec-only {{ display: none !important; }}
  .mode-pill {{
    display: inline-flex; align-items: center; gap: 8px;
    font-size: 12.5px; font-weight: 800; letter-spacing: 0.4px;
    padding: 6px 12px; border-radius: 999px; margin-top: 10px;
  }}
  .mode-analyst {{ background: rgba(56,189,248,.16); color: #7dd3fc; border: 1px solid rgba(56,189,248,.45); }}
  .mode-exec {{ background: rgba(16,185,129,.16); color: #6ee7b7; border: 1px solid rgba(16,185,129,.45); }}
  .ceo-memo {{
    background: linear-gradient(135deg, #064e3b 0%, #0f172a 65%);
    border: 2px solid #10b981; border-radius: 18px; padding: 26px 28px; margin-bottom: 26px;
    box-shadow: 0 14px 36px rgba(16, 185, 129, 0.16);
    animation: fadeIn .22s ease;
  }}
  .ceo-memo h2 {{ margin: 0 0 12px; font-size: 24px; color: #ecfdf5; }}
  .ceo-memo p {{ font-size: 15.5px; color: #e2e8f0; margin: 0 0 14px; max-width: 940px; }}
  .ceo-actions {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; margin-top: 14px; }}
  .ceo-action {{
    background: rgba(2,6,23,.55); border: 1px solid rgba(16,185,129,.35);
    border-radius: 12px; padding: 14px 16px; font-size: 14px;
  }}
  .ceo-action strong {{ display: block; color: #6ee7b7; font-size: 13px; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 4px; }}
  .analyst-only, .exec-only {{ animation: fadeIn .2s ease; }}
  @keyframes fadeIn {{ from {{ opacity: 0; transform: translateY(4px); }} to {{ opacity: 1; transform: translateY(0); }} }}
  .toggle button.active-exec {{ background: #059669; color: #ffffff; }}
  .toggle button.active {{ background: #0284c7; color: #ffffff; }}
  .foot {{
    color: var(--muted); font-size: 13px; margin-top: 30px;
    border-top: 1px solid var(--border); padding-top: 16px;
  }}
  @media (max-width: 960px) {{ .grid2, .grid2-eq {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<div class="banner">SELF-GENERATED SYNTHETIC DATASET (DECISIONS.md D-007) &nbsp;|&nbsp; Computed live by python run_all.py · Not proprietary Nexgile records</div>
<div id="tooltip"></div>

<div class="wrap">
  <header class="hero">
    <div>
      <h1>Q2 → Q3 Revenue Decline Investigation</h1>
      <p class="hero-sub">Executive Diagnostic Dashboard · Generated by <code>python demo_synthetic/run_demo.py</code> · {html.escape(str(results['generated_at']))} · Peak RSS <strong>{results['memory_mb']['process_rss_mb']} MB</strong></p>
      <div class="mode-pill mode-analyst analyst-only">FULL ANALYST MODE — Statistical Proof, CIs &amp; Diagnostics</div>
      <div class="mode-pill mode-exec exec-only">CEO SUMMARY MODE — Plain English Decisions Only</div>
    </div>
    <div class="toggle" role="group" aria-label="View mode">
      <button id="btn-analyst" class="active" onclick="setMode('analyst')">Full View</button>
      <button id="btn-exec" onclick="setMode('exec')">CEO View</button>
    </div>
  </header>

  <section class="ceo-memo exec-only">
    <h2>1-Minute Memo to the CEO (Bottom Line First)</h2>
    <p><strong>Why revenue dipped {rev['net_cash_change_pct']:+.2f}% even though sign-ups rose +{sig['change_pct']:.1f}%:</strong> most of the drop came from new customers choosing cheaper <strong>monthly plans instead of upfront annual plans</strong> after 1 August, combined with higher Q3 churn, failed payments, and refunds. The headline retention jump is inflated by automated onboarding emails — real mature retention slipped slightly from <strong>{float(q2_ret['retention_rate_pct']):.1f}% to {float(q3_ret['retention_rate_pct']):.1f}%</strong>.</p>
    <div class="ceo-actions">
      <div class="ceo-action"><strong>Action 1 · Onboarding</strong>Hold global expansion and re-run a clean 50/50 test before keeping the new flow.</div>
      <div class="ceo-action"><strong>Action 2 · Europe Price</strong>Do <em>not</em> reverse the 15% rise yet — keep it and watch Q4 EU renewals closely.</div>
      <div class="ceo-action"><strong>Action 3 · Referrals</strong>Stop paying flat per sign-up; pay only for retained paid customers and block duplicates.</div>
    </div>
  </section>

  <div class="section-title">Key Performance Headlines</div>
  <div class="kpis">
    <div class="kpi">
      <div class="lbl">Net Cash Collected (Q3)</div>
      <div class="val">${rev['q3']['net_cash_collected']:,.0f}</div>
      <div class="delta neg">{rev['net_cash_change_pct']:+.2f}% vs Q2 (${rev['q2']['net_cash_collected']:,.0f})</div>
      <div class="note">Cash dropped despite more sign-ups</div>
    </div>
    <div class="kpi">
      <div class="lbl">New Sign-Ups (Q3)</div>
      <div class="val">{sig['q3']:,}</div>
      <div class="delta pos">+{sig['change_pct']:.1f}% vs Q2 ({sig['q2']:,})</div>
      <div class="note">Boosted by Aug partner referrals</div>
    </div>
    <div class="kpi">
      <div class="lbl">30-Day Retention Paradox</div>
      <div class="val">{float(q3_ret['retention_rate_pct']):.1f}% <span class="warn" style="font-size:20px;">vs {float(q3_inf['retention_rate_pct']):.1f}%</span></div>
      <div class="delta warn">Real mature core vs inflated dashboard</div>
      <div class="note">{q3_inf['excluded_immature']} immature sign-ups excluded</div>
    </div>
    <div class="kpi">
      <div class="lbl">ARPU Plan Mix vs Rate</div>
      <div class="val">${arpu['total_delta']:+.2f}</div>
      <div class="delta neg">Mix ${arpu['mix_effect']:+.2f} · Rate ${arpu['rate_effect']:+.2f}</div>
      <div class="note">Driven by annual → monthly shift</div>
    </div>
  </div>

  <div class="section-title">Why Revenue Fell & Why Retention Looks Higher</div>
  <div class="grid2">
    <div class="card">
      <h2>Q2 → Q3 Revenue Bridge Waterfall</h2>
      {wf_svg}
    </div>
    <div class="card">
      <h2>Retention Paradox (with 95% Wilson CIs)</h2>
      {ret_svg}
      <p style="font-size:13px;color:#cbd5e1;margin:10px 0 0;">
        Counting post-1 Aug automated <code>auto_onboarding_tip</code> events inflates Q3 retention from <strong>{float(q3_ret['retention_rate_pct']):.1f}%</strong> to <strong>{float(q3_inf['retention_rate_pct']):.1f}%</strong> — explaining how dashboards appear stronger while revenue slips.
      </p>
    </div>
  </div>

  <div class="section-title">Recommendations for the Three Q3 Initiatives</div>
  <div class="cards3">
    <div class="card">
      <span class="badge b-chg">CHANGE / HOLD</span>
      <h3>1. New Onboarding Flow</h3>
      <div class="big-stat neg">SRM Flagged</div>
      <p style="font-size:14px;margin:0 0 8px;" class="analyst-only"><strong>{exp['unique_workspaces']}</strong> deduped workspaces · <strong>{exp['crossover_workspaces']}</strong> crossovers · <code>p = {srm['p_value']:.4g}</code></p>
      <p style="font-size:14.5px;color:#e2e8f0;margin:0;" class="exec-only">The test wasn't balanced cleanly, so we cannot trust the claim that the new flow helped yet.</p>
      <p style="font-size:13.5px;color:#cbd5e1;margin:0;" class="analyst-only">{html.escape(str(exp['outcome_tests']['conversion']['plain_english']))}</p>
      <span class="chip">Watch: Clean 50/50 split & Day-30 paid conversion</span>
    </div>
    <div class="card">
      <span class="badge b-keep">KEEP · MONITOR Q4</span>
      <h3>2. Europe 15% Price Rise</h3>
      <div class="big-stat pos">{did['did_estimate']:+.2f} / inv</div>
      <p style="font-size:14px;margin:0 0 8px;" class="analyst-only">2×2 DiD (HC1) · 95% CI <strong>[{did['ci_low']:+.2f}, {did['ci_high']:+.2f}]</strong></p>
      <p style="font-size:14.5px;color:#e2e8f0;margin:0;" class="exec-only">Customers who stayed paid more per invoice. Wait for full Q4 renewal data before reversing.</p>
      <p style="font-size:13.5px;color:#cbd5e1;margin:0;" class="analyst-only">Revenue per surviving invoice rose significantly post 1 Sep. Reversing now would permanently sacrifice margin without confirming Q4 churn.</p>
      <span class="chip">Watch: EU renewals, refunds & Sep price tickets</span>
    </div>
    <div class="card">
      <span class="badge b-chg">CHANGE · REDESIGN PAYOUT</span>
      <h3>3. Partner Referral Programme</h3>
      <div class="big-stat neg">${ref['net_contribution_after_payout']:,.0f}</div>
      <p style="font-size:14px;margin:0 0 8px;" class="analyst-only">Net margin after deduped payouts · <strong>{ref['duplicate_referred_workspace_rows']}</strong> dup claims (<strong>${ref['duplicate_payout_exposure']:,.0f}</strong>)</p>
      <p style="font-size:14.5px;color:#e2e8f0;margin:0;" class="exec-only">Flat payouts cost more than the revenue brought in. Redesign payouts rather than killing the channel.</p>
      <p style="font-size:13.5px;color:#cbd5e1;margin:0;" class="analyst-only">95% bootstrap CI per workspace: <strong>[${ref_ci['ci_low']:+.2f}, ${ref_ci['ci_high']:+.2f}]</strong>. Shift payout from flat per sign-up to retained paid customer.</p>
      <span class="chip">Watch: 90d LTV net of payout & duplicate blocking</span>
    </div>
  </div>

  <div class="analyst-only">
  <div class="section-title">Payment Health & Customer Support Signals</div>
  <div class="grid2-eq">
    <div class="card">
      <h2>Payment Failures & Refunds (Q2 vs Q3)</h2>
      <div class="health-row">
        <div class="health-head"><span>Failed Payment Rate — Q2</span><span class="pos">{q2_fp:.2f}%</span></div>
        <div class="bar-bg"><div class="bar-fill" style="width:{q2_fp/max_fp*100:.1f}%;background:#38bdf8;"></div></div>
        <div class="health-head"><span>Failed Payment Rate — Q3</span><span class="neg">{q3_fp:.2f}%</span></div>
        <div class="bar-bg"><div class="bar-fill" style="width:{q3_fp/max_fp*100:.1f}%;background:#f43f5e;"></div></div>
      </div>
      <div class="health-row" style="margin-bottom:0;">
        <div class="health-head"><span>Refunds & Chargebacks — Q2</span><span class="pos">${q2_ref:,.2f}</span></div>
        <div class="bar-bg"><div class="bar-fill" style="width:{q2_ref/max_ref*100:.1f}%;background:#38bdf8;"></div></div>
        <div class="health-head"><span>Refunds & Chargebacks — Q3</span><span class="neg">${q3_ref:,.2f}</span></div>
        <div class="bar-bg"><div class="bar-fill" style="width:{q3_ref/max_ref*100:.1f}%;background:#f59e0b;"></div></div>
      </div>
      <p style="font-size:13px;color:#cbd5e1;margin:14px 0 0;">Dashboard SQL scan also caught <code>INNER JOIN</code>, <code>CURRENT_DATE</code> cutoff, and missing refund filters across <strong>{dash['sql_scan']['file_count']}</strong> SQL files.</p>
    </div>
    <div class="card">
      <h2>Support Tickets Spike by Theme</h2>
      {tk_svg}
      <p style="font-size:13px;color:#cbd5e1;margin:10px 0 0;">Total tickets rose from <strong>{tks['monthly_totals'].get('2026-06',0)}</strong> (Jun) to <strong>{tks['monthly_totals'].get('2026-09',0)}</strong> (Sep), led by billing/payment and EU price-rise inquiries.</p>
    </div>
  </div>
  </div>

  <div class="analyst-only">
  <div class="section-title">Exact Revenue Bridge Breakdown</div>
  <div class="card">
    <h2>Additive Table (Total = {bridge['check_sum_pp']:+.2f} pp · Residual = {bridge['unexplained_pp']:+.2f} pp)</h2>
    <table>
      <thead>
        <tr>
          <th>Cause</th>
          <th style="text-align:right">Impact</th>
          <th style="text-align:right" class="analyst-only">Uncertainty Range</th>
          <th>Confidence</th>
          <th>Supporting Evidence</th>
        </tr>
      </thead>
      <tbody>
        {table_rows}
        <tr style="background:#0b1220;">
          <td><strong>TOTAL (Q2 → Q3)</strong></td>
          <td class="num" style="color:#38bdf8;"><strong>{bridge['check_sum_pp']:+.2f} pp</strong></td>
          <td class="num analyst-only">Target {bridge['total_change_pp']:+.2f} pp</td>
          <td><span class="conf">Exact</span></td>
          <td class="muted-cell">Verified additive sum of all bars above.</td>
        </tr>
      </tbody>
    </table>
  </div>
  </div>

  <div class="foot">
    <strong>Transparency notice:</strong> Generated live from our self-generated synthetic SaaS dataset (<code>data/</code>, <code>seed=20261229</code>, per <code>DECISIONS.md</code> Entry <code>D-007</code>).
    Not proprietary Nexgile customer records. Reproduce both this dashboard and the 5-section <code>REPORT.md</code> with <code>python run_all.py</code>. Zero external CDNs or extra Python dependencies used.
  </div>
</div>

<script>
  const tip = document.getElementById('tooltip');
  document.querySelectorAll('.chart-bar').forEach(el => {{
    el.addEventListener('mousemove', e => {{
      tip.textContent = el.getAttribute('data-tip');
      tip.style.display = 'block';
      tip.style.left = Math.min(window.innerWidth - 380, e.clientX + 14) + 'px';
      tip.style.top = (e.clientY + 14) + 'px';
    }});
    el.addEventListener('mouseleave', () => tip.style.display = 'none');
  }});
  function setMode(mode) {{
    const isExec = mode === 'exec';
    document.body.classList.toggle('exec-mode', isExec);
    const btnExec = document.getElementById('btn-exec');
    const btnAn = document.getElementById('btn-analyst');
    btnExec.classList.toggle('active-exec', isExec);
    btnAn.classList.toggle('active', !isExec);
  }}
</script>
</body>
</html>
"""
