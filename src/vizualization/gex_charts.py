import numpy as np
import plotly.graph_objects as go
from copy import deepcopy


def process_metrics(total_gex_per_asset: dict, mode: str = "total") -> dict:
    """
    Calculate GEX key levels and build an interactive Plotly chart per asset.

    Args:
        total_gex_per_asset: {asset: {strike: {call, put, total}, last_price, flip}}
        mode: "total" (net GEX per strike) or "split" (calls and puts separately)

    Returns:
        gex_metrics dict enriched with call_wall_strike, put_wall_strike, flip_point,
        top_calls, top_puts, and chart_json (Plotly figure as JSON string).
    """
    gex_metrics = deepcopy(total_gex_per_asset)

    for asset, gex_data in total_gex_per_asset.items():
        name_parts = asset.split("_")
        date_part = name_parts[-1]
        asset_title = f"{name_parts[1].upper()} {name_parts[2].upper()} {date_part}"

        last_price = gex_data.pop("last_price")
        flip_point = gex_data.pop("flip")

        strikes = sorted([float(k) for k in gex_data.keys()])
        if mode == "total":
            values = [gex_data[str(k)]["total"] for k in strikes]
        else:
            calls = [gex_data[str(k)]["call"] for k in strikes]
            puts = [gex_data[str(k)]["put"] for k in strikes]

        bar_width = min(np.diff(strikes)) * 0.6 if len(strikes) > 1 else 1

        # Window ±15% of spot price — consistent across all tickers regardless of strike spacing
        lo = last_price * 0.85
        hi = last_price * 1.15
        focus_idx = [i for i, s in enumerate(strikes) if lo <= s <= hi]
        if len(focus_idx) < 2:  # fallback for very illiquid tickers
            focus_idx = list(range(len(strikes)))
        strikes_focus = [strikes[i] for i in focus_idx]

        if mode == "total":
            values_focus = [values[i] for i in focus_idx]
        else:
            calls_focus = [calls[i] for i in focus_idx]
            puts_focus = [puts[i] for i in focus_idx]
            values_focus = [c + p for c, p in zip(calls_focus, puts_focus)]

        # --- Key level metrics (always computed, regardless of visualization mode) ---
        # GEX-weighted centroid of the top-5 positive strikes — more stable than single peak
        pos_pairs = sorted([(s, v) for s, v in zip(strikes_focus, values_focus) if v > 0],
                           key=lambda x: x[1], reverse=True)[:5]
        if pos_pairs:
            total_w = sum(v for _, v in pos_pairs)
            call_wall_strike = sum(s * v for s, v in pos_pairs) / total_w
        elif values_focus:
            call_wall_strike = strikes_focus[values_focus.index(max(values_focus))]
        else:
            call_wall_strike = None

        # GEX-weighted centroid of the top-5 most-negative strikes
        neg_pairs = sorted([(s, v) for s, v in zip(strikes_focus, values_focus) if v < 0],
                           key=lambda x: x[1])[:5]
        if neg_pairs:
            total_w = sum(abs(v) for _, v in neg_pairs)
            put_wall_strike = sum(s * abs(v) for s, v in neg_pairs) / total_w
        elif values_focus:
            put_wall_strike = strikes_focus[values_focus.index(min(values_focus))]
        else:
            put_wall_strike = None

        gex_metrics[asset]["call_wall_strike"] = call_wall_strike
        gex_metrics[asset]["put_wall_strike"] = put_wall_strike

        if flip_point:
            flip_point = float(flip_point)
            gex_metrics[asset]["flip_point"] = flip_point

        # Top calls: 4 largest positive strikes, skip index 0 (= call wall itself)
        pos_data = [(s, v) for s, v in zip(strikes_focus, values_focus) if v >= 0]
        top_calls_str = ""
        top_calls_set: set = set()
        call_wall_rounded = round(call_wall_strike / 5) * 5 if call_wall_strike is not None else None
        if pos_data:
            pos_s, pos_v = zip(*pos_data)
            pos_s, pos_v = list(pos_s), list(pos_v)
            top_pos_idx = sorted(np.argsort(pos_v)[-4:].tolist(), key=lambda i: pos_v[i], reverse=True)
            top_calls_raw = [round(pos_s[i] / 5) * 5 for i in top_pos_idx]
            top_calls_set = set(top_calls_raw[1:])
            top_calls_str = ", ".join(str(s) for s in top_calls_raw[1:])
        gex_metrics[asset]["top_calls"] = top_calls_str

        # Top puts: 4 most-negative strikes, skip index 0 (= put wall itself)
        neg_data = [(s, v) for s, v in zip(strikes_focus, values_focus) if v < 0]
        top_puts_str = ""
        top_puts_set: set = set()
        put_wall_rounded = round(put_wall_strike / 5) * 5 if put_wall_strike is not None else None
        if neg_data:
            neg_s, neg_v = zip(*neg_data)
            neg_s, neg_v = list(neg_s), list(neg_v)
            top_neg_idx = sorted(np.argsort(neg_v)[:4].tolist(), key=lambda i: neg_v[i])
            top_puts_raw = [round(neg_s[i] / 5) * 5 for i in top_neg_idx]
            top_puts_set = set(top_puts_raw[1:])
            top_puts_str = ", ".join(str(s) for s in top_puts_raw[1:])
        gex_metrics[asset]["top_puts"] = top_puts_str

        # --- Build Plotly figure ---
        fig = go.Figure()
        y_max = max(abs(v) for v in values_focus) * 1.2 if values_focus else 1

        if mode == "total":
            pos_strikes_f = [s for s, v in zip(strikes_focus, values_focus) if v >= 0]
            pos_values_f = [v for v in values_focus if v >= 0]
            neg_strikes_f = [s for s, v in zip(strikes_focus, values_focus) if v < 0]
            neg_values_f = [v for v in values_focus if v < 0]

            # Colour each bar: call wall (darkest) → top call → regular
            pos_colors = []
            for s in pos_strikes_f:
                r = round(s / 5) * 5
                if r == call_wall_rounded:
                    pos_colors.append("#1a237e")
                elif r in top_calls_set:
                    pos_colors.append("#1565c0")
                else:
                    pos_colors.append("#4169E1")

            neg_colors = []
            for s in neg_strikes_f:
                r = round(s / 5) * 5
                if r == put_wall_rounded:
                    neg_colors.append("#7b0000")
                elif r in top_puts_set:
                    neg_colors.append("#b71c1c")
                else:
                    neg_colors.append("#CD5C5C")

            fig.add_trace(go.Bar(
                x=pos_strikes_f, y=pos_values_f,
                name="Positive GEX",
                marker=dict(color=pos_colors, line=dict(width=0)),
                width=bar_width,
                hovertemplate="Strike: %{x:.0f}<br>GEX: %{y:,.0f}<extra>Calls</extra>",
            ))
            fig.add_trace(go.Bar(
                x=neg_strikes_f, y=neg_values_f,
                name="Negative GEX",
                marker=dict(color=neg_colors, line=dict(width=0)),
                width=bar_width,
                hovertemplate="Strike: %{x:.0f}<br>GEX: %{y:,.0f}<extra>Puts</extra>",
            ))

        else:  # split mode
            fig.add_trace(go.Bar(
                x=strikes_focus, y=calls_focus,
                name="Calls Exposure",
                marker_color="#4169E1",
                width=bar_width,
                hovertemplate="Strike: %{x:.0f}<br>GEX: %{y:,.0f}<extra>Calls</extra>",
            ))
            fig.add_trace(go.Bar(
                x=strikes_focus, y=puts_focus,
                name="Puts Exposure",
                marker_color="#CD5C5C",
                width=bar_width,
                hovertemplate="Strike: %{x:.0f}<br>GEX: %{y:,.0f}<extra>Puts</extra>",
            ))

        # --- Vertical level lines and labels ---
        shapes = []
        annotations = []

        if mode == "total":
            shapes += [
                dict(type="line", x0=call_wall_strike, x1=call_wall_strike,
                     y0=-y_max, y1=y_max,
                     line=dict(color="#90CAF9", width=1.5, dash="dash")),
                dict(type="line", x0=put_wall_strike, x1=put_wall_strike,
                     y0=-y_max, y1=y_max,
                     line=dict(color="#F48FB1", width=1.5, dash="dash")),
            ]
            annotations += [
                dict(x=call_wall_strike, y=y_max,
                     text=f"<b>Call Wall</b><br>{call_wall_strike:.0f}",
                     showarrow=False, font=dict(color="#90CAF9", size=11),
                     xanchor="left", yanchor="top",
                     bgcolor="rgba(13,17,23,0.75)", borderpad=4),
                dict(x=put_wall_strike, y=-y_max,
                     text=f"<b>Put Wall</b><br>{put_wall_strike:.0f}",
                     showarrow=False, font=dict(color="#F48FB1", size=11),
                     xanchor="left", yanchor="bottom",
                     bgcolor="rgba(13,17,23,0.75)", borderpad=4),
            ]

        shapes.append(dict(
            type="line", x0=last_price, x1=last_price, y0=-y_max, y1=y_max,
            line=dict(color="#66BB6A", width=2, dash="dash"),
        ))
        annotations.append(dict(
            x=last_price, y=y_max,
            text=f"<b>Last Price</b><br>{last_price:.2f}",
            showarrow=False, font=dict(color="#66BB6A", size=11),
            xanchor="right", yanchor="top",
            bgcolor="rgba(13,17,23,0.75)", borderpad=4,
        ))

        if flip_point:
            shapes.append(dict(
                type="line", x0=flip_point, x1=flip_point, y0=-y_max, y1=y_max,
                line=dict(color="#FFD600", width=2, dash="dash"),
            ))
            annotations.append(dict(
                x=flip_point, y=-y_max,
                text=f"<b>Gamma Flip</b><br>{flip_point:.0f}",
                showarrow=False, font=dict(color="#FFD600", size=11),
                xanchor="left", yanchor="bottom",
                bgcolor="rgba(13,17,23,0.75)", borderpad=4,
            ))

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="#0d1117",
            plot_bgcolor="#0d1117",
            title=dict(
                text=f"Gamma Exposure — {asset_title}",
                font=dict(size=18, color="white"),
                x=0.5,
            ),
            xaxis=dict(
                title="Strike Price",
                range=[strikes_focus[0] - bar_width, strikes_focus[-1] + bar_width],
                showgrid=True, gridcolor="#1e2530", gridwidth=1,
                tickfont=dict(color="#9e9e9e"),
                title_font=dict(color="#9e9e9e"),
            ),
            yaxis=dict(
                title="Gamma Exposure",
                range=[-y_max, y_max],
                showgrid=True, gridcolor="#1e2530", gridwidth=1,
                zeroline=True, zerolinecolor="#555555", zerolinewidth=1,
                tickfont=dict(color="#9e9e9e"),
                title_font=dict(color="#9e9e9e"),
            ),
            barmode="relative",
            bargap=0.05,
            showlegend=True,
            legend=dict(
                orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
                font=dict(color="#9e9e9e"),
            ),
            hovermode="x",
            shapes=shapes,
            annotations=annotations,
            margin=dict(l=60, r=40, t=80, b=60),
            height=520,
        )

        gex_metrics[asset]["chart_json"] = fig.to_json()

    return gex_metrics
