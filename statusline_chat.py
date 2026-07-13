import sys
import json
import os
import shutil

# ANSI Color Utilities
def color_text(text, color_code):
    return f"\033[{color_code}m{text}\033[0m"

def get_color_for_percentage(pct, invert=False):
    # Standard: low is green, high is red (for context usage)
    # Invert: low is red, high is green (for remaining quota)
    val = 100 - pct if invert else pct
    if val >= 90:
        return "1;31"  # Bold Red
    elif val >= 70:
        return "1;33"  # Bold Yellow
    return "32"        # Dim Green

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
        
        # Determine bar width, labels, and visibilities based on terminal width
        if cols >= 120:
            bar_width = 8
            ctx_label = "Context"
            q_label = "5h Quota"
            wk_label = "Wk Quota"
            show_quota = True
            show_wk = True
            show_tkn_suffix = True
            show_tkn_counts = True
            decimal_places = 1
            compact_padding = False
            sep = "  │  "
        elif cols >= 95:
            bar_width = 4
            ctx_label = "Ctx"
            q_label = "5h"
            wk_label = "Wk"
            show_quota = True
            show_wk = True
            show_tkn_suffix = False
            show_tkn_counts = True
            decimal_places = 1
            compact_padding = False
            sep = " │ "
        elif cols >= 80:
            bar_width = 3
            ctx_label = "C"
            q_label = "5h"
            wk_label = "Wk"
            show_quota = True
            show_wk = True
            show_tkn_counts = False
            show_tkn_suffix = False
            decimal_places = 0
            compact_padding = True
            sep = " │ "
        else:
            bar_width = 3
            ctx_label = "C"
            q_label = "5h"
            wk_label = "Wk"
            show_quota = True
            show_wk = False
            show_tkn_counts = False
            show_tkn_suffix = False
            decimal_places = 0
            compact_padding = True
            sep = " │ "
            
        # 3. Context usage progress bar and tokens
        context_window = state.get("context_window", {})
        used_pct = context_window.get("used_percentage", 0)
        used_tokens = context_window.get("total_input_tokens", 0)
        limit_tokens = context_window.get("context_window_size", 1_048_576)
        
        # Handle fractional ratios if they are passed instead of percentages
        if 0 < used_pct <= 1.0:
            used_pct = used_pct * 100.0
        used_pct = round(used_pct, 1)
        
        # Context usage bar
        c_filled = int(round(used_pct * bar_width / 100.0))
        c_filled = max(0, min(bar_width, c_filled))
        c_bar = "■" * c_filled + "□" * (bar_width - c_filled)
        
        # Colorize context based on usage percentage
        c_color = get_color_for_percentage(used_pct)
        c_bar_colored = color_text(c_bar, c_color)
        
        # Helper to format token values (e.g. 162.7k or 1.0M)
        def format_tokens(t):
            if t >= 1_000_000:
                return f"{t / 1_000_000:.1f}M" if bar_width > 4 else f"{int(round(t / 1_000_000))}M"
            elif t >= 1_000:
                return f"{t / 1_000:.1f}k" if bar_width > 4 else f"{int(round(t / 1_000))}k"
            else:
                return str(t)
        
        used_str = format_tokens(used_tokens)
        limit_str = format_tokens(limit_tokens)
        
        if show_tkn_counts:
            tkn_suffix = " tkn" if show_tkn_suffix else ""
            tkn_info = f" ({used_str:>4}/{limit_str}{tkn_suffix})"
        else:
            tkn_info = ""
            
        if decimal_places == 0:
            pct_str = f"{used_pct:.0f}%"
            if compact_padding:
                context_str = f"{ctx_label}:[{c_bar_colored}]{pct_str:>3}{tkn_info}"
                vis_context_len = len(f"{ctx_label}:[{c_bar}]{pct_str:>3}{tkn_info}")
            else:
                context_str = f"{ctx_label}: [{c_bar_colored}] {pct_str:>4}{tkn_info}"
                vis_context_len = len(f"{ctx_label}: [{c_bar}] {pct_str:>4}{tkn_info}")
        else:
            pct_str = f"{used_pct:.1f}%"
            context_str = f"{ctx_label}: [{c_bar_colored}] {pct_str:>5}{tkn_info}"
            vis_context_len = len(f"{ctx_label}: [{c_bar}] {pct_str:>5}{tkn_info}")
        
        quota = state.get("quota", {})
        
        # 4. 5-hour quota remaining progress bar
        gemini_5h = quota.get("gemini-5h", {})
        rem_frac = gemini_5h.get("remaining_fraction", None)
        
        quota_str = ""
        vis_quota_len = 0
        if rem_frac is not None and show_quota:
            rem_pct = round(rem_frac * 100.0, 1)
            q_filled = int(round(rem_frac * bar_width))
            q_filled = max(0, min(bar_width, q_filled))
            q_bar = "■" * q_filled + "□" * (bar_width - q_filled)
            
            q_color = get_color_for_percentage(rem_pct, invert=True)
            q_bar_colored = color_text(q_bar, q_color)
            
            if decimal_places == 0:
                q_pct_str = f"{rem_pct:.0f}%"
                if compact_padding:
                    quota_str = f"{q_label}:[{q_bar_colored}]{q_pct_str:>3}"
                    vis_quota_len = len(f"{q_label}:[{q_bar}]{q_pct_str:>3}")
                else:
                    quota_str = f"{q_label}: [{q_bar_colored}] {q_pct_str:>4}"
                    vis_quota_len = len(f"{q_label}: [{q_bar}] {q_pct_str:>4}")
            else:
                q_pct_str = f"{rem_pct:.1f}%"
                quota_str = f"{q_label}: [{q_bar_colored}] {q_pct_str:>5}"
                vis_quota_len = len(f"{q_label}: [{q_bar}] {q_pct_str:>5}")

        # 5. Weekly quota remaining progress bar
        gemini_wk = quota.get("gemini-weekly", {})
        rem_wk = gemini_wk.get("remaining_fraction", None)
        
        wk_str = ""
        vis_wk_len = 0
        if rem_wk is not None and show_wk:
            rem_wk_pct = round(rem_wk * 100.0, 1)
            wk_filled = int(round(rem_wk * bar_width))
            wk_filled = max(0, min(bar_width, wk_filled))
            wk_bar = "■" * wk_filled + "□" * (bar_width - wk_filled)
            
            wk_color = get_color_for_percentage(rem_wk_pct, invert=True)
            wk_bar_colored = color_text(wk_bar, wk_color)
            
            if decimal_places == 0:
                wk_pct_str = f"{rem_wk_pct:.0f}%"
                if compact_padding:
                    wk_str = f"{wk_label}:[{wk_bar_colored}]{wk_pct_str:>3}"
                    vis_wk_len = len(f"{wk_label}:[{wk_bar}]{wk_pct_str:>3}")
                else:
                    wk_str = f"{wk_label}: [{wk_bar_colored}] {wk_pct_str:>4}"
                    vis_wk_len = len(f"{wk_label}: [{wk_bar}] {wk_pct_str:>4}")
            else:
                wk_pct_str = f"{rem_wk_pct:.1f}%"
                wk_str = f"{wk_label}: [{wk_bar_colored}] {wk_pct_str:>5}"
                vis_wk_len = len(f"{wk_label}: [{wk_bar}] {wk_pct_str:>5}")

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
                
        print(status_line)
    except Exception:
        # Fallback to default look if something breaks
        print("? for shortcuts  │  Gemini")

if __name__ == "__main__":
    main()
