import sys
import json
import shutil
import unicodedata
from typing import Dict, Any, Tuple

# Configuration Constants (Visual Layout Thresholds)
EXTRA_WIDE_SCREEN_MIN = 140
WIDE_SCREEN_MIN = 110
MEDIUM_SCREEN_MIN = 85
COMPACT_SCREEN_MIN = 70

# ANSI Escape Sequences for Color styling
COLOR_RESET = "\033[0m"
COLOR_GREEN = "32"
COLOR_YELLOW = "1;33"
COLOR_RED = "1;31"
COLOR_CYAN = "36"

def color_text(text: str, color_code: str) -> str:
    return f"\033[{color_code}m{text}{COLOR_RESET}"

def get_color_by_percentage(pct: float, invert: bool = False) -> str:
    # Standard: low is green, high is red (for context usage)
    # Invert: low is red, high is green (for remaining quota)
    val = 100.0 - pct if invert else pct
    if val >= 90.0:
        return COLOR_RED
    elif val >= 70.0:
        return COLOR_YELLOW
    return COLOR_GREEN

def get_visible_width(text: str) -> int:
    """Calculate the visible display width in terminal columns, accounting for CJK characters."""
    width = 0
    for ch in text:
        if unicodedata.east_asian_width(ch) in ("F", "W"):
            width += 2
        else:
            width += 1
    return width

def format_tokens(tokens: int, compact: bool) -> str:
    if tokens >= 1_000_000:
        return f"{tokens / 1_000_000:.1f}M" if not compact else f"{int(round(tokens / 1_000_000))}M"
    elif tokens >= 1_000:
        return f"{tokens / 1_000:.1f}k" if not compact else f"{int(round(tokens / 1_000))}k"
    return str(tokens)

def format_cost(total_usd: Any) -> str:
    """Format running session cost into a human-readable USD string.
    Examples:
        0.0034 -> "$0.0034"
        0.045  -> "$0.045"
        1.25   -> "$1.25"
        0.0    -> "$0.00"
    """
    if total_usd is None:
        return ""
    if not isinstance(total_usd, (int, float)):
        try:
            total_usd = float(total_usd)
        except (ValueError, TypeError):
            return ""

    if total_usd <= 0:
        return "$0.00"
    elif total_usd >= 1.0:
        return f"${total_usd:.2f}"
    elif total_usd >= 0.01:
        return f"${total_usd:.3f}"
    elif total_usd >= 0.0001:
        return f"${total_usd:.4f}"
    else:
        return f"${total_usd:.4f}"

def build_bar(pct: float, width: int, color_invert: bool = False) -> Tuple[str, str]:
    filled_count = int(round(pct * width / 100.0))
    filled_count = max(0, min(width, filled_count))
    bar_chars = "■" * filled_count + "□" * (width - filled_count)
    color = get_color_by_percentage(pct, invert=color_invert)
    return color_text(bar_chars, color), bar_chars

def get_layout_rules(cols: int) -> Dict[str, Any]:
    if cols >= EXTRA_WIDE_SCREEN_MIN:
        return {
            "tier": "extra_wide",
            "bar_width": 8,
            "ctx_label": "Context",
            "q_label": "5h Quota",
            "wk_label": "Wk Quota",
            "show_quota": True,
            "show_wk": True,
            "show_cost": True,
            "show_tkn_suffix": True,
            "show_tkn_counts": True,
            "decimal_places": 1,
            "compact_padding": False,
            "sep": "  │  ",
        }
    elif cols >= WIDE_SCREEN_MIN:
        return {
            "tier": "wide",
            "bar_width": 5,
            "ctx_label": "Context",
            "q_label": "5h",
            "wk_label": "Wk",
            "show_quota": True,
            "show_wk": True,
            "show_cost": True,
            "show_tkn_suffix": False,
            "show_tkn_counts": True,
            "decimal_places": 1,
            "compact_padding": False,
            "sep": " │ ",
        }
    elif cols >= MEDIUM_SCREEN_MIN:
        return {
            "tier": "medium",
            "bar_width": 4,
            "ctx_label": "Ctx",
            "q_label": "5h",
            "wk_label": "Wk",
            "show_quota": True,
            "show_wk": True,
            "show_cost": True,
            "show_tkn_suffix": False,
            "show_tkn_counts": False,
            "decimal_places": 0,
            "compact_padding": True,
            "sep": " │ ",
        }
    elif cols >= COMPACT_SCREEN_MIN:
        return {
            "tier": "compact",
            "bar_width": 3,
            "ctx_label": "C",
            "q_label": "5h",
            "wk_label": "Wk",
            "show_quota": True,
            "show_wk": False,
            "show_cost": True,
            "show_tkn_suffix": False,
            "show_tkn_counts": False,
            "decimal_places": 0,
            "compact_padding": True,
            "sep": " │ ",
        }
    else:
        return {
            "tier": "micro",
            "bar_width": 3,
            "ctx_label": "C",
            "q_label": "5h",
            "wk_label": "Wk",
            "show_quota": True,
            "show_wk": False,
            "show_cost": False,
            "show_tkn_suffix": False,
            "show_tkn_counts": False,
            "decimal_places": 0,
            "compact_padding": True,
            "sep": " │ ",
        }

def main():
    # 1. Force UTF-8 I/O for Windows terminal compatibility
    if sys.stdin and hasattr(sys.stdin, "reconfigure"):
        try:
            sys.stdin.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

    try:
        # Parse state sent by agy CLI via stdin
        input_data = sys.stdin.read()
        if not input_data:
            return
        
        try:
            state = json.loads(input_data)
        except Exception:
            print("? for shortcuts  │  Gemini", flush=True)
            return

        if not isinstance(state, dict):
            print("? for shortcuts  │  Gemini", flush=True)
            return

        # 2. Get terminal size directly from state payload or fallback
        cols = state.get("terminal_width")
        if cols is None or not isinstance(cols, int) or cols <= 0:
            cols = shutil.get_terminal_size((80, 24)).columns

        # 3. Retrieve layout configuration rules based on width
        rules = get_layout_rules(cols)
        bar_width = rules["bar_width"]
        ctx_label = rules["ctx_label"]
        q_label = rules["q_label"]
        wk_label = rules["wk_label"]
        show_quota = rules["show_quota"]
        show_wk = rules["show_wk"]
        show_cost = rules["show_cost"]
        show_tkn_suffix = rules["show_tkn_suffix"]
        show_tkn_counts = rules["show_tkn_counts"]
        decimal_places = rules["decimal_places"]
        compact_padding = rules["compact_padding"]
        sep = rules["sep"]

        # 4. Left part: Help shortcut hint
        if cols >= 115:
            left_part = "? for shortcuts"
        elif cols >= 80:
            left_part = "? Help"
        else:
            left_part = "?"

        # 5. Right part: Active Model name (null-safe)
        model_data = state.get("model") or {}
        if isinstance(model_data, dict):
            model_name = model_data.get("display_name") or model_data.get("id") or "Gemini"
        elif isinstance(model_data, str) and model_data.strip():
            model_name = model_data.strip()
        else:
            model_name = "Gemini"

        if cols < 75:
            if "Gemini" in model_name and len(model_name) > 12:
                model_name = "Gemini"
        right_part = model_name

        # 6. Context usage progress bar and tokens (null-safe)
        context_window = state.get("context_window") or {}
        if not isinstance(context_window, dict):
            context_window = {}

        used_pct_raw = context_window.get("used_percentage")
        if used_pct_raw is None or not isinstance(used_pct_raw, (int, float)):
            used_pct = 0.0
        else:
            used_pct = float(used_pct_raw)

        used_tokens_raw = context_window.get("total_input_tokens")
        if used_tokens_raw is None or not isinstance(used_tokens_raw, (int, float)):
            used_tokens = 0
        else:
            used_tokens = int(used_tokens_raw)

        limit_tokens_raw = context_window.get("context_window_size")
        if limit_tokens_raw is None or not isinstance(limit_tokens_raw, (int, float)) or limit_tokens_raw <= 0:
            limit_tokens = 1_048_576
        else:
            limit_tokens = int(limit_tokens_raw)

        # Handle fractional ratios if passed instead of percentages
        if 0.0 < used_pct <= 1.0:
            used_pct = used_pct * 100.0
        used_pct = round(used_pct, 1)

        # Build Context Bar
        c_bar_colored, c_bar = build_bar(used_pct, bar_width, color_invert=False)

        used_str = format_tokens(used_tokens, compact=(bar_width <= 4))
        limit_str = format_tokens(limit_tokens, compact=(bar_width <= 4))

        if show_tkn_counts:
            tkn_suffix = " tkn" if show_tkn_suffix else ""
            tkn_info = f" ({used_str:>4}/{limit_str}{tkn_suffix})"
        else:
            tkn_info = ""

        pct_width = 4 if decimal_places == 0 else 5
        pct_str = f"{used_pct:.0f}%" if decimal_places == 0 else f"{used_pct:.1f}%"

        if compact_padding:
            context_str = f"{ctx_label}:[{c_bar_colored}]{pct_str:>3}{tkn_info}"
            vis_context_len = get_visible_width(f"{ctx_label}:[{c_bar}]{pct_str:>3}{tkn_info}")
        else:
            context_str = f"{ctx_label}: [{c_bar_colored}] {pct_str:>{pct_width}}{tkn_info}"
            vis_context_len = get_visible_width(f"{ctx_label}: [{c_bar}] {pct_str:>{pct_width}}{tkn_info}")

        # 7. Quota progress bars (null-safe)
        quota = state.get("quota") or {}
        if not isinstance(quota, dict):
            quota = {}

        # 5-hour quota
        gemini_5h = quota.get("gemini-5h") or {}
        if isinstance(gemini_5h, dict):
            rem_frac = gemini_5h.get("remaining_fraction")
            if rem_frac is not None and not isinstance(rem_frac, (int, float)):
                rem_frac = None
        else:
            rem_frac = None

        quota_str = ""
        vis_quota_len = 0
        if rem_frac is not None and show_quota:
            rem_pct = round(float(rem_frac) * 100.0, 1)
            q_bar_colored, q_bar = build_bar(rem_pct, bar_width, color_invert=True)

            q_pct_str = f"{rem_pct:.0f}%" if decimal_places == 0 else f"{rem_pct:.1f}%"
            if compact_padding:
                quota_str = f"{q_label}:[{q_bar_colored}]{q_pct_str:>3}"
                vis_quota_len = get_visible_width(f"{q_label}:[{q_bar}]{q_pct_str:>3}")
            else:
                quota_str = f"{q_label}: [{q_bar_colored}] {q_pct_str:>{pct_width}}"
                vis_quota_len = get_visible_width(f"{q_label}: [{q_bar}] {q_pct_str:>{pct_width}}")

        # Weekly quota
        gemini_wk = quota.get("gemini-weekly") or {}
        if isinstance(gemini_wk, dict):
            rem_wk = gemini_wk.get("remaining_fraction")
            if rem_wk is not None and not isinstance(rem_wk, (int, float)):
                rem_wk = None
        else:
            rem_wk = None

        wk_str = ""
        vis_wk_len = 0
        if rem_wk is not None and show_wk:
            rem_wk_pct = round(float(rem_wk) * 100.0, 1)
            wk_bar_colored, wk_bar = build_bar(rem_wk_pct, bar_width, color_invert=True)

            wk_pct_str = f"{rem_wk_pct:.0f}%" if decimal_places == 0 else f"{rem_wk_pct:.1f}%"
            if compact_padding:
                wk_str = f"{wk_label}:[{wk_bar_colored}]{wk_pct_str:>3}"
                vis_wk_len = get_visible_width(f"{wk_label}:[{wk_bar}]{wk_pct_str:>3}")
            else:
                wk_str = f"{wk_label}: [{wk_bar_colored}] {wk_pct_str:>{pct_width}}"
                vis_wk_len = get_visible_width(f"{wk_label}: [{wk_bar}] {wk_pct_str:>{pct_width}}")

        # 8. Cost formatting (Antigravity v1.1.21+, null-safe)
        cost_data = state.get("cost") or {}
        if isinstance(cost_data, dict):
            total_usd = cost_data.get("total_usd")
        elif isinstance(cost_data, (int, float)):
            total_usd = cost_data
        else:
            total_usd = None

        cost_str = format_cost(total_usd)
        cost_formatted = ""
        vis_cost_len = 0
        if cost_str and show_cost:
            cost_formatted = color_text(cost_str, COLOR_CYAN)
            vis_cost_len = get_visible_width(cost_str)

        # 9. Combine middle elements dynamically
        middle_parts = [context_str]
        vis_middle_lengths = [vis_context_len]

        if quota_str:
            middle_parts.append(quota_str)
            vis_middle_lengths.append(vis_quota_len)
        if wk_str:
            middle_parts.append(wk_str)
            vis_middle_lengths.append(vis_wk_len)
        if cost_formatted:
            middle_parts.append(cost_formatted)
            vis_middle_lengths.append(vis_cost_len)

        middle_parts.append(right_part)
        vis_middle_lengths.append(get_visible_width(right_part))

        middle_part = sep.join(middle_parts)
        vis_middle_len = sum(vis_middle_lengths) + get_visible_width(sep) * (len(middle_parts) - 1)
        vis_left_len = get_visible_width(left_part)
        vis_total_len = vis_left_len + vis_middle_len

        # 10. Distribute padding
        if cols >= vis_total_len + 2:
            available_space = cols - vis_left_len
            padding_left = (available_space - vis_middle_len) // 2
            padding_right = available_space - vis_middle_len - padding_left
            status_line = left_part + (" " * max(1, padding_left)) + middle_part + (" " * max(0, padding_right))
        else:
            # Fallback if the terminal is too narrow
            status_line = f"{left_part}{sep}{middle_part}"

        print(status_line, flush=True)
    except Exception:
        # Fallback to default look if something breaks
        print("? for shortcuts  │  Gemini", flush=True)

if __name__ == "__main__":
    main()
