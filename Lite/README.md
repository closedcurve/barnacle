# Barnacle ConsoleLite

A small desktop console for the Mac that keeps your prompts and snippets
next to your AI chat. Build a prompt from reusable pieces, push it into the
chat with one click, and grow the app by adding your own tabs.

- **Prompt:** three input boxes (`<input1>`, `<input2>`, `<direction>`) and
  a grid of toggles. Pick a toggle and it becomes the template: the boxes
  fill into its `<input1>` / `<input2>` / `<direction>` slots. Without slots,
  the toggle's text and the boxes are joined. **Push** puts the result into
  the chat's message box; the Copy, Clear, Save and Load icons do what
  their tooltips say.
- **Macro:** a searchable grid of saved snippets. Click one to push it into
  the chat (it is copied to the clipboard too).
- **Settings** (the sliders icon, top right, or Cmd+,): import / export /
  clear, the window size every launch opens at (width, chat width -- blank =
  half -- height or full height), which chat site to use (ChatGPT, Claude,
  Gemini or any address), whether Push also sends, text size, keep-on-top.
- **Chat panel:** the chat site in a built-in browser on the right. Sign in
  once; the login is remembered.

Right-click any toggle or macro to edit it or give it a colour; empty all of
its boxes and Save to remove it. Right-click an empty slot to create a new one.
Right-click the **Prompt** or **Macro** tab head for that tab's settings (rows,
columns, sort by colour, auto-send).

Python + [PySide6](https://doc.qt.io/qtforpython-6/) (Qt). The look is the
Barnacle Console skin: colours and stylesheet in `theme.py`, the title bar in
`chrome.py`.

## Install and run (Mac)

Needs Python 3.11 or newer (`python3 --version`; get it from python.org if
missing). Then:

```sh
git clone https://github.com/closedcurve/barnacle.git
cd barnacle/Lite
sh run.sh
```

The first run creates a virtual environment in `~/.venvs/consolelite` and
installs PySide6; after that `sh run.sh` just starts the app.

## Check it works

- The window opens with the Prompt and Macro tabs on the left and the chat on the right; the sliders icon (top right) opens Settings.
- Prompt: type in Input 1, click the **Explain** toggle, and the preview shows the filled prompt.
- **Push** puts it in the chat's message box (press Enter to send, or tick "Push also sends").
- Macro: type in the search box to filter; click a macro to push it.
- Quit and reopen: your toggles, macros and settings are still there.

## Your data

Everything lives in `~/Library/Application Support/ConsoleLite/`:
`data.json` (toggles, macros, settings) and `web/` (the chat login). Nothing
is stored in the project folder, so the repo never holds personal data.
File > Export / Import (or the Settings page) backs it up and restores it.

## Grow it

- **New tab:** copy `tabs/macros_tab.py` to `tabs/notes_tab.py`, rename the
  class, then in `main.py` import it and add one line to `TABS`:
  `("Notes", NotesTab),`
- **New menu item:** one line in `build_menus()`:
  `self.add_item(file_menu, "Say Hi", lambda: print("hi"))`
- **Another chat site:** in Settings pick Custom and paste its address.
  Push looks for the page's message box, so most chat sites work.
- Ideas: Notes / Links / Tasks tabs, keyboard shortcuts per tab, a global
  hotkey that brings the window forward, a custom frameless window.

Tip: paste a file from this project into any AI coding chat and ask it for a
feature, e.g. "add a Notes tab with one big text box that saves automatically".

## Files

| File | What it is |
|---|---|
| `main.py` | the window, the tab list, the menus, the settings wiring |
| `chat.py` | the chat panel and Push |
| `store.py` | loads and saves `data.json` (safe writes) |
| `theme.py` | the colours and the stylesheet |
| `chrome.py` | the title bar (window dots, title, Settings icon) |
| `assets/` | the mark, the Dock icon, the drop-down arrow, `chat_skin.css` (the chat page's Console look) |
| `tabs/` | one file per tab, plus `common.py` (buttons, edit dialog) |
| `run.sh` | first-run setup, then start |

## License

MIT -- see [LICENSE](LICENSE).
