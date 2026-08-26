# antigravity-cli-statusline

A blazing-fast, zero-dependency, and size-adaptive status line script written in Python for the **Google Antigravity CLI (agy)**.

It displays your active model name, context window token usage, 5-hour/weekly rolling rate limit quotas, and live session cost in a clean, unified, and color-coded progress dashboard.

---

## Features
- **Zero-Dependency & Fast (<1.5ms):** Written in pure Python using native C-compiled JSON libraries. Zero overhead, zero input latency.
- **CJK-Aware Width Calculation:** Properly handles full-width characters (Chinese, Japanese, Korean) using `unicodedata.east_asian_width()` to ensure perfect alignment even with mixed-width text.
- **Unified Centered Flow:** Keeps the active model name and metrics unified inside a centered dashboard, using empty margins to prevent layout clipping.
- **5-Tier Dynamic Width Scaling:** Extra Wide (≥140), Wide (≥110), Medium (≥85), Compact (≥70), and Micro (<70 columns) modes—each with optimized layouts, bar widths, and label abbreviations.
- **Adaptive Component Display:** Shows/hides context usage, 5-hour quota, weekly quota, and session cost dynamically based on terminal width.
- **Micro-Screen Fallbacks:** Automatically hides the Weekly Quota bar and cost display under 70 columns to fit narrow terminals cleanly.
- **Live Session Cost Tracking (AGY CLI 1.1.21+):** Displays running session cost in cyan on wider terminals.
- **Semantic Colors:** Dynamically color-codes progress bars (Green ➜ Yellow ➜ Red) based on usage thresholds.

---

## Layout Previews

### 1. Extra Wide Mode (≥ 140 Columns)
Shows full labels, 8-block detailed progress indicators, raw token counts, and live session cost:
```text
? for shortcuts  │  Context: [■□□□□□□□]  15.5% (162.7k/1.0M tkn)  │  5h Quota: [■■■■■■■□]  90.0%  │  Wk Quota: [■■■■■■■□]  88.0%  │  $0.0125  │  Gemini 3.5 Pro
```

### 2. Wide Mode (110 to 139 Columns)
Retains full context labels but compresses quota labels to "5h" and "Wk", includes token counts:
```text
? for shortcuts  │  Context: [■■■■■□□□]  65.0% (680k/1.0M)  │  5h: [■■■■■□□□]  72.0%  │  Wk: [■■■■□□□□]  58.0%  │  $0.01  │  Gemini 3.5
```

### 3. Medium Mode (85 to 109 Columns)
Shortens context label to "Ctx", uses 4-block bars, removes token counts and decimals:
```text
? for shortcuts  │  Ctx: [■■■■□] 65%  │  5h: [■■■■□] 72%  │  Wk: [■■■□□] 58%  │  $0.01  │  Gemini
```

### 4. Compact Mode (70 to 84 Columns)
Minimal labels, 3-block bars, no decimals, hides weekly quota, displays session cost:
```text
? Help     C:[■■■]65% │ 5h:[■■■]72% │ $0.01 │ Gemini 3.5 Flash
```

### 5. Micro Mode (< 70 Columns)
Minimal footprint: single-char help hint, 3-block bars, hides weekly quota and cost:
```text
?  C:[■■■]65% │ 5h:[■■■]72% │ Gemini
```

---

## Installation

1. Clone this repository to your local machine:
   ```bash
   git clone https://github.com/ogumemura/antigravity-cli-statusline.git
   ```

2. Open your Antigravity settings file:
   * **Linux/macOS:** `~/.gemini/antigravity-cli/settings.json`
   * **Windows:** `%USERPROFILE%\.gemini\antigravity-cli\settings.json`

3. Configure the `statusLine` command to run the Python script:
   ```json
   {
     "ui": {
       "status_line": {
         "type": "command",
         "command": "python3 /absolute/path/to/your/cloned/antigravity-cli-statusline/statusline_chat.py"
       }
     }
   }
   ```

---

## How It Works
The `agy` CLI pipes its state payload via `stdin` to our script on every rendering tick. The script parses the payload in a single pass directly from memory, detects the terminal columns width reported by the state payload, and selects the appropriate layout tier. Progress bars are drawn using filled (■) and empty (□) block characters, with color applied via ANSI codes. CJK character widths are computed using `unicodedata.east_asian_width()` to ensure precise alignment.

---

## License
MIT License
