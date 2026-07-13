# antigravity-cli-statusline

A blazing-fast, zero-dependency, and size-adaptive status line script written in Python for the **Google Antigravity CLI (agy)**.

It displays your active model name, context window token usage, and 5-hour/weekly rolling rate limit quotas in a clean, unified, and color-coded progress dashboard.

---

## Features
- **Zero-Dependency & Fast (<1.5ms):** Written in pure Python using native C-compiled JSON libraries. Zero overhead, zero input latency.
- **Unified Centered Flow:** Keeps the active model name and metrics unified inside a centered dashboard, using empty margins to prevent layout clipping.
- **Dynamic Width Scaling:** Automatically shrinks progress indicators and suppresses decimal counts as the window shrinks to guarantee zero text wrapping down to 80-column terminals.
- **Micro-Screen Fallbacks:** Automatically hides the Weekly Quota bar under 80 columns to fit narrow terminals cleanly.
- **Semantic Colors:** Dynamically color-codes progress bars (Green ➜ Yellow ➜ Red) based on usage thresholds.

---

## Layout Previews

### 1. Full Mode ($\ge$ 120 Columns)
Shows full labels, 8-block detailed progress indicators, and raw token counts:
```text
? for shortcuts  │  Context: [■□□□□□□□]  15.5% (162.7k/1.0M tkn)  │  5h Quota: [■■■■■■■□]  90.0%  │  Wk Quota: [■■■■■■■□]  88.0%  │  Gemini 3.5 Flash
```

### 2. Compact Mode (80 to 119 Columns)
Compresses labels, drops decimals, and hides token counts to display all three indicators in exactly 74 characters:
```text
? Help     C:[□□□] 0% │ 5h:[■■■]93% │ Wk:[■■■]85% │ Gemini 3.5 Flash (High)     
```

### 3. Micro Mode (< 80 Columns)
Hides the weekly quota bar automatically to fit in 68 characters:
```text
? Help      C:[□□□] 0% │ 5h:[■■■]93% │ Gemini 3.5
```

---

## Installation

1. Clone this repository to your local machine:
   ```bash
   git clone https://github.com/992panda/antigravity-cli-statusline.git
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
The `agy` CLI pipes its state payload via `stdin` to our script on every rendering tick. The script parses the payload in a single pass directly from memory, detects the terminal columns width reporting key (`terminal_width`), adapts the character padding, and outputs the formatted footer string to `stdout`.

## License
MIT License
