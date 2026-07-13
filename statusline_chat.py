import sys
import json
import shutil
from typing import Dict, Any, Tuple

# Configuration Constants (Visual Layout Thresholds)
WIDE_SCREEN_MIN = 120
MEDIUM_SCREEN_MIN = 95
COMPACT_SCREEN_MIN = 80

# ANSI Escape Sequences for Color styling
COLOR_RESET = "\033[0m"
COLOR_GREEN = "32"
COLOR_YELLOW = "1;33"
COLOR_RED = "1;31"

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

def format_tokens(tokens: int, compact: bool) -> str:
    if tokens >= 1_000_000:
        return f"{tokens / 1_000_000:.1f}M" if not compact else f"{int(round(tokens / 1_000_000))}M"
    elif tokens >= 1_000:
        return f"{tokens / 1_000:.1f}k" if not compact else f"{int(round(tokens / 1_000))}k"
    return str(tokens)

def build_bar(pct: float, width: int, color_invert: bool = False) -> Tuple[str, str]:
    filled_count = int(round(pct * width / 100.0))
    filled_count = max(0, min(width, filled_count))
    bar_chars = "■" * filled_count + "□" * (width - filled_count)
    color = get_color_by_percentage(pct, invert=color_invert)
    return color_text(bar_chars, color), bar_chars

def get_layout_rules(cols: int) -> Dict[str, Any]:
    if cols >= WIDE_SCREEN_MIN:
        return {
            "bar_width": 8, "ctx_label": "Context", "q_label": "5h Quota", "wk_label": "Wk Quota",
            "show_quota": True, "show_wk": True, "show_tkn_suffix": True, "show_tkn_counts": True,
            "decimal_places": 1, "compact_padding": False, "sep": "  │  "
        }
    elif cols >= MEDIUM_SCREEN_MIN:
        return {
            "bar_width": 4, "ctx_label": "Ctx", "q_label": "5h", "wk_label": "Wk",
            "show_quota": True, "show_wk": True, "show_tkn_suffix": False, "show_tkn_counts": True,
            "decimal_places": 1, "compact_padding": False, "sep": " │ "
        }
    elif cols >= COMPACT_SCREEN_MIN:
        return {
            "bar_width": 3, "ctx_label": "C", "q_label": "5h", "wk_label": "Wk",
            "show_quota": True, "show_wk": True, "show_tkn_counts": False, "show_tkn_suffix": False,
            "decimal_places": 0, "compact_padding": True, "sep": " │ "
        }
    else:
        return {
            "bar_width": 3, "ctx_label": "C", "q_label": "5h", "wk_label": "Wk",
            "show_quota": True, "show_wk": False, "show_tkn_counts": False, "show_tkn_suffix": False,
            "decimal_places": 0, "compact_padding": True, "sep": " │ "
        }

def main():
    try:
        # Parse state sent by agy CLI via stdin
        input_data = sys.stdin.read()
        if not input_data:
            return
        state = json.loads(input_data)
        
        # Get terminal size directly from the CLI's state payload
        cols = state.get("terminal_width")
        if cols is None or not isinstance(cols, int):
            # Fallback to query the environment/shutil if not in payload
            cols = shutil.get_terminal_size((80, 24)).columns
        
        # 1. Left part: Help shortcut hint (shortened on narrow terminals)
        if cols >= 95:
            left_part = "? for shortcuts"
        elif cols >= 80:
            left_part = "? Help"
        else:
            left_part = "?"
            
        # 2. Right part: Active Model name (shortened only on extremely narrow terminals < 80)
        model_data = state.get("model", "")
        if isinstance(model_data, dict):
            model_name = model_data.get("display_name") or model_data.get("id") or "Gemini"
        else:
            model_name = str(model_data) or "Gemini"
            
        if cols < 80:
            if "Gemini" in model_name:
                model_name = "Gemini 3.5"
        right_part = model_name
        
        # Retrieve layout configuration rules based on width
        rules = get_layout_rules(cols)
        bar_width = rules["bar_width"]
        ctx_label = rules["ctx_label"]
        q_label = rules["q_label"]
        wk_label = rules["wk_label"]
        show_quota = rules["show_quota"]
        show_wk = rules["show_wk"]
        show_tkn_suffix = rules["show_tkn_suffix"]
        show_tkn_counts = rules["show_tkn_counts"]
        decimal_places = rules["decimal_places"]
        compact_padding = rules["compact_padding"]
        sep = rules["sep"]
            
        # 3. Context usage progress bar and tokens
        context_window = state.get("context_window", {})
        used_pct = context_window.get("used_percentage", 0.0)
        used_tokens = context_window.get("total_input_tokens", 0)
        limit_tokens = context_window.get("context_window_size", 1_048_576)
        
        # Handle fractional ratios if they are passed instead of percentages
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
            vis_context_len = len(f"{ctx_label}:[{c_bar}]{pct_str:>3}{tkn_info}")
        else:
            context_str = f"{ctx_label}: [{c_bar_colored}] {pct_str:>{pct_width}}{tkn_info}"
            vis_context_len = len(f"{ctx_label}: [{c_bar}] {pct_str:>{pct_width}}{tkn_info}")
        
        quota = state.get("quota", {})
        
        # 4. 5-hour quota remaining progress bar
        gemini_5h = quota.get("gemini-5h", {})
        rem_frac = gemini_5h.get("remaining_fraction", None)
        
        quota_str = ""
        vis_quota_len = 0
        if rem_frac is not None and show_quota:
            rem_pct = round(rem_frac * 100.0, 1)
            q_bar_colored, q_bar = build_bar(rem_pct, bar_width, color_invert=True)
            
            q_pct_str = f"{rem_pct:.0f}%" if decimal_places == 0 else f"{rem_pct:.1f}%"
            if compact_padding:
                quota_str = f"{q_label}:[{q_bar_colored}]{q_pct_str:>3}"
                vis_quota_len = len(f"{q_label}:[{q_bar}]{q_pct_str:>3}")
            else:
                quota_str = f"{q_label}: [{q_bar_colored}] {q_pct_str:>{pct_width}}"
                vis_quota_len = len(f"{q_label}: [{q_bar}] {q_pct_str:>{pct_width}}")

        # 5. Weekly quota remaining progress bar
        gemini_wk = quota.get("gemini-weekly", {})
        rem_wk = gemini_wk.get("remaining_fraction", None)
        
        wk_str = ""
        vis_wk_len = 0
        if rem_wk is not None and show_wk:
            rem_wk_pct = round(rem_wk * 100.0, 1)
            wk_bar_colored, wk_bar = build_bar(rem_wk_pct, bar_width, color_invert=True)
            
            wk_pct_str = f"{rem_wk_pct:.0f}%" if decimal_places == 0 else f"{rem_wk_pct:.1f}%"
            if compact_padding:
                wk_str = f"{wk_label}:[{wk_bar_colored}]{wk_pct_str:>3}"
                vis_wk_len = len(f"{wk_label}:[{wk_bar}]{wk_pct_str:>3}")
            else:
                wk_str = f"{wk_label}: [{wk_bar_colored}] {wk_pct_str:>{pct_width}}"
                vis_wk_len = len(f"{wk_label}: [{wk_bar}] {wk_pct_str:>{pct_width}}")

        # Combine middle elements dynamically (metrics + model name)
        middle_parts = [context_str]
        vis_middle_lengths = [vis_context_len]
        
        if quota_str:
            middle_parts.append(quota_str)
            vis_middle_lengths.append(vis_quota_len)
        if wk_str:
            middle_parts.append(wk_str)
            vis_middle_lengths.append(vis_wk_len)
            
        # Add model name directly to the centered segments
        middle_parts.append(right_part)
        vis_middle_lengths.append(len(right_part))
            
        middle_part = sep.join(middle_parts)
        vis_middle_len = sum(vis_middle_lengths) + len(sep) * (len(middle_parts) - 1)
        vis_total_len = len(left_part) + vis_middle_len
        
        # Distribute padding
        if cols > vis_total_len + 4:
            available_space = cols - len(left_part)
            # Center middle_part in the remaining terminal space
            padding_left = (available_space - vis_middle_len) // 2
            padding_right = available_space - vis_middle_len - padding_left
            status_line = left_part + " " * padding_left + middle_part + " " * padding_right
        else:
            # Fallback if the terminal is too narrow
            status_line = f"{left_part}{sep}{middle_part}"
                
        print(status_line, flush=True)
    except Exception:
        # Fallback to default look if something breaks
        print("? for shortcuts  │  Gemini", flush=True)

if __name__ == "__main__":
    main()
