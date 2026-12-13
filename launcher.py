#!/usr/bin/env python3
import sys

import curses
import json
import shutil
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
CONFIG_FILE = SCRIPT_DIR / "launcher_config.json"

PROGRAM_NAME = "TUI Inventories Manager"
SUBTITLE = "Select an inventory to launch"

THEME_COLORS = {
    'cyan': curses.COLOR_CYAN,
    'green': curses.COLOR_GREEN,
    'blue': curses.COLOR_BLUE,
    'magenta': curses.COLOR_MAGENTA,
    'red': curses.COLOR_RED,
    'yellow': curses.COLOR_YELLOW,
    'white': curses.COLOR_WHITE,
}
THEME_COLOR = curses.COLOR_CYAN

inventories = []
selected_idx = 0

def load_config():
    global PROGRAM_NAME, SUBTITLE, THEME_COLOR
    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open('r', encoding='utf-8') as f:
                data = json.load(f)
                PROGRAM_NAME = data.get('program_name', 'TUI Inventories Manager')
                SUBTITLE = data.get('subtitle', 'Select an inventory to launch')
                color_name = data.get('theme_color', 'cyan')
                THEME_COLOR = THEME_COLORS.get(color_name, curses.COLOR_CYAN)
        except Exception:
            pass

def save_config():
    with CONFIG_FILE.open('w', encoding='utf-8') as f:
        color_name = next((k for k, v in THEME_COLORS.items() if v == THEME_COLOR), 'cyan')
        json.dump({
            'program_name': PROGRAM_NAME,
            'subtitle': SUBTITLE,
            'theme_color': color_name,
        }, f, indent=2)

def scan_inventories():
    global inventories
    inventories = []
    if not SCRIPT_DIR.exists():
        return
    
    for entry in sorted(SCRIPT_DIR.iterdir()):
        if not entry.is_dir():
            continue
        
        inventory_py = entry / "inventory.py"
        config_json = entry / "inventory_config.json"
        
        if not inventory_py.exists():
            continue
        if not config_json.exists():
            continue
        
        try:
            with config_json.open('r', encoding='utf-8') as f:
                data = json.load(f)
                program_name = data.get('program_name')
                if not program_name:
                    continue
                inventories.append({
                    'folder': entry,
                    'name': program_name,
                })
        except Exception:
            continue
    
    inventories.sort(key=lambda x: x['name'].lower())

def draw_menu(stdscr, selected_idx):
    stdscr.clear()
    h, w = stdscr.getmaxyx()
    
    stdscr.clear()
    
    try:
        stdscr.attron(curses.color_pair(1))
        stdscr.addstr(0, 0, PROGRAM_NAME.center(min(w, 80)))
        stdscr.attroff(curses.color_pair(1))
    except curses.error:
        pass
    
    try:
        stdscr.addstr(1, 0, SUBTITLE.center(min(w, 80)))
    except curses.error:
        pass
    
    try:
        stdscr.addstr(2, 0, "─" * min(w, 80))
    except curses.error:
        pass
    
    if not inventories:
        try:
            msg = "No inventories found"
            stdscr.addstr(h//2, 0, msg.center(min(w, 80)))
            stdscr.addstr(h//2 + 2, 0, "Press q to quit".center(min(w, 80)))
        except curses.error:
            pass
        return
    
    visible_lines = h - 6
    start_y = 4
    
    try:
        for i in range(min(len(inventories), visible_lines)):
            folder = inventories[i]['folder']
            name = inventories[i]['name']
            
            if i == selected_idx:
                stdscr.attron(curses.color_pair(4))
            
            prefix = "> " if i == selected_idx else "  "
            line = f"{prefix}[{i+1}] {name}"
            stdscr.addstr(start_y + i, 0, line)
            
            if i == selected_idx:
                stdscr.attroff(curses.color_pair(4))
    except curses.error:
        pass
    
    try:
        stdscr.addstr(h-2, 0, "·" * min(w, 80))
    except curses.error:
        pass
    
    footer = "↑↓: Navigate  Enter: Launch  a: Add  d: Delete  r: Rescan  c: Config  q: Quit"
    try:
        stdscr.addnstr(h-1, 0, footer.ljust(w-1), w-1)
    except curses.error:
        pass

def color_menu(stdscr):
    global THEME_COLOR
    
    stdscr.keypad(True)
    color_names = list(THEME_COLORS.keys())
    selected = color_names.index(next((k for k, v in THEME_COLORS.items() if v == THEME_COLOR), 'cyan'))
    
    while True:
        h, w = stdscr.getmaxyx()
        if h < 15 or w < 50:
            stdscr.clear()
            stdscr.addstr(0, 0, "Terminal too small (need 50x15)")
            stdscr.refresh()
            stdscr.getch()
            return
        
        stdscr.clear()
        
        try:
            stdscr.attron(curses.color_pair(1))
            stdscr.addstr(0, 0, "Theme Color".center(min(w, 50)))
            stdscr.attroff(curses.color_pair(1))
        except curses.error:
            pass
        
        stdscr.addstr(2, 0, "─" * min(w, 40))
        
        for i, color_name in enumerate(color_names):
            try:
                if i == selected:
                    marker = "> "
                else:
                    marker = "  "
                
                prefix = marker + str(i + 1) + ". "
                color_value = THEME_COLORS[color_name]
                
                curses.init_pair(10, color_value, -1)
                
                if i == selected:
                    stdscr.attron(curses.color_pair(4))
                    stdscr.addstr(4 + i, 2, prefix)
                    stdscr.attroff(curses.color_pair(4))
                    stdscr.attron(curses.color_pair(10))
                    stdscr.addstr(color_name.capitalize())
                    stdscr.attroff(curses.color_pair(10))
                else:
                    stdscr.addstr(4 + i, 2, prefix)
                    stdscr.attron(curses.color_pair(10))
                    stdscr.addstr(color_name.capitalize())
                    stdscr.attroff(curses.color_pair(10))
            except curses.error:
                pass
        
        stdscr.addstr(4 + len(color_names), 0, "─" * min(w, 40))
        stdscr.addstr(5 + len(color_names), 2, "↑↓: Navigate  Enter: Apply  q: Back")
        
        stdscr.refresh()
        key = stdscr.getch()
        
        if key == ord('q'):
            return
        
        if key == curses.KEY_UP and selected > 0:
            selected -= 1
        elif key == curses.KEY_DOWN and selected < len(color_names) - 1:
            selected += 1
        elif key in (10, curses.KEY_ENTER, ord(' ')):
            THEME_COLOR = THEME_COLORS[color_names[selected]]
            curses.init_pair(1, THEME_COLOR, -1)
            save_config()
            return
        elif ord('1') <= key <= ord('7'):
            selected = key - ord('1')
            THEME_COLOR = THEME_COLORS[color_names[selected]]
            curses.init_pair(1, THEME_COLOR, -1)
            save_config()
            return

def config_menu(stdscr):
    global PROGRAM_NAME, SUBTITLE, THEME_COLOR
    
    stdscr.keypad(True)
    selected = 0
    options = [
        "Program name",
        "Subtitle",
        "Theme color",
        "Install command",
    ]
    
    while True:
        h, w = stdscr.getmaxyx()
        if h < 15 or w < 50:
            stdscr.clear()
            stdscr.addstr(0, 0, "Terminal too small (need 50x15)")
            stdscr.refresh()
            stdscr.getch()
            return
        
        stdscr.clear()
        
        try:
            stdscr.attron(curses.color_pair(1))
            stdscr.addstr(0, 0, "Settings".center(min(w, 50)))
            stdscr.attroff(curses.color_pair(1))
        except curses.error:
            pass
        
        stdscr.addstr(2, 0, "─" * min(w, 40))
        
        color_list = list(THEME_COLORS.keys())
        
        for i, opt in enumerate(options):
            try:
                if i == selected:
                    stdscr.attron(curses.color_pair(4))
                if opt == "Theme color":
                    color_name = next((k for k, v in THEME_COLORS.items() if v == THEME_COLOR), 'cyan')
                    stdscr.addstr(3 + i, 2, f"{i+1}. {opt}: {color_name}")
                else:
                    val = PROGRAM_NAME if opt == "Program name" else SUBTITLE
                    stdscr.addstr(3 + i, 2, f"{i+1}. {opt}: {val}")
                if i == selected:
                    stdscr.attroff(curses.color_pair(4))
            except curses.error:
                pass
        
        stdscr.addstr(3 + len(options), 0, "─" * min(w, 40))
        stdscr.addstr(3 + len(options) + 1, 2, "Enter: Edit q: Back")
        
        stdscr.refresh()
        key = stdscr.getch()
        
        if key == ord('q'):
            break
        
        if key == curses.KEY_UP and selected > 0:
            selected -= 1
        elif key == curses.KEY_DOWN and selected < len(options) - 1:
            selected += 1
        elif key in (10, curses.KEY_ENTER, ord(' ')):
            if selected == 0:
                curses.echo()
                stdscr.addstr(5, 2, "New name: ")
                curses.curs_set(1)
                new_name = stdscr.getstr(5, 12).decode('utf-8')
                curses.curs_set(0)
                curses.noecho()
                if new_name.strip():
                    PROGRAM_NAME = new_name.strip()
                    save_config()
            elif selected == 1:
                curses.echo()
                stdscr.addstr(6, 2, "New subtitle: ")
                curses.curs_set(1)
                new_sub = stdscr.getstr(6, 16).decode('utf-8')
                curses.curs_set(0)
                curses.noecho()
                if new_sub.strip():
                    SUBTITLE = new_sub.strip()
                    save_config()
            elif selected == 2:
                color_menu(stdscr)
            elif selected == 3:
                install_menu(stdscr)
        
        elif ord('1') <= key <= ord('9'):
            idx = key - ord('1')
            if idx < len(options):
                selected = idx

def check_installed():
    launcher_cmd = Path.home() / "bin" / "launcher"
    if launcher_cmd.exists():
        if launcher_cmd.is_symlink():
            target = launcher_cmd.resolve()
            if target == SCRIPT_DIR / "launcher.py":
                return "symlink"
        try:
            content = launcher_cmd.read_text()
            if str(SCRIPT_DIR / "launcher.py") in content:
                return "wrapper"
        except:
            pass
    bashrc = Path.home() / ".bashrc"
    if bashrc.exists():
        content = bashrc.read_text()
        if str(SCRIPT_DIR) in content and "launcher" in content.lower():
            return "path"
    return None


def do_install(option):
    bin_dir = Path.home() / "bin"
    symlink = bin_dir / "launcher"
    bashrc_path = Path.home() / ".bashrc"
    
    if option == 1:
        try:
            bin_dir.mkdir(exist_ok=True)
        except PermissionError:
            return "mkdir_failed"
        
        try:
            import os
            wrapper_path = bin_dir / "launcher"
            content = f'''#!/bin/sh
exec python3 "{SCRIPT_DIR / "launcher.py"}" "$@"
'''
            with open(wrapper_path, 'w') as f:
                f.write(content)
            os.chmod(str(wrapper_path), 0o755)
        except (PermissionError, OSError) as e:
            return "write_failed"
        
        path_line = 'export PATH="$HOME/bin:$PATH"'
        try:
            if bashrc_path.exists():
                content = bashrc_path.read_text()
                if path_line not in content:
                    with bashrc_path.open('a') as f:
                        f.write(f"\n{path_line}\n")
            else:
                with bashrc_path.open('w') as f:
                    f.write(f"{path_line}\n")
        except PermissionError:
            return "bashrc_failed"
        
        return "success"
    
    elif option == 2:
        path_line = f'export PATH="$PATH:{SCRIPT_DIR}"'
        try:
            if bashrc_path.exists():
                content = bashrc_path.read_text()
                if path_line not in content:
                    with bashrc_path.open('a') as f:
                        f.write(f"\n{path_line}\n")
            else:
                with bashrc_path.open('w') as f:
                    f.write(f"{path_line}\n")
        except PermissionError:
            return "bashrc_failed"
        
        return "success"
    
    elif option == 3:
        if symlink.exists():
            try:
                symlink.unlink()
            except (PermissionError, OSError):
                return "unlink_failed"
        
        return "success"
    
    return "error"


def install_menu(stdscr):
    stdscr.keypad(True)
    selected = 0
    options = ["Install 'launcher' command (Recommended)", "Add folder to PATH", "Uninstall"]
    
    while True:
        h, w = stdscr.getmaxyx()
        if h < 15 or w < 50:
            stdscr.clear()
            stdscr.addstr(0, 0, "Terminal too small (need 50x15)")
            stdscr.refresh()
            stdscr.getch()
            return
        
        stdscr.clear()
        
        try:
            stdscr.attron(curses.color_pair(1))
            stdscr.addstr(0, 0, "Install Command".center(min(w, 50)))
            stdscr.attroff(curses.color_pair(1))
        except curses.error:
            pass
        
        stdscr.addstr(2, 0, "─" * min(w, 40))
        
        status = check_installed()
        if status:
            if status in ("symlink", "wrapper"):
                status_text = "Status: 'launcher' command is installed"
            else:
                status_text = "Status: folder in PATH"
            try:
                stdscr.addstr(3, 2, status_text)
            except curses.error:
                pass
        
        for i, opt in enumerate(options):
            try:
                if i == selected:
                    stdscr.attron(curses.color_pair(4))
                stdscr.addstr(4 + i, 2, f"{i+1}. {opt}")
                if i == selected:
                    stdscr.attroff(curses.color_pair(4))
            except curses.error:
                pass
        
        try:
            stdscr.addstr(4 + len(options), 0, "─" * min(w, 40))
            stdscr.addstr(4 + len(options) + 1, 2, "Enter Install  q Back")
        except curses.error:
            pass
        
        stdscr.refresh()
        key = stdscr.getch()
        
        if key == ord('q'):
            break
        
        if key == curses.KEY_UP and selected > 0:
            selected -= 1
        elif key == curses.KEY_DOWN and selected < len(options) - 1:
            selected += 1
        elif key in (10, curses.KEY_ENTER, ord(' ')):
            result = do_install(selected + 1)
            stdscr.clear()
            try:
                if result == "success":
                    stdscr.addstr(4, 2, "Installation complete!")
                    stdscr.addstr(6, 2, "Restart terminal or run: source ~/.bashrc")
                elif result == "mkdir_failed":
                    stdscr.addstr(4, 2, "Error: Cannot create ~/bin directory.")
                    stdscr.addstr(5, 2, "Try manually: mkdir ~/bin")
                elif result == "symlink_failed":
                    stdscr.addstr(4, 2, "Error: Cannot create symlink.")
                    stdscr.addstr(5, 2, "Try: ln -s ~/path/to/launcher.py ~/bin/launcher")
                elif result == "bashrc_failed":
                    stdscr.addstr(4, 2, "Warning: Could not update ~/.bashrc")
                    stdscr.addstr(5, 2, "Manually add: export PATH=\"$HOME/bin:$PATH\"")
                elif result == "unlink_failed":
                    stdscr.addstr(4, 2, "Error: Cannot remove symlink.")
                else:
                    stdscr.addstr(4, 2, "Installation failed or already done.")
            except curses.error:
                pass
            stdscr.addstr(8, 2, "Press any key...")
            stdscr.refresh()
            stdscr.getch()
        
        elif ord('1') <= key <= ord('9'):
            idx = key - ord('1')
            if idx < len(options):
                selected = idx


def about_menu(stdscr):
    stdscr.keypad(True)
    while True:
        h, w = stdscr.getmaxyx()
        if h < 10 or w < 40:
            stdscr.clear()
            stdscr.addstr(0, 0, "Terminal too small")
            stdscr.refresh()
            stdscr.getch()
            return
        
        stdscr.clear()
        
        try:
            stdscr.attron(curses.color_pair(1))
            stdscr.addstr(0, 0, f"About {PROGRAM_NAME}".center(min(w, 60)))
            stdscr.attroff(curses.color_pair(1))
        except curses.error:
            pass
        
        stdscr.addstr(2, 0, "─" * min(w, 60))
        
        lines = [
            PROGRAM_NAME,
            "Version 1.0",
            "",
            "A launcher for TUI Inventory apps.",
            "Scan subfolders for inventory.py files",
            "and launch directly into them.",
            "",
            "Press q to return",
        ]
        
        for i, line in enumerate(lines):
            try:
                stdscr.addstr(4 + i, 0, line.center(min(w, 60)))
            except curses.error:
                pass
        
        stdscr.refresh()
        key = stdscr.getch()
        
        if key == ord('q'):
            break

def create_new_inventory(stdscr):
    global inventories
    
    h, w = stdscr.getmaxyx()
    if h < 10 or w < 40:
        stdscr.clear()
        stdscr.addstr(0, 0, "Terminal too small")
        stdscr.refresh()
        stdscr.getch()
        return
    
    stdscr.clear()
    
    try:
        stdscr.attron(curses.color_pair(1))
        stdscr.addstr(0, 0, "Create New Inventory".center(min(w, 60)))
        stdscr.attroff(curses.color_pair(1))
    except curses.error:
        pass
    
    stdscr.addstr(2, 0, "─" * min(w, 40))
    stdscr.addstr(4, 2, "Enter name for new inventory: ")
    prompt_len = len("Enter name for new inventory: ")
    
    curses.echo()
    curses.curs_set(1)
    
    name = stdscr.getstr(4, 2 + prompt_len).decode('utf-8')
    
    curses.curs_set(0)
    curses.noecho()
    
    if not name.strip():
        return
    
    folder_name = name.strip()
    folder = SCRIPT_DIR / folder_name
    
    if folder.exists():
        stdscr.addstr(6, 2, "Folder already exists! Press any key...")
        stdscr.refresh()
        stdscr.getch()
        return
    
    try:
        folder.mkdir()
    except PermissionError:
        stdscr.addstr(6, 2, "Error: Cannot create folder. Press any key...")
        stdscr.refresh()
        stdscr.getch()
        return
    
    template_py = SCRIPT_DIR / "inventory_template.py"
    template_about = SCRIPT_DIR / "AboutTemplate"
    template_about_default = SCRIPT_DIR / "AboutDefaultTemplate"
    template_config = SCRIPT_DIR / "inventory_config_template.json"
    
    try:
        if template_py.exists():
            shutil.copy(template_py, folder / "inventory.py")
        if template_about.exists():
            shutil.copy(template_about, folder / "About")
        if template_about_default.exists():
            shutil.copy(template_about_default, folder / "AboutDefault")
        if template_config.exists():
            import json
            with template_config.open('r', encoding='utf-8') as f:
                config = json.load(f)
            config['program_name'] = name.strip()
            with (folder / "inventory_config.json").open('w', encoding='utf-8') as f:
                json.dump(config, f, indent=2)
    except Exception as e:
        stdscr.addstr(6, 2, f"Error creating files: {e}. Press any key...")
        stdscr.refresh()
        stdscr.getch()
        return
    
    scan_inventories()
    
    for i, inv in enumerate(inventories):
        if inv['name'] == name.strip():
            selected_idx = i
            break

def delete_inventory(stdscr):
    global inventories, selected_idx
    
    stdscr.keypad(True)
    
    if not inventories or selected_idx >= len(inventories):
        return
    
    inv = inventories[selected_idx]
    name = inv['name']
    folder = inv['folder']
    
    h, w = stdscr.getmaxyx()
    stdscr.clear()
    
    try:
        stdscr.attron(curses.color_pair(1))
        stdscr.addstr(0, 0, "Delete Inventory".center(min(w, 60)))
        stdscr.attroff(curses.color_pair(1))
    except curses.error:
        pass
    
    stdscr.addstr(2, 0, "─" * min(w, 40))
    stdscr.addstr(4, 2, f"Delete '{name}'?")
    stdscr.addstr(5, 2, "This will permanently delete the folder and all data.")
    stdscr.addstr(7, 2, "Type 'yes' to confirm: ")
    prompt_len = len("Type 'yes' to confirm: ")
    
    curses.echo()
    curses.curs_set(1)
    
    confirm = stdscr.getstr(7, 2 + prompt_len).decode('utf-8')
    
    curses.curs_set(0)
    curses.noecho()
    
    if confirm.strip().lower() != 'yes':
        stdscr.addstr(9, 2, "Cancelled. Press any key...")
        stdscr.refresh()
        stdscr.getch()
        return
    
    try:
        shutil.rmtree(folder)
    except PermissionError:
        stdscr.addstr(9, 2, "Error: Cannot delete folder. Press any key...")
        stdscr.refresh()
        stdscr.getch()
        return
    except Exception as e:
        stdscr.addstr(9, 2, f"Error: {e}. Press any key...")
        stdscr.refresh()
        stdscr.getch()
        return
    
    scan_inventories()
    selected_idx = min(selected_idx, max(0, len(inventories) - 1))
    
    stdscr.clear()
    stdscr.addstr(4, 2, "Deleted! Press any key...")
    stdscr.refresh()
    stdscr.getch()

def main(stdscr):
    global selected_idx
    
    curses.curs_set(0)
    stdscr.keypad(True)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, THEME_COLOR, -1)
    curses.init_pair(2, curses.COLOR_YELLOW, -1)
    curses.init_pair(3, curses.COLOR_RED, -1)
    curses.init_pair(4, curses.COLOR_GREEN, -1)
    
    load_config()
    scan_inventories()
    if not inventories:
        selected_idx = 0
    else:
        selected_idx = min(selected_idx, len(inventories) - 1)
    
    while True:
        draw_menu(stdscr, selected_idx)
        stdscr.refresh()
        
        key = stdscr.getch()
        
        if key == curses.KEY_RESIZE:
            stdscr.clear()
            stdscr.refresh()
            continue
        
        if key == ord('q'):
            break
        
        if key == curses.KEY_UP and inventories and selected_idx > 0:
            selected_idx -= 1
        
        elif key == curses.KEY_DOWN and inventories and selected_idx < len(inventories) - 1:
            selected_idx += 1
        
        elif key in (10, curses.KEY_ENTER, ord(' ')):
            if inventories:
                folder = inventories[selected_idx]['folder']
                inventory_py = folder / "inventory.py"
                
                stdscr.clear()
                stdscr.addstr(0, 0, f"Launching {inventories[selected_idx]['name']}...".center(min(stdscr.getmaxyx()[1], 60)))
                stdscr.refresh()
                curses.endwin()
                
                subprocess.run([sys.executable, str(inventory_py)], cwd=str(folder))
                
                scan_inventories()
                selected_idx = min(selected_idx, max(0, len(inventories) - 1))
        
        elif key == ord('a'):
            create_new_inventory(stdscr)
            selected_idx = min(selected_idx, max(0, len(inventories) - 1))
        
        elif key == ord('d'):
            delete_inventory(stdscr)
        
        elif key == ord('r'):
            scan_inventories()
            selected_idx = min(selected_idx, max(0, len(inventories) - 1))
        
        elif key == ord('c'):
            config_menu(stdscr)
            curses.init_pair(1, THEME_COLOR, -1)
        
        elif key == ord('h') or key == ord('?'):
            about_menu(stdscr)

if __name__ == "__main__":
    if not sys.stdin.isatty():
        print("This program must be run in a terminal.")
        sys.exit(1)
    curses.wrapper(main)