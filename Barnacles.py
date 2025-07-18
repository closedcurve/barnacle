import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, filedialog
import pyperclip
from pathlib import Path
import json
import os
import sys
import subprocess
import shlex
import re

# ---- IMPORT the external tasks module (must be updated to return 3 items) ----
import barnacles_tasks

# ------------------- Helper Function to Trim Blank Lines -------------------
def trim_extra_blank_lines(text):
    """
    Remove consecutive blank lines, leaving only one.
    """
    lines = text.splitlines()
    trimmed_lines = []
    for line in lines:
        # Skip blank line if last appended line was also blank
        if not line.strip() and (not trimmed_lines or not trimmed_lines[-1].strip()):
            continue
        trimmed_lines.append(line)
    return "\n".join(trimmed_lines)

# ------------------- Setup Paths -------------------
if getattr(sys, "frozen", False):
    SCRIPT_DIR = Path(sys.executable).parent
else:
    SCRIPT_DIR = Path(__file__).parent

JSON_PATH = SCRIPT_DIR / "barnacles_data.json"
ICON_PATH = SCRIPT_DIR / "barnacles.ico"

PLACEHOLDER_TEXTBOX_1 = "Optional <input>"
PLACEHOLDER_TEXTBOX_2 = "Optional <direction>"

REFERENCE_PLACEHOLDER = "Reference Note Field..."
NOTES_PLACEHOLDER = "Regular Note Field..."

MAX_PROMPT_BUTTONS = 20
MAX_SNIPPETS = 60
MAX_COLUMNS = 4

# Default reference textbox height
REFERENCE_HEIGHT_DEFAULT = 200

# Default window width/height
WINDOW_WIDTH_DEFAULT = 650
WINDOW_HEIGHT_DEFAULT = 1000

# Default rows for Prompt/Snippet tabs
PROMPT_ROWS_DEFAULT = 5
SNIPPETS_ROWS_DEFAULT = 10

ctk.set_appearance_mode("dark")
root = ctk.CTk()
root.title("Barnacles — AI Prompt & Productivity Companion")
root.geometry(f"{WINDOW_WIDTH_DEFAULT}x{WINDOW_HEIGHT_DEFAULT}")
root.configure(fg_color="#212121")
root.resizable(True, True)

def set_window_icon(win):
    """Set icon if available (Windows OS)."""
    if ICON_PATH.exists():
        try:
            if os.name == "nt":
                import ctypes
                appid = u"BarnaclesAppID"
                ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(appid)
            win.iconbitmap(ICON_PATH)
        except:
            pass

set_window_icon(root)

# ------------------- AI-related globals & functions -------------------
ai_command = ""  
ai_editor_window = None  

def launch_ai():
    global ai_command
    if not ai_command.strip():
        messagebox.showwarning("Warning", "No AI command is set.")
    else:
        try:
            parts = shlex.split(ai_command)
            subprocess.Popen(parts)
            print(f"Launched AI command:\n{ai_command}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to launch:\n{e}")

def open_ai_command_editor(event=None):
    global ai_editor_window
    if ai_editor_window is not None and ai_editor_window.winfo_exists():
        ai_editor_window.lift()
        ai_editor_window.focus_force()
        return

    ai_editor_window = ctk.CTkToplevel(root, fg_color="#212121")
    ai_editor_window.title("AI Command Editor")
    # Enlarged to ensure adequate space
    ai_editor_window.geometry("600x160")
    ai_editor_window.resizable(False, False)
    ai_editor_window.grab_set()
    ai_editor_window.lift()
    set_window_icon(ai_editor_window)

    def on_close():
        global ai_editor_window
        ai_editor_window.destroy()
        ai_editor_window = None

    ai_editor_window.protocol("WM_DELETE_WINDOW", on_close)
    ai_editor_window.columnconfigure(0, weight=1)
    ai_editor_window.rowconfigure(0, weight=0)
    ai_editor_window.rowconfigure(1, weight=0)
    ai_editor_window.rowconfigure(2, weight=0)

    label = ctk.CTkLabel(
        ai_editor_window,
        text="Enter the full command to launch (executable + arguments):",
        text_color="#D4D4D4",
        fg_color="#212121",
        anchor="w"
    )
    label.grid(row=0, column=0, padx=20, pady=(10, 0), sticky="ew")

    cmd_entry = ctk.CTkEntry(
        ai_editor_window,
        width=550,
        corner_radius=6,
        fg_color="#303030",
        text_color="#D4D4D4"
    )
    cmd_entry.grid(row=1, column=0, padx=20, pady=(5, 0), sticky="ew")
    cmd_entry.insert(0, ai_command)
    
    def do_undo(event):
        try:
            cmd_entry._entry.edit_undo()
        except:
            pass
        return "break"

    def do_redo(event):
        try:
            cmd_entry._entry.edit_redo()
        except:
            pass
        return "break"

    def do_sep(event):
        try:
            cmd_entry._entry.edit_separator()
        except:
            pass

    cmd_entry._entry.config(undo=True, autoseparators=False, maxundo=-1)
    cmd_entry._entry.bind("<Control-z>", do_undo)
    cmd_entry._entry.bind("<Control-y>", do_redo)
    cmd_entry._entry.bind("<KeyRelease>", do_sep)

    btn_frame = ctk.CTkFrame(ai_editor_window, fg_color="#212121", corner_radius=0)
    btn_frame.grid(row=2, column=0, padx=20, pady=(5, 10), sticky="ew")
    btn_frame.columnconfigure(0, weight=1)
    btn_frame.columnconfigure(1, weight=1)

    def save_new_command():
        global ai_command
        new_cmd = cmd_entry.get().strip()
        ai_command = new_cmd
        try:
            if JSON_PATH.exists():
                with open(JSON_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = {}
        except Exception:
            data = {}

        if isinstance(data, list):
            data = {"button_data": data}

        data["ai_command"] = ai_command

        try:
            with open(JSON_PATH, "w", encoding="utf-8") as f:
                json.dump(data, f)
            print(f"AI command saved:\n{ai_command}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save AI command:\n{e}")
        on_close()

    save_btn = ctk.CTkButton(
        btn_frame,
        text="Save",
        command=save_new_command,
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial", 12)
    )
    save_btn.grid(row=0, column=0, padx=(0, 5), sticky="e")

    cancel_btn = ctk.CTkButton(
        btn_frame,
        text="Cancel",
        command=on_close,
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial", 12)
    )
    cancel_btn.grid(row=0, column=1, padx=(5, 0), sticky="w")

def launch_ai_left_click():
    launch_ai()

def launch_ai_right_click(event):
    open_ai_command_editor(event)

# ------------------- State and UI variables -------------------
selected_button_index = None
selected_text_to_copy = ""

button_data_list = []
lower_buttons = []

snippet_data_list = []
snippet_buttons = []

outer_padding = 20
element_spacing = 5

prompt_rows_var = tk.IntVar(master=root, value=PROMPT_ROWS_DEFAULT)
snippet_rows_var = tk.IntVar(master=root, value=SNIPPETS_ROWS_DEFAULT)
notes_dual_var = tk.BooleanVar(master=root, value=False)
reference_height_var = tk.IntVar(master=root, value=REFERENCE_HEIGHT_DEFAULT)
notes_wrap_var = tk.BooleanVar(master=root, value=True)

window_width_var = tk.IntVar(master=root, value=WINDOW_WIDTH_DEFAULT)
window_height_var = tk.IntVar(master=root, value=WINDOW_HEIGHT_DEFAULT)

def set_window_geometry(w, h):
    root.geometry(f"{w}x{h}")

# -------------- Binding helpers --------------
def bind_undo_redo_textbox(tbox: ctk.CTkTextbox):
    tw = tbox._textbox
    tw.config(undo=True, autoseparators=False, maxundo=-1)

    def do_undo(event):
        tw.edit_undo()
        return "break"

    def do_redo(event):
        tw.edit_redo()
        return "break"

    def do_sep(event):
        tw.edit_separator()

    tw.bind("<Control-z>", do_undo)
    tw.bind("<Control-y>", do_redo)
    tw.bind("<KeyRelease>", do_sep)

def bind_undo_redo_entry(ent: ctk.CTkEntry):
    ew = ent._entry
    try:
        ew.config(undo=True, autoseparators=False, maxundo=-1)
    except tk.TclError:
        pass

    def do_undo(event):
        try:
            ew.edit_undo()
        except:
            pass
        return "break"

    def do_redo(event):
        try:
            ew.edit_redo()
        except:
            pass
        return "break"

    def do_sep(event):
        try:
            ew.edit_separator()
        except:
            pass

    ew.bind("<Control-z>", do_undo)
    ew.bind("<Control-y>", do_redo)
    ew.bind("<KeyRelease>", do_sep)

def focus_next_widget(event):
    event.widget.tk_focusNext().focus()
    return "break"

def on_focus_in_textbox(event, default_text):
    if event.widget.get("1.0","end").strip() == default_text:
        event.widget.delete("1.0","end")

def on_focus_out_textbox(event, default_text):
    if not event.widget.get("1.0","end").strip():
        event.widget.insert("1.0", default_text)

def get_text_or_empty_if_placeholder(twidget, placeholder):
    content = twidget.get("1.0","end").strip()
    return "" if content == placeholder else content

# ------------------- PROMPT Tab Logic -------------------
def build_final_prompt_text():
    input_txt = get_text_or_empty_if_placeholder(text_box_1, PLACEHOLDER_TEXTBOX_1)
    direction_txt = get_text_or_empty_if_placeholder(text_box_2, PLACEHOLDER_TEXTBOX_2)
    toggles_txt = selected_text_to_copy

    if toggles_txt and ("<input>" in toggles_txt or "<direction>" in toggles_txt):
        return toggles_txt.replace("<input>", input_txt).replace("<direction>", direction_txt)
    else:
        if toggles_txt:
            return f"{toggles_txt}\n\n{input_txt}\n\n{direction_txt}"
        else:
            return f"{input_txt}\n\n{direction_txt}"

def copy_to_clipboard():
    final = build_final_prompt_text()
    pyperclip.copy(final)
    print("Copied to clipboard:\n", final)

def clear_action():
    global selected_button_index, selected_text_to_copy
    text_box_1.delete("1.0", "end")
    text_box_2.delete("1.0", "end")
    notes_text_box.delete("1.0","end")
    reference_text_box.delete("1.0","end")
    selected_button_index = None
    selected_text_to_copy = ""
    update_display_text()
    for btn in lower_buttons:
        btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    print("Cleared prompt fields + note fields.")

def update_display_text():
    display_text.configure(state="normal")
    display_text.delete("1.0","end")
    final = build_final_prompt_text()
    display_text.insert("1.0", final)
    display_text.configure(state="disabled")

def select_button(index):
    global selected_button_index, selected_text_to_copy
    if selected_button_index == index:
        selected_button_index = None
        selected_text_to_copy = ""
    else:
        selected_button_index = index
        selected_text_to_copy = button_data_list[index].get("text_to_copy","")

    for i, btn in enumerate(lower_buttons):
        if i == index and selected_button_index == index:
            btn.configure(fg_color="#E0E0E0", text_color="#303030", hover_color="#C0C0C0")
        else:
            btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")

    update_display_text()

def edit_button(event, index):
    def save_changes():
        new_text = text_entry.get().strip()
        new_copy = text_copy_tbox.get("1.0","end").strip()
        button_data_list[index]["text"] = new_text
        button_data_list[index]["text_to_copy"] = new_copy

        try:
            if JSON_PATH.exists():
                with open(JSON_PATH,"r",encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = {}
        except:
            data = {}

        if isinstance(data, list):
            data = {"button_data": data}

        data["button_data"] = button_data_list
        data["prompt_rows"] = prompt_rows_var.get()
        data["ai_command"] = ai_command

        try:
            with open(JSON_PATH,"w",encoding="utf-8") as f:
                json.dump(data,f)
            editor_window.destroy()
            reload_buttons()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save changes:\n{e}")

    editor_window = ctk.CTkToplevel(root, fg_color="#212121")
    editor_window.title("Edit Button")
    # Enough vertical space for edit fields
    editor_window.geometry("650x420")
    editor_window.resizable(False,False)
    editor_window.grab_set()
    editor_window.lift()
    set_window_icon(editor_window)

    def on_close_ed():
        editor_window.destroy()

    editor_window.protocol("WM_DELETE_WINDOW", on_close_ed)
    editor_window.columnconfigure(0, weight=1)
    editor_window.rowconfigure(0, weight=0)
    editor_window.rowconfigure(1, weight=1)
    editor_window.rowconfigure(2, weight=0)

    text_entry = ctk.CTkEntry(
        editor_window,
        placeholder_text="Enter button text...",
        width=620, font=("Arial",12),
        corner_radius=0, border_width=0,
        fg_color="#303030", text_color="#D4D4D4",
        bg_color="#212121"
    )
    text_entry.grid(row=0, column=0, padx=20, pady=(10,5), sticky="ew")
    text_entry.insert(0, button_data_list[index].get("text",""))
    bind_undo_redo_entry(text_entry)

    text_copy_tbox = ctk.CTkTextbox(
        editor_window,
        height=300, corner_radius=0, border_width=0,
        fg_color="#303030", text_color="#D4D4D4",
        scrollbar_button_color="#4A4A4A",
        font=("Arial",12), bg_color="#212121",
        wrap="word"
    )
    text_copy_tbox.grid(row=1, column=0, padx=20, pady=(0,5), sticky="nsew")
    text_copy_tbox.insert("1.0", button_data_list[index].get("text_to_copy",""))
    bind_undo_redo_textbox(text_copy_tbox)

    btn_frame = ctk.CTkFrame(editor_window, fg_color="#212121", corner_radius=0)
    btn_frame.grid(row=2, column=0, pady=(0,10), padx=20, sticky="ew")
    btn_frame.columnconfigure(0, weight=1)
    btn_frame.columnconfigure(1, weight=1)

    save_b = ctk.CTkButton(
        btn_frame, text="Save", command=save_changes,
        fg_color="#424242", hover_color="#5A5A5A",
        text_color="#D4D4D4", corner_radius=6,
        width=80,
        height=30, font=("Arial",12)
    )
    save_b.grid(row=0, column=0, padx=(0,5), sticky="e")

    cancel_b = ctk.CTkButton(
        btn_frame, text="Cancel", command=on_close_ed,
        fg_color="#424242", hover_color="#5A5A5A",
        text_color="#D4D4D4", corner_radius=6,
        width=80,
        height=30, font=("Arial",12)
    )
    cancel_b.grid(row=0, column=1, padx=(5,0), sticky="w")

def _create_prompt_button(parent, index, item):
    def format_button_text(text):
        max_len = 30
        return text[:max_len] + "..." if len(text) > max_len else text

    full_text = item.get("text","")
    truncated = format_button_text(full_text)
    display_text_for_button = truncated if truncated else " "

    b = ctk.CTkButton(
        parent,
        text=display_text_for_button,
        command=lambda i=index: select_button(i),
        fg_color="#424242", hover_color="#5A5A5A",
        text_color="#D4D4D4", corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    b.bind("<Button-3>", lambda e, i=index: edit_button(e, i))
    return b

def load_button_data():
    local_buttons = []
    if JSON_PATH.exists():
        try:
            with open(JSON_PATH,"r",encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                local_buttons = data.get("button_data", [])
                if not isinstance(local_buttons, list):
                    local_buttons = []
                loaded_prompt_rows = data.get("prompt_rows", PROMPT_ROWS_DEFAULT)
                prompt_rows_var.set(loaded_prompt_rows)

                global ai_command
                ai_command = data.get("ai_command", "")

            elif isinstance(data, list):
                local_buttons = data
        except:
            local_buttons = []
    while len(local_buttons) < MAX_PROMPT_BUTTONS:
        local_buttons.append({"text":"","text_to_copy":""})
    if len(local_buttons) > MAX_PROMPT_BUTTONS:
        local_buttons = local_buttons[:MAX_PROMPT_BUTTONS]
    local_buttons.sort(key=lambda x: (x.get("text","")== "", x.get("text","").lower()))
    return local_buttons

def reload_buttons():
    for b in lower_buttons:
        b.destroy()
    lower_buttons.clear()

    global button_data_list
    button_data_list = load_button_data()

    row_count = prompt_rows_var.get()
    capacity = row_count * MAX_COLUMNS
    items_to_show = button_data_list[:capacity]

    for i, item in enumerate(items_to_show):
        row = i // MAX_COLUMNS
        col = i % MAX_COLUMNS
        px = (
            (0, element_spacing//2) if col == 0 else
            (element_spacing//2, 0) if col == (MAX_COLUMNS - 1) else
            (element_spacing//2, element_spacing//2)
        )
        new_b = _create_prompt_button(buttons_grid_frame, i, item)
        new_b.grid(row=row, column=col, padx=px, pady=px, sticky="ew")
        lower_buttons.append(new_b)

    for c in range(MAX_COLUMNS):
        buttons_grid_frame.grid_columnconfigure(c, weight=1, uniform="myCol")

# -------------- PROMPT SETTINGS POPUP --------------
prompt_settings_window = None
def open_prompt_settings(event=None):
    global prompt_settings_window
    if prompt_settings_window and prompt_settings_window.winfo_exists():
        prompt_settings_window.lift()
        prompt_settings_window.focus_force()
        return

    prompt_settings_window = ctk.CTkToplevel(root, fg_color="#212121")
    prompt_settings_window.title("Prompt Tab Settings")
    prompt_settings_window.geometry("320x180")
    prompt_settings_window.resizable(False, False)
    prompt_settings_window.grab_set()
    prompt_settings_window.lift()
    set_window_icon(prompt_settings_window)

    def on_close():
        prompt_settings_window.destroy()

    prompt_settings_window.protocol("WM_DELETE_WINDOW", on_close)
    prompt_settings_window.columnconfigure(0, weight=1)
    prompt_settings_window.rowconfigure(0, weight=0)
    prompt_settings_window.rowconfigure(1, weight=0)
    prompt_settings_window.rowconfigure(2, weight=1)

    lbl = ctk.CTkLabel(
        prompt_settings_window,
        text="Number of Prompt Rows:",
        fg_color="#212121",
        text_color="#D4D4D4",
        anchor="w"
    )
    lbl.grid(row=0, column=0, padx=20, pady=(10, 5), sticky="ew")

    entry = ctk.CTkEntry(
        prompt_settings_window,
        width=50,
        corner_radius=6,
        fg_color="#303030",
        text_color="#D4D4D4"
    )
    entry.grid(row=1, column=0, padx=20, sticky="w")
    entry.insert(0, str(prompt_rows_var.get()))
    bind_undo_redo_entry(entry)

    btn_frame = ctk.CTkFrame(prompt_settings_window, fg_color="#212121", corner_radius=0)
    btn_frame.grid(row=2, column=0, padx=20, pady=(10, 10), sticky="ew")

    def save_prompt_settings():
        try:
            val = int(entry.get())
            if val < 1: val = 1
            if val > 20: val = 20
            prompt_rows_var.set(val)
        except:
            pass

        try:
            if JSON_PATH.exists():
                with open(JSON_PATH,"r",encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = {}
        except:
            data = {}

        if isinstance(data, list):
            data = {"button_data": data}

        data["prompt_rows"] = prompt_rows_var.get()
        data["button_data"] = data.get("button_data", button_data_list)
        data["ai_command"] = ai_command

        try:
            with open(JSON_PATH,"w",encoding="utf-8") as f:
                json.dump(data,f)
        except:
            pass

        reload_buttons()
        on_close()

    save_b = ctk.CTkButton(
        btn_frame,
        text="Save",
        command=save_prompt_settings,
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    save_b.pack(side="left", padx=(0, element_spacing))

    cancel_b = ctk.CTkButton(
        btn_frame,
        text="Cancel",
        command=on_close,
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    cancel_b.pack(side="left")

# ------------------- SNIPPETS Tab Logic -------------------
def load_snippet_data():
    if not JSON_PATH.exists():
        return [{"name":"","text":""} for _ in range(MAX_SNIPPETS)]

    try:
        with open(JSON_PATH,"r",encoding="utf-8") as f:
            data = json.load(f)
    except:
        return [{"name":"","text":""} for _ in range(MAX_SNIPPETS)]

    if isinstance(data, list):
        return [{"name":"","text":""} for _ in range(MAX_SNIPPETS)]

    local_snips = data.get("snippet_data",[])
    if not isinstance(local_snips,list):
        local_snips = []
    loaded_snippet_rows = data.get("snippet_rows", SNIPPETS_ROWS_DEFAULT)
    snippet_rows_var.set(loaded_snippet_rows)

    global ai_command
    ai_command = data.get("ai_command", "")

    while len(local_snips) < MAX_SNIPPETS:
        local_snips.append({"name":"","text":""})
    if len(local_snips) > MAX_SNIPPETS:
        local_snips = local_snips[:MAX_SNIPPETS]

    local_snips.sort(
        key=lambda x: (
            x.get("name","").strip()=="" and x.get("text","").strip()=="",
            x.get("name","").lower()
        )
    )
    return local_snips

snippet_buttons_frame = None
snippet_buttons = []

def format_snippet_button_text(name, text, max_len=120):
    single_line_text = " ".join(text.splitlines()).strip()
    nm = name.strip()
    dash = " — " if nm and single_line_text else ""
    combined = f"{nm}{dash}{single_line_text}"
    if not combined.strip():
        combined = " "
    if len(combined) > max_len:
        combined = combined[:max_len] + "..."
    return combined

def copy_snippet(index):
    snippet_text = snippet_data_list[index]["text"]
    pyperclip.copy(snippet_text)
    print(f"Copied snippet {index+1}:\n{snippet_text}")

def edit_snippet(event, index):
    def save_changes():
        new_name = name_ent.get().strip()
        new_txt = snip_tbox.get("1.0","end").strip()
        snippet_data_list[index]["name"] = new_name
        snippet_data_list[index]["text"] = new_txt
        save_snippet_data()
        reload_snippets()
        edit_window.destroy()

    edit_window = ctk.CTkToplevel(root, fg_color="#212121")
    edit_window.title(f"Edit Snippet {index+1}")
    edit_window.geometry("650x420")
    edit_window.resizable(False,False)
    edit_window.grab_set()
    edit_window.lift()
    set_window_icon(edit_window)

    def on_close_snip():
        edit_window.destroy()

    edit_window.protocol("WM_DELETE_WINDOW", on_close_snip)
    edit_window.columnconfigure(0, weight=1)
    edit_window.rowconfigure(0, weight=0)
    edit_window.rowconfigure(1, weight=1)
    edit_window.rowconfigure(2, weight=0)

    name_ent = ctk.CTkEntry(
        edit_window, placeholder_text="Enter snippet name...",
        width=620, font=("Arial",12), corner_radius=0,border_width=0,
        fg_color="#303030", text_color="#D4D4D4", bg_color="#212121"
    )
    name_ent.grid(row=0, column=0, padx=20, pady=(10,5), sticky="ew")
    name_ent.insert(0, snippet_data_list[index]["name"])
    bind_undo_redo_entry(name_ent)

    snip_tbox = ctk.CTkTextbox(
        edit_window, height=300, corner_radius=0,border_width=0,
        fg_color="#303030", text_color="#D4D4D4",
        scrollbar_button_color="#4A4A4A", font=("Arial",12),
        bg_color="#212121", wrap="word"
    )
    snip_tbox.grid(row=1, column=0, padx=20, pady=(0,5), sticky="nsew")
    snip_tbox.insert("1.0", snippet_data_list[index]["text"])
    bind_undo_redo_textbox(snip_tbox)

    bf = ctk.CTkFrame(edit_window, fg_color="#212121", corner_radius=0)
    bf.grid(row=2, column=0, pady=(0,10), padx=20, sticky="ew")
    bf.columnconfigure(0, weight=1)
    bf.columnconfigure(1, weight=1)

    save_b = ctk.CTkButton(
        bf, text="Save", command=save_changes,
        fg_color="#424242", hover_color="#5A5A5A",
        text_color="#D4D4D4", corner_radius=6,
        width=80,
        height=30, font=("Arial",12)
    )
    save_b.grid(row=0, column=0, padx=(0,5), sticky="e")

    cancel_b = ctk.CTkButton(
        bf, text="Cancel", command=on_close_snip,
        fg_color="#424242", hover_color="#5A5A5A",
        text_color="#D4D4D4", corner_radius=6,
        width=80,
        height=30, font=("Arial",12)
    )
    cancel_b.grid(row=0, column=1, padx=(5,0), sticky="w")

def save_snippet_data():
    try:
        if JSON_PATH.exists():
            with open(JSON_PATH,"r",encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {}
    except:
        data = {}

    if isinstance(data, list):
        data = {"button_data": data}

    data["snippet_data"] = snippet_data_list
    data["snippet_rows"] = snippet_rows_var.get()
    data["ai_command"] = ai_command

    if "button_data" not in data:
        data["button_data"] = []

    try:
        with open(JSON_PATH,"w",encoding="utf-8") as f:
            json.dump(data,f)
        print("Snippets saved.")
    except:
        pass

def reload_snippets():
    for b in snippet_buttons:
        b.destroy()
    snippet_buttons.clear()

    row_count = snippet_rows_var.get()
    items_to_show = snippet_data_list[:row_count]
    for i, sn in enumerate(items_to_show):
        disp = format_snippet_button_text(sn["name"], sn["text"], 120)
        b = ctk.CTkButton(
            snippets_buttons_frame,
            text=disp,
            command=lambda idx=i: copy_snippet(idx),
            fg_color="#424242",
            hover_color="#5A5A5A",
            text_color="#D4D4D4",
            corner_radius=6,
            width=80,
            height=30,
            font=("Arial",12),
            anchor="w"
        )
        if getattr(b,"_text_label",None):
            b._text_label.configure(justify="left",anchor="w")
        b.grid(row=i,column=0,padx=0,pady=(element_spacing,0),sticky="ew")
        b.bind("<Button-3>", lambda e, idx=i: edit_snippet(e,idx))
        snippet_buttons.append(b)

    for r in range(row_count):
        snippets_buttons_frame.grid_rowconfigure(r, weight=0)
    snippets_buttons_frame.grid_columnconfigure(0, weight=1)

# -------------- SNIPPET SETTINGS POPUP --------------
snippets_settings_window = None
def open_snippets_settings(event=None):
    global snippets_settings_window
    if snippets_settings_window and snippets_settings_window.winfo_exists():
        snippets_settings_window.lift()
        snippets_settings_window.focus_force()
        return

    snippets_settings_window = ctk.CTkToplevel(root, fg_color="#212121")
    snippets_settings_window.title("Snippets Tab Settings")
    snippets_settings_window.geometry("320x180")
    snippets_settings_window.resizable(False, False)
    snippets_settings_window.grab_set()
    snippets_settings_window.lift()
    set_window_icon(snippets_settings_window)

    def on_close():
        snippets_settings_window.destroy()

    snippets_settings_window.protocol("WM_DELETE_WINDOW", on_close)
    snippets_settings_window.columnconfigure(0, weight=1)
    snippets_settings_window.rowconfigure(0, weight=0)
    snippets_settings_window.rowconfigure(1, weight=0)
    snippets_settings_window.rowconfigure(2, weight=1)

    lbl = ctk.CTkLabel(
        snippets_settings_window,
        text="Number of Snippet Rows:",
        fg_color="#212121",
        text_color="#D4D4D4",
        anchor="w"
    )
    lbl.grid(row=0, column=0, padx=20, pady=(10, 5), sticky="ew")

    entry = ctk.CTkEntry(
        snippets_settings_window,
        width=50,
        corner_radius=6,
        fg_color="#303030",
        text_color="#D4D4D4"
    )
    entry.grid(row=1, column=0, padx=20, sticky="w")
    entry.insert(0, str(snippet_rows_var.get()))
    bind_undo_redo_entry(entry)

    btn_frame = ctk.CTkFrame(snippets_settings_window, fg_color="#212121", corner_radius=0)
    btn_frame.grid(row=2, column=0, padx=20, pady=(10, 10), sticky="ew")

    def save_snippet_settings():
        try:
            val = int(entry.get())
            if val > MAX_SNIPPETS:
                val = MAX_SNIPPETS
            snippet_rows_var.set(val)
        except:
            pass

        try:
            if JSON_PATH.exists():
                with open(JSON_PATH,"r",encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = {}
        except:
            data = {}

        if isinstance(data, list):
            data = {"snippet_data": []}

        data["snippet_rows"] = snippet_rows_var.get()
        data["snippet_data"] = data.get("snippet_data", snippet_data_list)
        data["ai_command"] = ai_command

        try:
            with open(JSON_PATH,"w",encoding="utf-8") as f:
                json.dump(data,f)
        except:
            pass

        reload_snippets()
        on_close()

    save_b = ctk.CTkButton(
        btn_frame,
        text="Save",
        command=save_snippet_settings,
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    save_b.pack(side="left", padx=(0, element_spacing))

    cancel_b = ctk.CTkButton(
        btn_frame,
        text="Cancel",
        command=on_close,
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    cancel_b.pack(side="left")

# --------------- NOTES FRAME ---------------
def reload_notes_ui():
    reference_text_box_frame.pack_forget()
    notes_text_box_frame.pack_forget()

    if notes_dual_var.get():
        reference_text_box.configure(height=reference_height_var.get())
        reference_text_box_frame.pack(side="top", fill="x", pady=(0, element_spacing))
        reference_text_box.pack(fill="x")
        if not reference_text_box.get("1.0","end").strip():
            reference_text_box.insert("1.0", REFERENCE_PLACEHOLDER)

    notes_text_box_frame.pack(side="top", fill="both", expand=True, pady=(0, element_spacing))

    if not notes_text_box.get("1.0","end").strip():
        notes_text_box.insert("1.0", NOTES_PLACEHOLDER)

def notes_copy_action():
    ntxt = notes_text_box.get("1.0","end").strip()
    pyperclip.copy(ntxt)
    print("Notes field copied:\n", ntxt)

def notes_clear_action():
    notes_text_box.delete("1.0","end")
    reference_text_box.delete("1.0","end")
    print("Notes fields cleared.")

def notes_save_action():
    ntxt = notes_text_box.get("1.0","end").rstrip("\n")
    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text files","*.txt"),("All files","*.*")]
    )
    if path:
        try:
            with open(path,"w",encoding="utf-8") as f:
                f.write(ntxt)
            print("Notes saved to", path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not save file:\n{e}")

def notes_open_action():
    path = filedialog.askopenfilename(
        defaultextension=".txt",
        filetypes=[("Text files","*.txt"),("All files","*.*")]
    )
    if path:
        try:
            with open(path,"r",encoding="utf-8") as f:
                content = f.read()
            notes_text_box.delete("1.0","end")
            notes_text_box.insert("1.0", content)
            print("Notes loaded from", path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file:\n{e}")

def toggle_notes_wrap():
    if notes_wrap_var.get():
        reference_text_box.configure(wrap="word")
        notes_text_box.configure(wrap="word")
    else:
        reference_text_box.configure(wrap="none")
        notes_text_box.configure(wrap="none")

# -------------- NOTES SETTINGS POPUP --------------
notes_settings_window = None
def open_notes_settings(event=None):
    global notes_settings_window
    if notes_settings_window and notes_settings_window.winfo_exists():
        notes_settings_window.lift()
        notes_settings_window.focus_force()
        return

    notes_settings_window = ctk.CTkToplevel(root, fg_color="#212121")
    notes_settings_window.title("Notes Tab Settings")
    notes_settings_window.geometry("380x280")
    notes_settings_window.resizable(False, False)
    notes_settings_window.grab_set()
    notes_settings_window.lift()
    set_window_icon(notes_settings_window)

    def on_close():
        notes_settings_window.destroy()

    notes_settings_window.protocol("WM_DELETE_WINDOW", on_close)
    notes_settings_window.columnconfigure(0, weight=1)
    for r in range(5):
        notes_settings_window.rowconfigure(r, weight=0)

    # Reference height
    ref_lbl = ctk.CTkLabel(
        notes_settings_window,
        text="Reference Height:",
        fg_color="#212121",
        text_color="#D4D4D4",
        anchor="w"
    )
    ref_lbl.grid(row=0, column=0, padx=20, pady=(10,5), sticky="ew")

    ref_entry = ctk.CTkEntry(
        notes_settings_window,
        width=60,
        corner_radius=6,
        fg_color="#303030",
        text_color="#D4D4D4"
    )
    ref_entry.grid(row=1, column=0, padx=20, sticky="w")
    ref_entry.insert(0, str(reference_height_var.get()))
    bind_undo_redo_entry(ref_entry)

    # Word wrap
    wrap_lbl = ctk.CTkLabel(
        notes_settings_window,
        text="Word Wrap:",
        fg_color="#212121",
        text_color="#D4D4D4",
        anchor="w"
    )
    wrap_lbl.grid(row=2, column=0, padx=20, pady=(10,5), sticky="w")

    wrap_switch = ctk.CTkSwitch(
        notes_settings_window,
        text="",
        variable=notes_wrap_var,
        onvalue=True,
        offvalue=False,
        fg_color="#424242",
        progress_color="#5A5A5A",
        button_color="#D4D4D4",
        command=toggle_notes_wrap
    )
    wrap_switch.grid(row=3, column=0, padx=20, sticky="w")
    if notes_wrap_var.get():
        wrap_switch.select()
    else:
        wrap_switch.deselect()

    # Reference field on/off
    dual_lbl = ctk.CTkLabel(
        notes_settings_window,
        text="Enable Reference Field:",
        fg_color="#212121",
        text_color="#D4D4D4",
        anchor="w"
    )
    dual_lbl.grid(row=4, column=0, padx=20, pady=(10,5), sticky="w")

    dual_switch = ctk.CTkSwitch(
        notes_settings_window,
        text="",
        variable=notes_dual_var,
        onvalue=True,
        offvalue=False,
        fg_color="#424242",
        progress_color="#5A5A5A",
        button_color="#D4D4D4",
    )
    dual_switch.grid(row=5, column=0, padx=20, sticky="w")
    if notes_dual_var.get():
        dual_switch.select()
    else:
        dual_switch.deselect()

    # Buttons
    btn_frame = ctk.CTkFrame(notes_settings_window, fg_color="#212121", corner_radius=0)
    btn_frame.grid(row=6, column=0, padx=20, pady=(10, 10), sticky="ew")
    btn_frame.columnconfigure(0, weight=1)
    btn_frame.columnconfigure(1, weight=1)

    def save_notes_settings():
        # Validate
        try:
            ref_val = int(ref_entry.get())
            if ref_val < 20: ref_val = 20
            if ref_val > 1000: ref_val = 1000
            reference_height_var.set(ref_val)
        except:
            pass

        notes_wrap_var.set(wrap_switch.get())
        notes_dual_var.set(dual_switch.get())

        try:
            if JSON_PATH.exists():
                with open(JSON_PATH,"r",encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = {}
        except:
            data = {}

        if isinstance(data,list):
            data = {"button_data": data}

        data["notes_dual"] = notes_dual_var.get()
        data["reference_height"] = reference_height_var.get()
        data["ai_command"] = ai_command
        data["notes_wrap"] = notes_wrap_var.get()

        try:
            with open(JSON_PATH,"w",encoding="utf-8") as f:
                json.dump(data,f)
        except:
            pass

        reload_notes_ui()
        on_close()

    save_b = ctk.CTkButton(
        btn_frame,
        text="Save",
        command=save_notes_settings,
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    save_b.grid(row=0, column=0, padx=(0, element_spacing), sticky="e")

    cancel_b = ctk.CTkButton(
        btn_frame,
        text="Cancel",
        command=on_close,
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    cancel_b.grid(row=0, column=1, sticky="w")

# --------------- TASKS FRAME (created externally via barnacles_tasks) ---------------
tasks_frame = None
tasks_text_box = None
tasks_scrollable = None

# --------------- SETTINGS FRAME (GLOBAL) ---------------
settings_frame = ctk.CTkScrollableFrame(
    root, fg_color="#212121", corner_radius=12,
    scrollbar_button_color="#4A4A4A", scrollbar_button_hover_color="#5A5A5A"
)
settings_frame.pack_forget()

settings_json_frame = ctk.CTkFrame(settings_frame, corner_radius=12, fg_color="#212121")
settings_json_frame.pack(fill="x", padx=outer_padding, pady=0)

settings_general_label = ctk.CTkLabel(
    settings_json_frame,
    text="Global Settings",
    font=("Arial",14),
    fg_color="#212121",
    text_color="#D4D4D4",
    anchor="w"
)
settings_general_label.pack(anchor="w", pady=(0,5))

settings_json_sub_label = ctk.CTkLabel(
    settings_json_frame,
    text="Import/Export JSON or Clear everything:",
    font=("Arial",12),
    fg_color="#212121",
    text_color="#D4D4D4",
    anchor="w"
)
settings_json_sub_label.pack(anchor="w")

settings_json_btnframe = ctk.CTkFrame(settings_json_frame, fg_color="#212121")
settings_json_btnframe.pack(pady=(5,0), fill="x")

def import_json_data():
    path = filedialog.askopenfilename(
        title="Select JSON",
        filetypes=[("JSON files","*.json"),("All files","*.*")]
    )
    if not path:
        return
    try:
        with open(path,"r",encoding="utf-8") as f:
            external_data = json.load(f)

        local_buttons = external_data.get("button_data",[])
        while len(local_buttons) < MAX_PROMPT_BUTTONS:
            local_buttons.append({"text":"","text_to_copy":""})
        if len(local_buttons) > MAX_PROMPT_BUTTONS:
            local_buttons = local_buttons[:MAX_PROMPT_BUTTONS]
        local_buttons.sort(key=lambda x: (x.get("text","")== "", x.get("text","").lower()))

        local_snips = external_data.get("snippet_data",[])
        while len(local_snips) < MAX_SNIPPETS:
            local_snips.append({"name":"","text":""})
        if len(local_snips) > MAX_SNIPPETS:
            local_snips = local_snips[:MAX_SNIPPETS]
        local_snips.sort(key=lambda x: (
            x.get("name","").strip()=="" and x.get("text","").strip()=="",
            x.get("name","").lower()
        ))

        loaded_p_rows = external_data.get("prompt_rows", PROMPT_ROWS_DEFAULT)
        loaded_s_rows = external_data.get("snippet_rows", SNIPPETS_ROWS_DEFAULT)
        loaded_notes_dual = external_data.get("notes_dual", False)
        loaded_ref_height = external_data.get("reference_height", REFERENCE_HEIGHT_DEFAULT)
        w = external_data.get("window_width", WINDOW_WIDTH_DEFAULT)
        h = external_data.get("window_height", WINDOW_HEIGHT_DEFAULT)

        global button_data_list, snippet_data_list, ai_command
        button_data_list[:] = local_buttons
        snippet_data_list[:] = local_snips
        prompt_rows_var.set(loaded_p_rows)
        snippet_rows_var.set(loaded_s_rows)
        notes_dual_var.set(loaded_notes_dual)
        reference_height_var.set(loaded_ref_height)
        window_width_var.set(w)
        window_height_var.set(h)
        ai_command = external_data.get("ai_command", "")

        set_window_geometry(w,h)

        tasks_text = external_data.get("tasks_text", "")

        # Also load notes_wrap if present
        notes_wrap_var.set(external_data.get("notes_wrap", True))
        toggle_notes_wrap()

        new_data = {
            "button_data": button_data_list,
            "snippet_data": local_snips,
            "prompt_rows": prompt_rows_var.get(),
            "snippet_rows": snippet_rows_var.get(),
            "notes_dual": notes_dual_var.get(),
            "reference_height": reference_height_var.get(),
            "window_width": window_width_var.get(),
            "window_height": window_height_var.get(),
            "ai_command": ai_command,
            "tasks_text": tasks_text,
            "notes_wrap": notes_wrap_var.get()
        }
        with open(JSON_PATH,"w",encoding="utf-8") as f2:
            json.dump(new_data,f2)

        print("Imported JSON and overwrote data.")
        reload_buttons()
        reload_snippets()
        reload_notes_ui()

        if tasks_text_box is not None:
            tasks_text_box.delete("1.0","end")
            tasks_text_box.insert("1.0", tasks_text)
            barnacles_tasks.build_todo_list()

    except Exception as e:
        messagebox.showerror("Error", f"Failed to import JSON:\n{e}")

def export_json_data():
    path = filedialog.asksaveasfilename(
        title="Export JSON as...",
        defaultextension=".json",
        filetypes=[("JSON files","*.json"), ("All files","*.*")]
    )
    if not path:
        return
    try:
        tasks_current_text = ""
        if tasks_text_box is not None:
            tasks_current_text = tasks_text_box.get("1.0","end").rstrip("\n")

        data_to_save = {
            "button_data": button_data_list,
            "snippet_data": snippet_data_list,
            "prompt_rows": prompt_rows_var.get(),
            "snippet_rows": snippet_rows_var.get(),
            "notes_dual": notes_dual_var.get(),
            "reference_height": reference_height_var.get(),
            "window_width": window_width_var.get(),
            "window_height": window_height_var.get(),
            "ai_command": ai_command,
            "tasks_text": tasks_current_text,
            "notes_wrap": notes_wrap_var.get(),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data_to_save,f)
        print("Exported JSON data to file.")
    except Exception as e:
        messagebox.showerror("Error",f"Failed to export JSON:\n{e}")

def clear_all_json_data():
    global button_data_list, snippet_data_list, ai_command
    button_data_list = [{"text":"","text_to_copy":""} for _ in range(MAX_PROMPT_BUTTONS)]
    snippet_data_list = [{"name":"","text":""} for _ in range(MAX_SNIPPETS)]
    ai_command = ""
    prompt_rows_var.set(PROMPT_ROWS_DEFAULT)
    snippet_rows_var.set(SNIPPETS_ROWS_DEFAULT)
    notes_dual_var.set(False)
    reference_height_var.set(REFERENCE_HEIGHT_DEFAULT)
    window_width_var.set(WINDOW_WIDTH_DEFAULT)
    window_height_var.set(WINDOW_HEIGHT_DEFAULT)
    notes_wrap_var.set(True)  # reset wrap to True by default
    set_window_geometry(WINDOW_WIDTH_DEFAULT, WINDOW_HEIGHT_DEFAULT)

    try:
        with open(JSON_PATH,"w",encoding="utf-8") as f:
            data = {
                "button_data": button_data_list,
                "snippet_data": snippet_data_list,
                "prompt_rows": prompt_rows_var.get(),
                "snippet_rows": snippet_rows_var.get(),
                "notes_dual": notes_dual_var.get(),
                "reference_height": reference_height_var.get(),
                "window_width": window_width_var.get(),
                "window_height": window_height_var.get(),
                "ai_command": ai_command,
                "tasks_text": "",
                "notes_wrap": notes_wrap_var.get()
            }
            json.dump(data,f)
        print("All data cleared.")
    except:
        pass

    reload_buttons()
    reload_snippets()
    reload_notes_ui()

    if barnacles_tasks.tasks_text_box is not None:
        barnacles_tasks.tasks_text_box.delete("1.0","end")
        barnacles_tasks.build_todo_list()

imp_b = ctk.CTkButton(
    settings_json_btnframe, text="Import", command=import_json_data,
    fg_color="#424242", hover_color="#5A5A5A", text_color="#D4D4D4",
    corner_radius=6, width=80,
    height=30, font=("Arial",12)
)
imp_b.pack(side="left")

exp_b = ctk.CTkButton(
    settings_json_btnframe, text="Export", command=export_json_data,
    fg_color="#424242", hover_color="#5A5A5A", text_color="#D4D4D4",
    corner_radius=6, width=80,
    height=30, font=("Arial",12)
)
exp_b.pack(side="left", padx=(element_spacing,0))

clr_b = ctk.CTkButton(
    settings_json_btnframe, text="Clear", command=clear_all_json_data,
    fg_color="#424242", hover_color="#5A5A5A", text_color="#D4D4D4",
    corner_radius=6, width=80,
    height=30, font=("Arial",12)
)
clr_b.pack(side="left", padx=(element_spacing,0))

### ADDED: Horizontal Rule Separator ###
hr_line = ctk.CTkFrame(
    settings_json_frame,
    fg_color="#E0E0E0",
    corner_radius=0,
    height=1
)
hr_line.pack(fill="x", padx=0, pady=(10,10))
### END ADD ###

window_size_container = ctk.CTkFrame(settings_json_frame, fg_color="#212121")
window_size_container.pack(fill="x", pady=(5,0))

width_label = ctk.CTkLabel(
    window_size_container,
    text="Window Width:",
    font=("Arial",12),
    fg_color="#212121",
    text_color="#D4D4D4",
    anchor="w"
)
width_label.grid(row=0, column=0, sticky="w", pady=(0,5))

window_width_entry = ctk.CTkEntry(
    window_size_container, width=60, text_color="#D4D4D4", corner_radius=6
)
window_width_entry.grid(row=0, column=1, sticky="w", padx=(5,0))
window_width_entry.insert(0, str(window_width_var.get()))
bind_undo_redo_entry(window_width_entry)

height_label = ctk.CTkLabel(
    window_size_container,
    text="Window Height:",
    font=("Arial",12),
    fg_color="#212121",
    text_color="#D4D4D4",
    anchor="w"
)
height_label.grid(row=1, column=0, sticky="w", pady=(0,5))

window_height_entry = ctk.CTkEntry(
    window_size_container, width=60, text_color="#D4D4D4", corner_radius=6
)
window_height_entry.grid(row=1, column=1, sticky="w", padx=(5,0))
window_height_entry.insert(0, str(window_height_var.get()))
bind_undo_redo_entry(window_height_entry)

def apply_global_settings():
    try:
        new_win_w = int(window_width_entry.get())
        new_win_h = int(window_height_entry.get())
        if new_win_w < 300: new_win_w = 300
        if new_win_h < 200: new_win_h = 200
        window_width_var.set(new_win_w)
        window_height_var.set(new_win_h)
        set_window_geometry(new_win_w, new_win_h)
    except:
        pass

    try:
        if JSON_PATH.exists():
            with open(JSON_PATH,"r",encoding="utf-8") as f:
                data = json.load(f)
        else:
            data = {}
    except:
        data = {}

    if isinstance(data, list):
        data = {"button_data": data}

    data["window_width"] = window_width_var.get()
    data["window_height"] = window_height_var.get()

    try:
        with open(JSON_PATH,"w",encoding="utf-8") as f:
            json.dump(data,f)
        print("Global window size updated.")
    except:
        pass

### ADDED: Reset function + button ###
def reset_window_size():
    # Reset IntVars to defaults
    window_width_var.set(WINDOW_WIDTH_DEFAULT)
    window_height_var.set(WINDOW_HEIGHT_DEFAULT)
    # Also update the entry fields to reflect defaults
    window_width_entry.delete(0, "end")
    window_width_entry.insert(0, str(WINDOW_WIDTH_DEFAULT))
    window_height_entry.delete(0, "end")
    window_height_entry.insert(0, str(WINDOW_HEIGHT_DEFAULT))
### END ADD ###

settings_apply_frame = ctk.CTkFrame(settings_json_frame, fg_color="#212121")
settings_apply_frame.pack(fill="x", padx=0, pady=(10,20))

apply_b = ctk.CTkButton(
    settings_apply_frame,
    text="Apply Window Size",
    command=apply_global_settings,
    fg_color="#424242", hover_color="#5A5A5A",
    text_color="#D4D4D4", corner_radius=6,
    width=80,
    height=30,
    font=("Arial",12)
)
apply_b.pack(side="left", padx=(0,element_spacing))

### ADDED: Reset button next to "Apply" ###
reset_b = ctk.CTkButton(
    settings_apply_frame,
    text="Reset",
    command=reset_window_size,
    fg_color="#424242",
    hover_color="#5A5A5A",
    text_color="#D4D4D4",
    corner_radius=6,
    width=80,
    height=30,
    font=("Arial",12)
)
reset_b.pack(side="left", padx=(element_spacing,0))
### END ADD ###

# ---------------------------------------------------------------
# LOAD NOTES SETTINGS FROM JSON ON STARTUP
# ---------------------------------------------------------------
def load_notes_settings_from_json():
    if not JSON_PATH.exists():
        return
    try:
        with open(JSON_PATH,"r",encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            notes_dual_var.set(data.get("notes_dual", notes_dual_var.get()))
            reference_height_var.set(data.get("reference_height", reference_height_var.get()))
            notes_wrap_var.set(data.get("notes_wrap", notes_wrap_var.get()))
            toggle_notes_wrap()
    except:
        pass

# --------------- CREATE THE TOP BAR FIRST ---------------
top_frame = ctk.CTkFrame(root, fg_color="#212121", corner_radius=6)
top_frame.pack(side="top", fill="x", padx=outer_padding, pady=(outer_padding,0))

hr_frame = ctk.CTkFrame(root, fg_color="#E0E0E0", corner_radius=0, height=2)
hr_frame.pack(side="top", fill="x", padx=outer_padding, pady=(0,element_spacing))

# Then create your content frames (Prompt, Snippets, Notes, etc.) but do not pack them yet:
prompt_frame = ctk.CTkFrame(root, fg_color="#212121", corner_radius=12)
snippets_frame = ctk.CTkFrame(root, fg_color="#212121", corner_radius=12)
notes_frame = ctk.CTkFrame(root, fg_color="#212121", corner_radius=12)

# Will create tasks_frame via barnacles_tasks below:
tasks_frame = None
tasks_text_box = None
tasks_scrollable = None

# -------------- TABS & MAIN FRAMES --------------
def show_prompt():
    prompt_btn.configure(fg_color="#E0E0E0", text_color="#303030", hover_color="#C0C0C0")
    snippets_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    notes_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    tasks_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    settings_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")

    prompt_frame.pack(fill="both", expand=True, padx=outer_padding, pady=(0,outer_padding))
    snippets_frame.pack_forget()
    notes_frame.pack_forget()
    if tasks_frame is not None:
        tasks_frame.pack_forget()
    settings_frame.pack_forget()

def show_snippets():
    snippets_btn.configure(fg_color="#E0E0E0", text_color="#303030", hover_color="#C0C0C0")
    prompt_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    notes_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    tasks_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    settings_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")

    snippets_frame.pack(fill="both", expand=True, padx=outer_padding, pady=(0,outer_padding))
    prompt_frame.pack_forget()
    notes_frame.pack_forget()
    if tasks_frame is not None:
        tasks_frame.pack_forget()
    settings_frame.pack_forget()

def show_notes():
    notes_btn.configure(fg_color="#E0E0E0", text_color="#303030", hover_color="#C0C0C0")
    prompt_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    snippets_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    tasks_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    settings_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")

    notes_frame.pack(fill="both", expand=True, padx=outer_padding, pady=(0,outer_padding))
    prompt_frame.pack_forget()
    snippets_frame.pack_forget()
    if tasks_frame is not None:
        tasks_frame.pack_forget()
    settings_frame.pack_forget()

def show_tasks():
    tasks_btn.configure(fg_color="#E0E0E0", text_color="#303030", hover_color="#C0C0C0")
    prompt_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    snippets_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    notes_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    settings_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")

    if tasks_frame is not None:
        tasks_frame.pack(fill="both", expand=True, padx=outer_padding, pady=(0,outer_padding))
    prompt_frame.pack_forget()
    snippets_frame.pack_forget()
    notes_frame.pack_forget()
    settings_frame.pack_forget()

def show_settings():
    settings_btn.configure(fg_color="#E0E0E0", text_color="#303030", hover_color="#C0C0C0")
    prompt_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    snippets_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    notes_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")
    tasks_btn.configure(fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A")

    settings_frame.pack(fill="both", expand=True, padx=0, pady=(0))
    prompt_frame.pack_forget()
    snippets_frame.pack_forget()
    notes_frame.pack_forget()
    if tasks_frame is not None:
        tasks_frame.pack_forget()

# -------------- TAB BUTTONS in top_frame --------------
prompt_btn = ctk.CTkButton(
    top_frame, text="Prompt", command=show_prompt,
    fg_color="#E0E0E0", text_color="#303030", hover_color="#C0C0C0",
    corner_radius=0, width=80,
    height=30, font=("Arial",12)
)
prompt_btn.pack(side="left", padx=(0,element_spacing))
prompt_btn.bind("<Button-3>", open_prompt_settings)

snippets_btn = ctk.CTkButton(
    top_frame, text="Snippets", command=show_snippets,
    fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A",
    corner_radius=0, width=80,
    height=30, font=("Arial",12)
)
snippets_btn.pack(side="left")
snippets_btn.bind("<Button-3>", open_snippets_settings)

notes_btn = ctk.CTkButton(
    top_frame, text="Notes", command=show_notes,
    fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A",
    corner_radius=0, width=80,
    height=30, font=("Arial",12)
)
notes_btn.pack(side="left", padx=(element_spacing,0))
notes_btn.bind("<Button-3>", open_notes_settings)

tasks_btn = ctk.CTkButton(
    top_frame, text="Tasks", command=show_tasks,
    fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A",
    corner_radius=0, width=80,
    height=30, font=("Arial",12)
)
tasks_btn.pack(side="left", padx=(element_spacing,0))

settings_btn = ctk.CTkButton(
    top_frame, text="⚙", command=show_settings,
    fg_color="#424242", text_color="#D4D4D4", hover_color="#5A5A5A",
    corner_radius=0, width=80,
    height=30, font=("Arial",12)
)
settings_btn.pack(side="right", padx=(element_spacing,0))

# -------------- PROMPT FRAME UI --------------
prompt_label_frame = ctk.CTkFrame(prompt_frame, corner_radius=12, fg_color="#212121")
prompt_label_frame.pack(padx=0, pady=(0,0), fill="x")

prompt_label = ctk.CTkLabel(
    prompt_label_frame,
    text="Below is your Prompt. You can fill or clear, copy to clipboard.",
    font=("Arial",12),
    fg_color="#212121",
    text_color="#D4D4D4",
    anchor="w"
)
prompt_label.pack(padx=0, pady=(0,0), fill="x")

text_box_1_frame = ctk.CTkFrame(prompt_frame, corner_radius=12, fg_color="#303030")
text_box_1_frame.pack(padx=0, pady=(0, element_spacing), fill="x")

text_box_1 = ctk.CTkTextbox(
    text_box_1_frame,
    width=610, height=150,
    corner_radius=12, fg_color="#303030", text_color="#D4D4D4",
    scrollbar_button_color="#4A4A4A", font=("Arial",12),
    wrap="word"
)
text_box_1.pack(expand=True, fill="both")
text_box_1.insert("1.0", PLACEHOLDER_TEXTBOX_1)
bind_undo_redo_textbox(text_box_1)

def on_box1_key_release(event=None):
    update_display_text()

text_box_1.bind("<KeyRelease>", on_box1_key_release)
text_box_1.bind("<FocusIn>", lambda e: on_focus_in_textbox(e, PLACEHOLDER_TEXTBOX_1))
text_box_1.bind("<FocusOut>", lambda e: on_focus_out_textbox(e, PLACEHOLDER_TEXTBOX_1))

text_box_2_frame = ctk.CTkFrame(prompt_frame, corner_radius=12, fg_color="#303030")
text_box_2_frame.pack(padx=0, pady=(0, element_spacing), fill="x")

text_box_2 = ctk.CTkTextbox(
    text_box_2_frame,
    width=610, height=150,
    corner_radius=12, fg_color="#303030", text_color="#D4D4D4",
    scrollbar_button_color="#4A4A4A", font=("Arial",12),
    wrap="word"
)
text_box_2.pack(expand=True, fill="both")
text_box_2.insert("1.0", PLACEHOLDER_TEXTBOX_2)
bind_undo_redo_textbox(text_box_2)

def on_box2_key_release(event=None):
    update_display_text()

text_box_2.bind("<KeyRelease>", on_box2_key_release)
text_box_2.bind("<FocusIn>", lambda e: on_focus_in_textbox(e, PLACEHOLDER_TEXTBOX_2))
text_box_2.bind("<FocusOut>", lambda e: on_focus_out_textbox(e, PLACEHOLDER_TEXTBOX_2))

controls_frame = ctk.CTkFrame(prompt_frame, corner_radius=12, fg_color="#212121")
controls_frame.pack(padx=0, pady=(0,element_spacing), fill="x")

buttons_inner_frame = ctk.CTkFrame(controls_frame, fg_color="#212121")
buttons_inner_frame.pack(pady=0)

prompt_top_buttons = [
    {"text": "Copy", "command": copy_to_clipboard},
    {"text": "Clear", "command": clear_action},
    {"text": "Launch AI", "command": launch_ai_left_click},
]
for idx, btinfo in enumerate(prompt_top_buttons):
    b = ctk.CTkButton(
        buttons_inner_frame,
        text=btinfo["text"],
        command=btinfo["command"],
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    b.pack(side="left", padx=(0 if idx==0 else element_spacing//2, element_spacing//2))
    if btinfo["text"] == "Launch AI":
        b.bind("<Button-3>", launch_ai_right_click)

def prompt_open_action():
    """
    Open a .txt file containing:
      - INPUT text
      - DIRECTION text
      - (TOGGLES text, ignored on load)
    and place them back into text_box_1 / text_box_2.
    """
    path = filedialog.askopenfilename(
        defaultextension=".txt",
        filetypes=[("Text files","*.txt"), ("All files","*.*")]
    )
    if not path:
        return

    try:
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception as e:
        messagebox.showerror("Error", f"Could not open file:\n{e}")
        return

    # We'll parse sections separated by markers:
    #   ----- INPUT -----
    #   ... (input lines)
    #   ----- DIRECTION -----
    #   ... (direction lines)
    #   ----- TOGGLES -----
    #   ... (toggle lines, ignored)

    pattern = r"----- INPUT -----\n(.*?)\n----- DIRECTION -----\n(.*?)\n----- TOGGLES -----\n(.*)$"
    match = re.search(pattern, content, re.DOTALL)
    input_text = ""
    direction_text = ""

    if match:
        input_text = match.group(1).rstrip("\n")
        direction_text = match.group(2).rstrip("\n")
        # toggles_text = match.group(3).rstrip("\n")  # Not used on load.

    # Now place them into text_box_1 / text_box_2:
    text_box_1.delete("1.0", "end")
    text_box_1.insert("1.0", input_text if input_text else PLACEHOLDER_TEXTBOX_1)

    text_box_2.delete("1.0", "end")
    text_box_2.insert("1.0", direction_text if direction_text else PLACEHOLDER_TEXTBOX_2)

    print(f"Prompt data loaded from {path}")

def prompt_save_action():
    """
    Save a .txt file containing:
      - Input text
      - Direction text
      - Toggle text (not re-loaded later).
    """
    path = filedialog.asksaveasfilename(
        defaultextension=".txt",
        filetypes=[("Text files","*.txt"),("All files","*.*")]
    )
    if not path:
        return

    current_input = text_box_1.get("1.0","end").rstrip("\n")
    current_direction = text_box_2.get("1.0","end").rstrip("\n")

    if current_input == PLACEHOLDER_TEXTBOX_1:
        current_input = ""
    if current_direction == PLACEHOLDER_TEXTBOX_2:
        current_direction = ""

    toggles_text = selected_text_to_copy  # or you could gather all button_data_list

    file_content = (
        "----- INPUT -----\n"
        + current_input + "\n"
        + "----- DIRECTION -----\n"
        + current_direction + "\n"
        + "----- TOGGLES -----\n"
        + toggles_text + "\n"
    )

    try:
        with open(path, "w", encoding="utf-8") as f:
            f.write(file_content)
        print(f"Prompt data saved to {path}")
    except Exception as e:
        messagebox.showerror("Error", f"Could not save file:\n{e}")

# Updated button text from "Open" to "Load"
prompt_load_btn = ctk.CTkButton(
    buttons_inner_frame,
    text="Load",  # <--- changed from "Open" to "Load"
    command=prompt_open_action,
    fg_color="#424242",
    hover_color="#5A5A5A",
    text_color="#D4D4D4",
    corner_radius=6,
    width=80,
    height=30,
    font=("Arial",12)
)
prompt_load_btn.pack(side="right", padx=(element_spacing//2, 0))

prompt_save_btn = ctk.CTkButton(
    buttons_inner_frame,
    text="Save",
    command=prompt_save_action,
    fg_color="#424242",
    hover_color="#5A5A5A",
    text_color="#D4D4D4",
    corner_radius=6,
    width=80,
    height=30,
    font=("Arial",12)
)
prompt_save_btn.pack(side="right", padx=(element_spacing//2, element_spacing//2))

calls_frame = ctk.CTkFrame(prompt_frame, corner_radius=12, fg_color="#212121")
calls_frame.pack(padx=0, pady=(0,0), fill="x")
calls_frame.grid_columnconfigure(0, weight=1)

calls_label = ctk.CTkLabel(
    calls_frame,
    text="Optional toggles. Left-click to preview, right-click to edit.",
    font=("Arial",12),
    fg_color="#212121",
    text_color="#D4D4D4",
    anchor="w"
)
calls_label.grid(row=0, column=0, padx=(0,10), pady=(0,0), sticky="ew")

buttons_grid_frame = ctk.CTkFrame(prompt_frame, corner_radius=12, fg_color="#212121")
buttons_grid_frame.pack(padx=0, pady=(0,2), fill="x")

display_frame = ctk.CTkFrame(prompt_frame, corner_radius=12, fg_color="#212121")
display_frame.pack(padx=0, pady=(2,0), fill="both", expand=True)

display_text = ctk.CTkTextbox(
    display_frame,
    wrap="word",
    fg_color="#212121", text_color="#D4D4D4",
    font=("Arial",12), corner_radius=12,
    state="disabled", scrollbar_button_color="#4A4A4A"
)
display_text.pack(fill="both", expand=True)

# --------------- SNIPPETS FRAME ---------------
snippets_label_frame = ctk.CTkFrame(snippets_frame, corner_radius=12, fg_color="#212121")
snippets_label_frame.pack(padx=0, pady=(0,0), fill="x")

snippets_label = ctk.CTkLabel(
    snippets_label_frame,
    text="Below are your Snippets. Left click to copy, right click to edit.",
    font=("Arial",12),
    fg_color="#212121",
    text_color="#D4D4D4",
    anchor="w"
)
snippets_label.pack(padx=0, pady=(0,0), fill="x")

# SNIPPETS FRAME – now correctly named for reload_snippets():
snippets_buttons_frame = ctk.CTkScrollableFrame(
    snippets_frame,
    fg_color="#212121",
    corner_radius=12,
    scrollbar_button_color="#4A4A4A",
    scrollbar_button_hover_color="#5A5A5A"
)
snippets_buttons_frame.pack(padx=0, pady=(0,0), fill="both", expand=True)

# --------------- NOTES FRAME ---------------
notes_label_frame = ctk.CTkFrame(notes_frame, corner_radius=12, fg_color="#212121")
notes_label_frame.pack(side="top", fill="x")

notes_label = ctk.CTkLabel(
    notes_label_frame,
    text="Below is your main Note field. A smaller 'Reference' note field can appear ABOVE if enabled.",
    font=("Arial",12),
    fg_color="#212121",
    text_color="#D4D4D4",
    anchor="w"
)
notes_label.pack(padx=0, pady=(0,0), fill="x")

reference_text_box_frame = ctk.CTkFrame(notes_frame, corner_radius=12, fg_color="#303030")
reference_text_box = ctk.CTkTextbox(
    reference_text_box_frame,
    width=610,
    height=REFERENCE_HEIGHT_DEFAULT,
    corner_radius=12,
    fg_color="#303030",
    text_color="#D4D4D4",
    scrollbar_button_color="#4A4A4A",
    font=("Arial",12),
    wrap="word"
)
bind_undo_redo_textbox(reference_text_box)
reference_text_box.bind("<FocusIn>", lambda e: on_focus_in_textbox(e, REFERENCE_PLACEHOLDER))
reference_text_box.bind("<FocusOut>", lambda e: on_focus_out_textbox(e, REFERENCE_PLACEHOLDER))

notes_text_box_frame = ctk.CTkFrame(notes_frame, corner_radius=12, fg_color="#303030")
notes_text_box = ctk.CTkTextbox(
    notes_text_box_frame,
    width=610, height=300,
    corner_radius=12, fg_color="#303030", text_color="#D4D4D4",
    scrollbar_button_color="#4A4A4A", font=("Arial",12),
    wrap="word"
)
notes_text_box.pack(fill="both", expand=True)
bind_undo_redo_textbox(notes_text_box)
notes_text_box.bind("<FocusIn>", lambda e: on_focus_in_textbox(e, NOTES_PLACEHOLDER))
notes_text_box.bind("<FocusOut>", lambda e: on_focus_out_textbox(e, NOTES_PLACEHOLDER))

notes_controls_frame = ctk.CTkFrame(notes_frame, corner_radius=12, fg_color="#212121")
notes_controls_frame.pack(side="bottom", fill="x")

notes_buttons_inner_frame = ctk.CTkFrame(notes_controls_frame, fg_color="#212121")
notes_buttons_inner_frame.pack(anchor="center")

def notes_load_action():
    """
    Same logic as notes_open_action, but displayed name is now 'Load'.
    """
    path = filedialog.askopenfilename(
        defaultextension=".txt",
        filetypes=[("Text files","*.txt"),("All files","*.*")]
    )
    if path:
        try:
            with open(path,"r",encoding="utf-8") as f:
                content = f.read()
            notes_text_box.delete("1.0","end")
            notes_text_box.insert("1.0", content)
            print("Notes loaded from", path)
        except Exception as e:
            messagebox.showerror("Error", f"Could not open file:\n{e}")

notes_buttons_data = [
    {"text": "Copy",  "command": notes_copy_action},
    {"text": "Clear", "command": notes_clear_action},
    {"text": "Save",  "command": notes_save_action},
    # changed "Open" to "Load"
    {"text": "Load",  "command": notes_load_action},
]
for idx, ninfo in enumerate(notes_buttons_data):
    b = ctk.CTkButton(
        notes_buttons_inner_frame,
        text=ninfo["text"],
        command=ninfo["command"],
        fg_color="#424242",
        hover_color="#5A5A5A",
        text_color="#D4D4D4",
        corner_radius=6,
        width=80,
        height=30,
        font=("Arial",12)
    )
    b.pack(side="left", padx=(0 if idx==0 else element_spacing//2, element_spacing//2))

# ---- Create the Tasks Frame from barnacles_tasks (which returns 3 objects) ----
tasks_frame, tasks_text_box, tasks_scrollable = barnacles_tasks.create_tasks_frame(
    parent=root,
    set_window_icon_func=set_window_icon,
    JSON_PATH=JSON_PATH,
    button_data_list_ref=button_data_list,
    snippet_data_list_ref=snippet_data_list,
    ai_command_ref=ai_command
)
# We won't pack tasks_frame right away; we'll let "show_tasks()" do that.

# ---------------------------------------------------------------
# LOAD data from JSON
# ---------------------------------------------------------------
snippet_data_list = load_snippet_data()
button_data_list = load_button_data()
load_notes_settings_from_json()

def load_tasks_text_from_json():
    if not JSON_PATH.exists():
        return
    try:
        with open(JSON_PATH,"r",encoding="utf-8") as f:
            data = json.load(f)
    except:
        data = {}
    if isinstance(data, list):
        return
    tasks_loaded_text = data.get("tasks_text", "")
    if tasks_text_box is not None:
        tasks_text_box.delete("1.0","end")
        tasks_text_box.insert("1.0", tasks_loaded_text)

load_tasks_text_from_json()
barnacles_tasks.build_todo_list()

reload_snippets()
reload_buttons()
reload_notes_ui()
update_display_text()

# ---------------------------------------------------------------
# SINGLE "UNIVERSAL SCROLL SPEED" FUNCTION (UPDATED)
# ---------------------------------------------------------------
def set_universal_scroll_speed(factor=20):
    def bind_mousewheel(widget):
        def on_mousewheel(event):
            direction = -1 if event.delta > 0 else 1
            widget.yview_scroll(direction * factor, "units")
            return "break"
        widget.bind("<MouseWheel>", on_mousewheel, add="+")

    if hasattr(settings_frame, "_parent_canvas"):
        bind_mousewheel(settings_frame._parent_canvas)
    if tasks_scrollable is not None and hasattr(tasks_scrollable, "_parent_canvas"):
        bind_mousewheel(tasks_scrollable._parent_canvas)
    for t in (text_box_1, text_box_2, notes_text_box,
              reference_text_box, display_text, tasks_text_box):
        if t is not None and hasattr(t, "_textbox"):
            bind_mousewheel(t._textbox)

    print(f"Universal scroll speed set to factor={factor}.")

# Apply universal scroll speed once (now faster)
set_universal_scroll_speed(factor=50)


# Show the Prompt tab by default
show_prompt()

root.mainloop()
