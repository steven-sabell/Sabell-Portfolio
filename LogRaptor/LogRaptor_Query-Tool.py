import os
import csv
import json
import tkinter as tk
import sys
import os
from tkinter import filedialog, messagebox, simpledialog, ttk
import threading
import time
import PIL
from PIL import Image, ImageTk
from collections import defaultdict
from tkcalendar import DateEntry
from datetime import datetime

CONFIG_FILE = "log_searcher_config.json"

def extract_date_from_filename(filename):
    import re
    try:
        # Extracts date from pattern like 2025.04.29
        match = re.search(r"(\d{4})[.-](\d{2})[.-](\d{2})", filename)
        if match:
            return datetime.strptime("-".join(match.groups()), "%Y-%m-%d")
    except:
        pass
    return None


# Search function
def search_logs(folder_entries, keywords, excluded_keywords, start_date, end_date, match_all=False, exact_match=False, case_sensitive=False, progress_callback=None):
    results = []
    valid_extensions = ('.txt', '.log')
    total_files = 0
    counted_files = 0

    for label, folder_path in folder_entries:
        for root, dirs, files in os.walk(folder_path):
            total_files += len([f for f in files if f.lower().endswith(valid_extensions)])

    for label, folder_path in folder_entries:
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                if file.lower().endswith(valid_extensions):
                    file_date = extract_date_from_filename(file)
                    if file_date:
                        if file_date < start_date or file_date > end_date:
                            continue  # Skip files outside the date range

                    file_path = os.path.join(root, file)
                    counted_files += 1
                    if progress_callback:
                        progress_callback(counted_files, total_files)
                    try:
                        with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                            lines = f.readlines()
                            for line in lines:
                                
                                line_to_check = line if case_sensitive else line.lower()

                                # Skip line if it contains any excluded keywords
                                skip_line = False
                                for ex_kw in excluded_keywords:
                                    ex_kw_check = ex_kw if case_sensitive else ex_kw.lower()
                                    if ex_kw_check in line_to_check:
                                        skip_line = True
                                        break

                                if skip_line:
                                    continue  # Go to next line
    

                                matches = []
                                for keyword in keywords:
                                    line_to_check = line if case_sensitive else line.lower()
                                    kw_to_check = keyword if case_sensitive else keyword.lower()

                                    if exact_match:
                                        match = kw_to_check in line_to_check.split()
                                    else:
                                        match = kw_to_check in line_to_check

                                    matches.append(match)

                                if (match_all and all(matches)) or (not match_all and any(matches)):
                                    matched_keyword = keywords[matches.index(True)] if True in matches else ""
                                    results.append([label, matched_keyword, file, line.strip(), file_path])
                                    break
                    except Exception as e:
                        print(f"Could not read {file_path}: {e}")

    return results

class LogSearcherApp:
    def __init__(self, master):
        self.master = master
        master.title("LogRaptor - Query Tool")

        self.style = ttk.Style()
        self.set_theme("light")

        self.folder_entries = []
        self.results = []
        self.sort_directions = {}
        self.tree_data = {}  # To store full line and file path for preview rows

        self.load_config()

        self.folder_frame = tk.LabelFrame(master, text="Log Folder(s)")
        self.folder_frame.pack(fill="x", padx=10, pady=5)

        self.settings_frame = tk.LabelFrame(master, text="Search Settings")
        self.settings_frame.pack(fill="x", padx=10, pady=5)

        self.output_frame = tk.LabelFrame(master, text="Output")
        self.output_frame.pack(fill="x", padx=10, pady=5)

        self.action_frame = tk.Frame(master)
        self.action_frame.pack(pady=10)

        self.folder_listbox = tk.Listbox(self.folder_frame, height=6)
        self.folder_listbox.pack(side="left", fill="x", expand=True, padx=5, pady=5)

        button_frame = tk.Frame(self.folder_frame)
        button_frame.pack(side="right", padx=5)
        
        self.add_folder_button = tk.Button(button_frame, text="+ Add Folder", command=self.add_folder)
        self.add_folder_button.pack(fill="x")
        
        self.remove_folder_button = tk.Button(button_frame, text="Remove Selected", command=self.remove_selected_folder)
        self.remove_folder_button.pack(fill="x", pady=2)
        
        self.clear_all_folders_button = tk.Button(button_frame, text="Clear All", command=self.clear_all_folders)
        self.clear_all_folders_button.pack(fill="x")

        self.keywords_label = tk.Label(self.settings_frame, text="Keywords (comma-separated):")
        self.keywords_label.grid(row=0, column=0, sticky="w", padx=5, pady=2)
        self.keywords_entry = tk.Entry(self.settings_frame, width=50)
        self.keywords_entry.grid(row=0, column=1, padx=5, pady=2)
        
        self.exclude_label = tk.Label(self.settings_frame, text="Exclude (optional):")
        self.exclude_label.grid(row=1, column=0, sticky="w", padx=5, pady=2)
        self.exclude_entry = tk.Entry(self.settings_frame, width=50)
        self.exclude_entry.grid(row=1, column=1, padx=5, pady=2)

        self.match_type = tk.StringVar(value="any")
        self.contains_mode = tk.BooleanVar(value=True)
        self.case_sensitive = tk.BooleanVar(value=False)
        self.dark_mode = tk.BooleanVar(value=False)
        
        self.active_map_filter = None
        self.active_keyword_filter = None
        
        self.map_filter_var = tk.StringVar(value="All")
        self.keyword_filter_var = tk.StringVar(value="All")

        tk.Radiobutton(self.settings_frame, text="Match ANY", variable=self.match_type, value="any").grid(row=2, column=0, sticky="w", padx=5)
        tk.Radiobutton(self.settings_frame, text="Match ALL", variable=self.match_type, value="all").grid(row=2, column=1, sticky="w")
        tk.Checkbutton(self.settings_frame, text="Exact Match (whole word)", variable=self.contains_mode, onvalue=False, offvalue=True).grid(row=3, column=0, sticky="w", padx=5)
        tk.Checkbutton(self.settings_frame, text="Case Sensitive", variable=self.case_sensitive).grid(row=3, column=1, sticky="w")
        
        
        # --- Additional Filters ---
        filter_frame = tk.LabelFrame(master, text="Additional Filters")
        filter_frame.pack(fill="x", padx=10, pady=(5, 0))

        tk.Label(filter_frame, text="Start Date:").grid(row=0, column=0, padx=(5, 2), pady=5, sticky="e")
        self.start_date = DateEntry(filter_frame, width=12, background="darkblue",
                                    foreground="white", borderwidth=2, date_pattern='yyyy-mm-dd')
        self.start_date.grid(row=0, column=1, padx=(0, 15), pady=5)

        tk.Label(filter_frame, text="End Date:").grid(row=0, column=2, padx=(5, 2), pady=5, sticky="e")
        self.end_date = DateEntry(filter_frame, width=12, background="darkblue",
                                  foreground="white", borderwidth=2, date_pattern='yyyy-mm-dd')
        self.end_date.grid(row=0, column=3, padx=(0, 15), pady=5)

        tk.Label(filter_frame, text="Filter Results:").grid(row=0, column=4, padx=(5, 2), pady=5, sticky="e")
        self.filter_entry = tk.Entry(filter_frame, width=30)
        self.filter_entry.grid(row=0, column=5, padx=(0, 5), pady=5)
        
        self.clear_filters_button = tk.Button(
            filter_frame,
            text="Clear Filters",
            command=self.clear_all_filters
        )
        self.clear_filters_button.grid(row=0, column=6, padx=(10, 0), pady=5)
        
        
        self.filter_entry.bind("<KeyRelease>", lambda e: self.apply_filter_to_tree())

        #tk.Checkbutton(self.settings_frame, text="Dark Mode", variable=self.dark_mode, command=self.toggle_theme).grid(row=4, column=0, sticky="w", padx=5, pady=2)

        self.include_full_path = tk.BooleanVar(value=True)
        tk.Checkbutton(self.output_frame, text="Include full file path in CSV", variable=self.include_full_path).pack(anchor="w", padx=5)

        self.search_button = tk.Button(self.action_frame, text="Search", command=self.run_search_thread)
        self.search_button.grid(row=0, column=0, padx=10)

        self.export_button = tk.Button(self.action_frame, text="Export to CSV", command=self.export_csv, state=tk.DISABLED)
        self.export_button.grid(row=0, column=1, padx=10)

        self.reset_button = tk.Button(self.action_frame, text="Reset", command=self.reset_app)
        self.reset_button.grid(row=0, column=2, padx=10)

        self.progress = ttk.Progressbar(master, mode="determinate")
        self.progress.pack(fill="x", padx=10, pady=(0, 5))

        self.results_label = tk.Label(master, text="")
        self.results_label.pack()

        self.preview_frame = tk.Frame(master)
        self.preview_frame.pack(fill="both", expand=True, padx=10, pady=5)
        columns = ("Source", "Keyword", "Filename", "Matching Line")
        self.tree = ttk.Treeview(self.preview_frame, columns=columns, show="headings")
        for col in columns:
            self.tree.heading("Source", text="Source", command=lambda: self.sort_treeview("Source"))
            self.tree.column("Source", width=120, anchor="w")

            self.tree.heading("Keyword", text="Keyword", command=lambda: self.sort_treeview("Keyword"))
            self.tree.column("Keyword", width=100, anchor="w")

            self.tree.heading("Filename", text="Filename", command=lambda: self.sort_treeview("Filename"))
            self.tree.column("Filename", width=200, anchor="w")

            self.tree.heading("Matching Line", text="Matching Line", command=lambda: self.sort_treeview("Matching Line"))
            self.tree.column("Matching Line", width=450, anchor="w")

        self.tree.pack(side="left", fill="both", expand=True)
        self.tree.bind("<Configure>", lambda e: self.master.after(10, self.place_map_filter_button))
        
        # Add filter icon/button for Source
        self.map_filter_button = tk.Button(
            self.preview_frame,
            text="🔽",
            command=self.show_map_filter_menu,
            font=("Arial", 8),
            width=2
        )
        
        # Add filter icon/button for Keyword
        self.keyword_filter_button = tk.Button(
            self.preview_frame,
            text="🔽",
            command=self.show_keyword_filter_menu,
            font=("Arial", 8),
            width=2
        )

        
        self.last_map_col_width = 0
        self.master.after(200, self.monitor_column_width)

        self.master.after(100, self.place_map_filter_button)
        self.master.after(100, self.place_keyword_filter_button)
        
        self.tree.bind("<Double-1>", self.on_row_double_click)
        scrollbar = ttk.Scrollbar(self.preview_frame, orient="vertical", command=self.tree.yview)
        scrollbar.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.analytics_label = tk.Label(master, text="")
        self.analytics_label.pack(pady=(0, 10))

        self.update_folder_listbox()
        
    def filter_by_map_mode(self, mode):
        self.active_map_filter = mode
        self.apply_filter_to_tree()

    def on_row_double_click(self, event):
        selected_item = self.tree.selection()
        if selected_item:
            item_id = selected_item[0]
            data = self.tree_data.get(item_id)
            if data:
                label, keyword, filename, full_line, full_path = data

                popup = tk.Toplevel()
                popup.title("Full Line Preview")
                popup.geometry("600x200")
                tk.Label(popup, text="Matching Line:").pack(pady=5)
                text = tk.Text(popup, wrap="word", height=6)
                text.insert("1.0", full_line)
                
                # Highlight matching keyword in the line
                text.tag_config("highlight", background="#4682B4", foreground="white")

                if self.keywords_entry.get():
                    keywords = [k.strip() for k in self.keywords_entry.get().split(",") if k.strip()]
                    for keyword in keywords:
                        idx = "1.0"
                        while True:
                            idx = text.search(keyword, idx, nocase=True, stopindex="end")
                            if not idx:
                                break
                            end_idx = f"{idx}+{len(keyword)}c"
                            text.tag_add("highlight", idx, end_idx)
                            idx = end_idx

                
                text.config(state="disabled")
                text.pack(fill="both", expand=True, padx=10, pady=5)

                button_frame = tk.Frame(popup)
                button_frame.pack(pady=5)

                def open_file():
                    if os.path.exists(full_path):
                        os.startfile(full_path)
                
                def copy_line():
                    self.master.clipboard_clear()
                    self.master.clipboard_append(full_line)
                    self.master.update()  # keeps clipboard data when window closes
                    
                tk.Button(button_frame, text="Copy to Clipboard", command=copy_line).pack(side="left", padx=5)
                tk.Button(button_frame, text="Open Log File", command=open_file).pack(side="left", padx=5)
                tk.Button(button_frame, text="OK", command=popup.destroy).pack(side="right", padx=5)

    def sort_treeview(self, col):
        data = [(self.tree.set(child, col), child) for child in self.tree.get_children()]
        direction = self.sort_directions.get(col, False)
        data.sort(reverse=direction)
        for index, (val, child) in enumerate(data):
            self.tree.move(child, '', index)
        self.sort_directions[col] = not direction

    def set_theme(self, theme):
        if theme == "dark":
            self.style.theme_use('alt')
            self.master.configure(bg="#2e2e2e")
        else:
            self.style.theme_use('default')
            self.master.configure(bg="#f0f0f0")

    def toggle_theme(self):
        self.set_theme("dark" if self.dark_mode.get() else "light")

    def add_folder(self):
        nickname = simpledialog.askstring(
            "Add Log Source",
            "Enter a nickname for the source of these log files.\n\n"
            "It is recommended to use nicknames if you plan on querying multiple folders from multiple log sources.",
            parent=self.master
        )

        if not nickname:
            return  # Cancelled

        folder = filedialog.askdirectory(title="Select Log Folder")
        if folder:
            self.folder_entries.append((nickname, folder))
            self.update_folder_listbox()
            self.save_config()

    def remove_selected_folder(self):
        selected = self.folder_listbox.curselection()
        if selected:
            index = selected[0]
            del self.folder_entries[index]
            self.update_folder_listbox()
            self.save_config()
            
    def clear_all_folders(self):
        if messagebox.askyesno("Clear All Folders", "Are you sure you want to remove all folders?"):
            self.folder_entries.clear()
            self.update_folder_listbox()
            self.save_config()

    def update_folder_listbox(self):
        self.folder_listbox.delete(0, tk.END)
        for label, path in self.folder_entries:
            self.folder_listbox.insert(tk.END, f"{label} --> {path}")

    def reset_app(self):
        self.results = []
        self.tree_data.clear()
        self.tree.delete(*self.tree.get_children())
        self.keywords_entry.delete(0, tk.END)
        self.exclude_entry.delete(0, tk.END)
        self.results_label.config(text="")
        self.analytics_label.config(text="")
        self.match_type.set("any")
        self.contains_mode.set(True)
        self.case_sensitive.set(False)
        self.include_full_path.set(True)
        self.export_button.config(state=tk.DISABLED)
        self.progress['value'] = 0
        if os.path.exists(CONFIG_FILE):
            os.remove(CONFIG_FILE)

    def run_search_thread(self):
        thread = threading.Thread(target=self.run_search)
        thread.start()

    def run_search(self):
        if not self.folder_entries:
            messagebox.showwarning("No Folder", "Please select at least one folder.")
            return

        keywords = [kw.strip() for kw in self.keywords_entry.get().split(',') if kw.strip()]
        excluded_keywords = [kw.strip() for kw in self.exclude_entry.get().split(',') if kw.strip()]

        if not keywords:
            messagebox.showwarning("No Keywords", "Please enter at least one keyword.")
            return

        def update_progress(current, total):
            self.progress["maximum"] = total
            self.progress["value"] = current

        start_date = datetime.strptime(self.start_date.get(), "%Y-%m-%d")
        end_date = datetime.strptime(self.end_date.get(), "%Y-%m-%d")

        self.results = search_logs(
            folder_entries=self.folder_entries,
            keywords=keywords,
            excluded_keywords=excluded_keywords,
            start_date=start_date,
            end_date=end_date,
            match_all=(self.match_type.get() == "all"),
            exact_match=not self.contains_mode.get(),
            case_sensitive=self.case_sensitive.get(),
            progress_callback=update_progress
        )

        self.tree.delete(*self.tree.get_children())
        self.tree_data.clear()
        for row in self.results:
            label, keyword, filename, line, full_path = row
            item_id = self.tree.insert("", "end", values=(label, keyword, filename, line))
            self.tree_data[item_id] = (label, keyword, filename, line, full_path)

        summary = defaultdict(int)
        for r in self.results:
            summary[r[0]] += 1

        summary_text = f"\nTotal Matches: {len(self.results)}\n"
        for k, v in summary.items():
            summary_text += f"{k}: {v} match(es)\n"

        self.analytics_label.config(text=summary_text)

        if self.results:
            self.results_label.config(text=f"✅ Found {len(self.results)} matching entries.")
            self.export_button.config(state=tk.NORMAL)
        else:
            self.results_label.config(text="⚠️ No matches found.")
            self.export_button.config(state=tk.DISABLED)

        self.progress["value"] = 0
        self.master.after(100, self.place_map_filter_button)

    def export_csv(self):
        if not self.results:
            messagebox.showwarning("No Results", "No results to export.")
            return

        file_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if file_path:
            try:
                with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(["Source", "Keyword", "Filename", "Matching Line", "Full Path"])
                    for row in self.results:
                        label, keyword, filename, line, full_path = row
                        full_path_col = full_path if self.include_full_path.get() else ""
                        writer.writerow([label, keyword, filename, line, full_path_col])
                messagebox.showinfo("Export Successful", f"Results exported to {file_path}")
                os.startfile(os.path.dirname(file_path))
            except Exception as e:
                messagebox.showerror("Export Failed", f"Failed to save CSV: {e}")

    def apply_filter_to_tree(self):
        filter_text = self.filter_entry.get().lower()

        # Clear the tree
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Re-add rows that match filter
        for item_id, values in list(self.tree_data.items()):
            row_text = " ".join(values).lower()
            label = values[0]
            keyword = values[1]
            if (
                filter_text in row_text and
                (self.active_map_filter is None or label == self.active_map_filter) and
                (self.active_keyword_filter is None or keyword == self.active_keyword_filter)
            ):
                self.tree.insert("", "end", values=values[:4])
                # Do NOT update self.tree_data — it’s already complete


    def clear_all_filters(self):
        self.filter_entry.delete(0, tk.END)
        self.active_map_filter = None
        self.active_keyword_filter = None
        self.apply_filter_to_tree()
        
        self.map_filter_var.set("All")
        self.keyword_filter_var.set("All")

    def show_map_filter_menu(self):
        map_modes = sorted(set(row[0] for row in self.results))
        menu = tk.Menu(self.master, tearoff=0)

        self.map_filter_var.set(self.active_map_filter or "All")

        menu.add_radiobutton(
            label="All",
            command=lambda: self.filter_by_map_mode(None),
            variable=self.map_filter_var,
            value="All"
        )

        for mode in map_modes:
            menu.add_radiobutton(
                label=mode,
                command=lambda m=mode: self.filter_by_map_mode(m),
                variable=self.map_filter_var,
                value=mode
            )

        x = self.map_filter_button.winfo_rootx()
        y = self.map_filter_button.winfo_rooty() + self.map_filter_button.winfo_height()
        menu.tk_popup(x, y)


    def show_keyword_filter_menu(self):
        keywords = sorted(set(row[1] for row in self.results))
        menu = tk.Menu(self.master, tearoff=0)

        self.keyword_filter_var.set(self.active_keyword_filter or "All")

        menu.add_radiobutton(
            label="All",
            command=lambda: self.filter_by_keyword(None),
            variable=self.keyword_filter_var,
            value="All"
        )

        for kw in keywords:
            menu.add_radiobutton(
                label=kw,
                command=lambda k=kw: self.filter_by_keyword(k),
                variable=self.keyword_filter_var,
                value=kw
            )

        x = self.keyword_filter_button.winfo_rootx()
        y = self.keyword_filter_button.winfo_rooty() + self.keyword_filter_button.winfo_height()
        menu.tk_popup(x, y)


    def filter_by_keyword(self, keyword):
        self.active_keyword_filter = keyword
        self.apply_filter_to_tree()

    def place_map_filter_button(self):
        try:
            col_index = self.tree["columns"].index("Source")  # Get index of the column
            col_bbox = self.tree.bbox(self.tree.get_children()[0], f"#{col_index + 1}")  # Use first row as reference

            if col_bbox:
                x = col_bbox[0] + col_bbox[2] - 20  # right edge of the column
                y = col_bbox[1] - 25  # move above the row, toward header
                self.map_filter_button.place(x=x, y=y)
                self.map_filter_button.lift()
        except IndexError:
            pass  # Tree might be empty — skip placement until there are results
        


    def place_keyword_filter_button(self):
        try:
            col_index = self.tree["columns"].index("Keyword")
            col_bbox = self.tree.bbox(self.tree.get_children()[0], f"#{col_index + 1}")
            if col_bbox:
                x = col_bbox[0] + col_bbox[2] - 20
                y = col_bbox[1] - 25
                self.keyword_filter_button.place(x=x, y=y)
                self.keyword_filter_button.lift()
        except IndexError:
            pass


    def monitor_column_width(self):
        try:
            col_index = self.tree["columns"].index("Source")
            first_row = self.tree.get_children()[0]
            col_bbox = self.tree.bbox(first_row, f"#{col_index + 1}")
            if col_bbox:
                current_width = col_bbox[2]
                if current_width != self.last_map_col_width:
                    self.last_map_col_width = current_width
                    self.place_map_filter_button()
        except IndexError:
            pass  # Tree may be empty

        self.master.after(200, self.monitor_column_width)
        
        try:
            col_index_kw = self.tree["columns"].index("Keyword")
            first_row = self.tree.get_children()[0]
            col_bbox_kw = self.tree.bbox(first_row, f"#{col_index_kw + 1}")
            if col_bbox_kw:
                self.place_keyword_filter_button()
        except IndexError:
            pass
                

    def save_config(self):
        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump({"last_folders": self.folder_entries}, f)
        except:
            pass

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    data = json.load(f)
                    if "last_folders" in data:
                        self.folder_entries = data["last_folders"]
            except:
                pass

if __name__ == "__main__":
    import tkinter as tk
    from PIL import Image, ImageTk

# === Splash Screen ===
splash = tk.Tk()
splash.overrideredirect(True)  # Remove window borders

# Determine base path for bundled or dev mode
if getattr(sys, 'frozen', False):
    base_path = sys._MEIPASS
else:
    base_path = os.path.abspath(".")

image_path = os.path.join(base_path, "LogRaptor_Splash_600.png")
splash_image = Image.open(image_path)
splash_photo = ImageTk.PhotoImage(splash_image)

# Now use image size for window
splash.geometry(f"{splash_image.width}x{splash_image.height}+400+150")

canvas = tk.Canvas(splash, width=splash_image.width, height=splash_image.height, highlightthickness=0)
canvas.pack()
canvas.create_image(0, 0, anchor="nw", image=splash_photo)


def start_main_app():
    try:
        splash.destroy()
        root = tk.Tk()

        # Detect icon location
        if getattr(sys, 'frozen', False):
            base_path = sys._MEIPASS
        else:
            base_path = os.path.abspath(".")

        icon_path = os.path.join(base_path, "lograptor.ico")
        root.iconbitmap(icon_path)

        root.title("LogRaptor - Query Tool")
        app = LogSearcherApp(root)
        root.geometry("800x700")
        root.mainloop()

    except Exception as e:
        import traceback
        with open("lograptor_error.txt", "w") as f:
            f.write("Unhandled error during startup:\n\n")
            traceback.print_exc(file=f)


splash.after(2500, start_main_app)  # Show splash for 2.5 seconds
splash.mainloop()
