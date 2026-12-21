from member_popup import render_members
import csv
import ctypes as C
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox

BASE = Path(__file__).resolve().parent
with (BASE / "states.csv").open(encoding="utf-8-sig", newline="") as f:
    ROWS = list(csv.DictReader(f))
if len(ROWS) != 50:
    raise ValueError("states.csv must contain 50 states")

BIRDS = {r["state"]: r for r in csv.DictReader((BASE / "bird_images.csv").read_text(encoding="utf-8-sig").splitlines())} if (BASE / "bird_images.csv").exists() else {}
class Startup(C.Structure):
    _fields_ = [("version", C.c_uint), ("debug", C.c_void_p), ("no_thread", C.c_int), ("no_codecs", C.c_int)]
class Rect(C.Structure): _fields_ = [(n, C.c_int) for n in ("x", "y", "width", "height")]
class Bits(C.Structure): _fields_ = [("width", C.c_uint), ("height", C.c_uint), ("stride", C.c_int), ("format", C.c_int), ("scan", C.c_void_p), ("reserved", C.c_size_t)]
G = C.WinDLL("gdiplus")
G.GdiplusStartup.argtypes = [C.POINTER(C.c_size_t), C.POINTER(Startup), C.c_void_p]
G.GdiplusShutdown.argtypes = [C.c_size_t]
G.GdipLoadImageFromFile.argtypes = [C.c_wchar_p, C.POINTER(C.c_void_p)]
G.GdipGetImageWidth.argtypes = G.GdipGetImageHeight.argtypes = [C.c_void_p, C.POINTER(C.c_uint)]
G.GdipBitmapLockBits.argtypes = [C.c_void_p, C.POINTER(Rect), C.c_uint, C.c_int, C.POINTER(Bits)]
G.GdipBitmapUnlockBits.argtypes = [C.c_void_p, C.POINTER(Bits)]
G.GdipDisposeImage.argtypes = [C.c_void_p]

def photo_from_file(path):
    token = C.c_size_t()
    if G.GdiplusStartup(C.byref(token), C.byref(Startup(1, None, 0, 0)), None): raise RuntimeError("Image reader failed")
    image = C.c_void_p()
    try:
        if G.GdipLoadImageFromFile(str(path), C.byref(image)): raise RuntimeError("Image could not be loaded")
        w, h = C.c_uint(), C.c_uint()
        G.GdipGetImageWidth(image, C.byref(w)); G.GdipGetImageHeight(image, C.byref(h))
        rect = Rect(0, 0, w.value, h.value); data = Bits()
        if G.GdipBitmapLockBits(image, C.byref(rect), 1, 0x26200A, C.byref(data)): raise RuntimeError("Image pixels unavailable")
        try:
            scale = min(1.0, 260 / w.value, 150 / h.value)
            nw, nh = max(1, int(w.value * scale)), max(1, int(h.value * scale))
            rgb = bytearray()
            for y in range(nh):
                row = C.string_at(data.scan + int(y / scale) * data.stride, w.value * 4)
                for x in range(nw):
                    i = 4 * int(x / scale)
                    rgb.extend((row[i + 2], row[i + 1], row[i]))
            header = f"P6\n{nw} {nh}\n255\n".encode("ascii")
            return tk.PhotoImage(data=header + rgb, format="PPM")
        finally:
            G.GdipBitmapUnlockBits(image, C.byref(data))
    finally:
        if image.value: G.GdipDisposeImage(image)
        G.GdiplusShutdown(token)

root = tk.Tk()
root.title("50 U.S. states - Python")
root.geometry(f"{min(1400, root.winfo_screenwidth() - 100)}x{min(760, root.winfo_screenheight() - 120)}")
root.minsize(760, 440)
root.configure(bg="#edf3ef")
top = tk.Frame(root, bg="#edf3ef"); top.pack(fill="x", padx=16, pady=8)
tk.Label(top, text="50 U.S. states", bg="#edf3ef", fg="#173d32", font=("Segoe UI", 16, "bold")).pack(side="left", padx=(0, 25))
tk.Label(top, text="State number (1-50):", bg="#edf3ef").pack(side="left")
number = tk.StringVar(value="1"); entry = ttk.Entry(top, width=6, textvariable=number); entry.pack(side="left", padx=6)
ttk.Button(top, text="Show state", command=lambda: show()).pack(side="left")
body = tk.Frame(root, bg="#edf3ef"); body.pack(fill="both", expand=True, padx=16, pady=(0, 12))
details_shell = tk.Frame(body, bg="white", width=310); details_shell.pack(side="left", fill="y", padx=(0, 12)); details_shell.pack_propagate(False)
details_canvas = tk.Canvas(details_shell, bg="white", highlightthickness=0); details_scroll = ttk.Scrollbar(details_shell, orient="vertical", command=details_canvas.yview)
details_scroll.pack(side="right", fill="y"); details_canvas.pack(side="left", fill="both", expand=True); details_canvas.configure(yscrollcommand=details_scroll.set)
details = tk.Frame(details_canvas, bg="white", padx=12, pady=8); details_window = details_canvas.create_window((0, 0), window=details, anchor="nw")
details.bind("<Configure>", lambda e: details_canvas.configure(scrollregion=details_canvas.bbox("all"))); details_canvas.bind("<Configure>", lambda e: details_canvas.itemconfigure(details_window, width=e.width))
title = tk.Label(details, bg="white", fg="#173d32", font=("Segoe UI", 14, "bold"), anchor="w"); title.pack(fill="x")
population = tk.Label(details, bg="white", fg="#237d5c", font=("Segoe UI", 12, "bold"), anchor="w"); population.pack(fill="x", pady=(4, 8))
facts = tk.Label(details, bg="white", fg="#173d32", justify="left", anchor="w", wraplength=280, font=("Segoe UI", 10)); facts.pack(fill="x")
picture = tk.Label(details, bg="white"); picture.pack(anchor="w", pady=(8, 3))
bird_title = tk.Label(details, bg="white", fg="#173d32", font=("Segoe UI", 10, "bold"), anchor="w"); bird_title.pack(fill="x", pady=(6, 0))
bird_picture = tk.Label(details, bg="white"); bird_picture.pack(anchor="w", pady=(2, 4))
tk.Label(details, text="Sources and image credits: sources.txt, spreadsheet, bird_images.csv", bg="white", fg="#51645c", wraplength=260, justify="left").pack(anchor="w")
for w in (details, details_canvas, title, population, facts, picture, bird_title, bird_picture): w.bind("<MouseWheel>", lambda e: details_canvas.yview_scroll(-int(e.delta / 120), "units"))
congressbox = tk.Frame(body, bg="white", width=265, padx=8, pady=6); congressbox.pack(side="right", fill="y", padx=(12, 0)); congressbox.pack_propagate(False)
tk.Label(congressbox, text="U.S. Congress (119th)", bg="white", fg="#173d32", font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x")
tk.Label(congressbox, text="House: Dec 3, 2026; Senate: Dec 2026 snapshot. See extra_sources.txt.", bg="white", fg="#51615c", justify="left", wraplength=240).pack(fill="x")
congress_scroll = tk.Scrollbar(congressbox, orient="vertical"); congress_scroll.pack(side="right", fill="y")
congress_text = tk.Text(congressbox, wrap="word", width=24, font=("Segoe UI", 10), yscrollcommand=congress_scroll.set)
congress_text.pack(side="left", fill="both", expand=True); congress_scroll.config(command=congress_text.yview)
congress_text.config(state="disabled")
chartbox = tk.Frame(body, bg="white", padx=8, pady=6); chartbox.pack(side="left", fill="both", expand=True)
tk.Label(chartbox, text="Population by state - 2020 Census (click a bar)", bg="white", fg="#173d32", font=("Segoe UI", 11, "bold"), anchor="w").pack(fill="x")
canvas = tk.Canvas(chartbox, bg="white", highlightthickness=0); scroll = ttk.Scrollbar(chartbox, orient="vertical", command=canvas.yview)
scroll.pack(side="right", fill="y"); canvas.pack(side="left", fill="both", expand=True); canvas.configure(yscrollcommand=scroll.set)
selected = 1

def draw_chart(event=None):
    canvas.delete("all")
    width = max(canvas.winfo_width(), 400); barwidth = max(80, width - 250)
    maximum = max(int(r["population_2020"]) for r in ROWS)
    for i, r in enumerate(ROWS):
        y = 8 + i * 24; tag = f"row{i}"; value = int(r["population_2020"])
        canvas.create_text(5, y + 9, text=f"{i + 1}. {r['state']}", anchor="w", fill="#173d32", tags=tag)
        canvas.create_rectangle(150, y + 3, 150 + barwidth, y + 15, fill="#e0e7e2", outline="", tags=tag)
        canvas.create_rectangle(150, y + 3, 150 + barwidth * value / maximum, y + 15, fill="#237d5c" if i + 1 == selected else "#58a783", outline="", tags=tag)
        canvas.create_text(width - 5, y + 9, text=f"{value:,}", anchor="e", fill="#173d32", tags=tag)
        canvas.tag_bind(tag, "<Button-1>", lambda e, n=i + 1: show(n))
    canvas.configure(scrollregion=(0, 0, width, 50 * 24 + 16))

def show(n=None):
    global selected
    from_entry = n is None
    try: n = int(number.get()) if n is None else int(n)
    except ValueError:
        messagebox.showerror("Invalid number", "Enter a number from 1 to 50."); return
    if not 1 <= n <= 50:
        messagebox.showerror("Invalid number", "Enter a number from 1 to 50."); return
    selected = n; number.set(str(n)); r = ROWS[n - 1]
    title.configure(text=f"{n}. {r['state']}")
    population.configure(text=f"{int(r['population_2020']):,} - 2020 Census")
    facts.configure(text=f"State bird: {r['bird']}\nState flower: {r['flower']}\n{r['flower_scientific_name']}\nState capital: {r['capital']}\nMean elevation: {r['mean_elevation']}")
    render_members(congress_text, r, BASE, photo_from_file)
    
    try:
        picture.photo = photo_from_file(BASE / r["image_file"]); picture.configure(image=picture.photo, text="")
    except Exception as e:
        picture.configure(image="", text=f"Could not load local image: {e}", wraplength=275)
    bird_title.configure(text=f"State bird: {r['bird']}")
    bird_info = BIRDS.get(r["state"], {})
    try:
        bird_picture.photo = photo_from_file(BASE / bird_info["image_file"]); bird_picture.configure(image=bird_picture.photo, text="")
    except Exception:
        bird_picture.configure(image="", text="Bird image unavailable", wraplength=260)
    details_canvas.yview_moveto(0)
    draw_chart()
    if from_entry: canvas.yview_moveto((n - 1) * 24 / (50 * 24 + 16))

# Chart selection controls
controls = tk.Frame(root, bg="#edf3ef")
controls.pack(fill="x", padx=16, pady=(0, 8), before=body)
tk.Label(controls, text="Show:", bg="#edf3ef").pack(side="left")
metric = tk.StringVar(value="Population (2020)")
metric_box = ttk.Combobox(controls, textvariable=metric, state="readonly", width=22, values=("Population (2020)", "Mean elevation", "State name", "State bird", "State flower", "Flower scientific name"))
metric_box.pack(side="left", padx=6)
tk.Label(controls, text="Order:", bg="#edf3ef").pack(side="left")
order = tk.StringVar(value="State number")
order_box = ttk.Combobox(controls, textvariable=order, state="readonly", width=22, values=("State number", "Low to high / A-Z", "High to low / Z-A"))
order_box.pack(side="left", padx=6)

def metric_value(r):
    m = metric.get()
    if m == "Population (2020)": return int(r["population_2020"])
    if m == "Mean elevation": return float(r["mean_elevation"].split()[0].replace(",", ""))
    return r[{"State name": "state", "State bird": "bird", "State flower": "flower", "Flower scientific name": "flower_scientific_name"}[m]].casefold()
def ordered_rows():
    pairs = list(enumerate(ROWS, 1))
    if order.get() != "State number": pairs.sort(key=lambda pair: metric_value(pair[1]), reverse=order.get() == "High to low / Z-A")
    return pairs
def draw_chart(event=None):
    canvas.delete("all")
    pairs = ordered_rows()
    width = max(canvas.winfo_width(), 400)
    numeric = metric.get() in ("Population (2020)", "Mean elevation")
    maximum = max(metric_value(r) for n, r in pairs) if numeric else 1
    barwidth = max(80, width - 250)
    field = {"State name": "state", "State bird": "bird", "State flower": "flower", "Flower scientific name": "flower_scientific_name"}.get(metric.get())
    chartbox.winfo_children()[0].configure(text=metric.get() + " by state (click a row)")
    for i, (n, r) in enumerate(pairs):
        y = 8 + i * 24
        tag = f"row{n}"
        v = metric_value(r)
        canvas.create_rectangle(0, y, width, y + 21, fill="#e6f2eb" if n == selected else "white", outline="", tags=tag)
        canvas.create_text(5, y + 9, text=f"{n}. {r['state']}", anchor="w", fill="#173d32", tags=tag)
        if numeric: canvas.create_rectangle(150, y + 3, 150 + barwidth, y + 15, fill="#e0e7e3", outline="", tags=tag)
        if numeric: canvas.create_rectangle(150, y + 3, 150 + barwidth * v / maximum, y + 15, fill="#237d5c" if n == selected else "#58a783", outline="", tags=tag)
        shown = f"{v:,}" if metric.get() == "Population (2020)" else (r["mean_elevation"] if numeric else r[field])
        canvas.create_text(width - 5 if numeric else 160, y + 9, text=shown, anchor="e" if numeric else "w", fill="#173d32", tags=tag)
        canvas.tag_bind(tag, "<Button-1>", lambda e, num=n: show(num))
    canvas.configure(scrollregion=(0, 0, width, len(pairs) * 24 + 16))
old_show = show
def show(n=None):
    old_show(n)
    if n is None:
        index = next((i for i, (num, row) in enumerate(ordered_rows()) if num == selected), 0)
        canvas.yview_moveto(index * 24 / (len(ROWS) * 24 + 16))
def change_view(event=None):
    draw_chart()
    canvas.yview_moveto(0)
metric_box.bind("<<ComboboxSelected>>", change_view)
order_box.bind("<<ComboboxSelected>>", change_view)
search_name = tk.StringVar()
tk.Label(top, text="Search state:", bg="#edf3ef").pack(side="left", padx=(18, 0))
name_entry = ttk.Entry(top, width=18, textvariable=search_name)
name_entry.pack(side="left", padx=6)
def search_state(event=None):
    query = " ".join(search_name.get().split()).casefold()
    match = next((i for i, r in enumerate(ROWS, 1) if r["state"].casefold() == query), None)
    if match is None: messagebox.showerror("State not found", "Enter a full state name."); return
    number.set(str(match))
    show()
ttk.Button(top, text="Search", command=search_state).pack(side="left")
name_entry.bind("<Return>", search_state)
canvas.bind("<Configure>", draw_chart)
show(1)
entry.bind("<Return>", lambda event: show())
canvas.bind("<MouseWheel>", lambda event: canvas.yview_scroll(-int(event.delta / 120), "units"))
root.mainloop()
