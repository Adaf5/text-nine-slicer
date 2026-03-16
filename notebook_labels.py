import os
import ctypes 
import customtkinter as ctk 
import tkinter as tk
from tkinter import filedialog, font
from PIL import Image, ImageTk, ImageDraw, ImageFont, ImageColor
import sys
import subprocess
import colorsys

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

# ── Global UI scale ────────────────────────────────────────────────────────────
UI_SCALE = 0.8

def sf(size):
    """Silver Font CTkFont at a scaled point size."""
    return ctk.CTkFont(family="Silver Font", size=max(1, int(size * UI_SCALE)))

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def load_font(font_path):
    font_path = resource_path(font_path)
    if os.path.exists(font_path):
        ctypes.windll.gdi32.AddFontResourceExW(font_path, 0x10, 0)

try:
    appid = 'adaf.textnineslicer.v1'
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(appid)
except:
    pass

def apply_icon(window):
    """Apply logo.ico (preferred) or logo.png as the window icon."""
    for name in ("logo.ico", "logo.png"):
        p = resource_path(name)
        if os.path.exists(p):
            try:
                # Try iconbitmap first for Windows .ico
                if p.lower().endswith(".ico"):
                    try:
                        window.iconbitmap(p)
                    except Exception:
                        pass
                # Always set iconphoto if possible (works for Tk/Toplevel)
                try:
                    img = Image.open(p)
                    if hasattr(window, "wm_iconphoto"):
                        window._icon_ref = ImageTk.PhotoImage(img)
                        window.wm_iconphoto(True, window._icon_ref)
                except Exception:
                    pass
                return
            except:
                pass

def fill_rect(canvas, source_img, target_rect, method):
    tw, th = target_rect[2] - target_rect[0], target_rect[3] - target_rect[1]
    if tw <= 0 or th <= 0: return
    if method == "Scale":
        canvas.paste(source_img.resize((tw, th), Image.Resampling.LANCZOS), (target_rect[0], target_rect[1]))
    else:
        tile = Image.new("RGBA", (tw, th))
        for x in range(0, tw, source_img.width):
            for y in range(0, th, source_img.height):
                tile.paste(source_img, (x, y))
        canvas.paste(tile, (target_rect[0], target_rect[1]))

def resolve_font(name, size):
    """Resolve a font family name to an ImageFont, searching Windows font dirs."""
    if not name:
        return ImageFont.load_default()
    search_dirs = [
        resource_path("."),
        os.path.join(os.environ.get("WINDIR", "C:\\Windows"), "Fonts"),
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
    ]
    variants = [
        name, name + ".ttf", name + ".otf",
        name.lower().replace(" ", "") + ".ttf",
        name.lower().replace(" ", "-") + ".ttf",
        name.replace(" ", "") + ".ttf",
    ]
    for d in search_dirs:
        for v in variants:
            candidate = os.path.join(d, v)
            if os.path.isfile(candidate):
                try:
                    return ImageFont.truetype(candidate, size)
                except (IOError, OSError):
                    pass
    try:
        return ImageFont.truetype(name, size)
    except (IOError, OSError):
        return ImageFont.load_default()


class FullColorPicker(ctk.CTkToplevel):
    def __init__(self, parent, current_color, callback):
        super().__init__(parent)
        self.title("COLOR SELECTOR")
        w, h = int(520 * UI_SCALE), int(480 * UI_SCALE)
        self.geometry(f"{w}x{h}")
        self.callback = callback

        apply_icon(self)
        self.attributes("-topmost", True)
        self.grab_set()

        try:
            rgb = ImageColor.getrgb(current_color)
            self.h, self.s, self.v = colorsys.rgb_to_hsv(rgb[0]/255, rgb[1]/255, rgb[2]/255)
        except:
            self.h, self.s, self.v = 0, 0, 1

        self._setup_ui()
        self.update_color_ui()

    def _setup_ui(self):
        self._sq = int(200 * UI_SCALE)
        hw = int(30 * UI_SCALE)
        pad = int(20 * UI_SCALE)
        main_frame = ctk.CTkFrame(self, fg_color="transparent")
        main_frame.pack(padx=pad, pady=pad, fill="both", expand=True)

        top_row = ctk.CTkFrame(main_frame, fg_color="transparent")
        top_row.pack(fill="x", pady=int(10*UI_SCALE))

        self.sv_canvas = tk.Canvas(top_row, width=self._sq, height=self._sq, bg="black", highlightthickness=1)
        self.sv_canvas.pack(side="left")
        self.sv_canvas.bind("<B1-Motion>", self.handle_sv_click)
        self.sv_canvas.bind("<Button-1>",  self.handle_sv_click)

        self.hue_canvas = tk.Canvas(top_row, width=hw, height=self._sq, bg="black", highlightthickness=1)
        self.hue_canvas.pack(side="left", padx=(pad, 0))
        self.hue_canvas.bind("<B1-Motion>", self.handle_hue_click)
        self.hue_canvas.bind("<Button-1>",  self.handle_hue_click)

        input_col = ctk.CTkFrame(top_row, fg_color="transparent")
        input_col.pack(side="left", padx=pad, fill="both", expand=True)

        self.preview_box = ctk.CTkFrame(input_col, height=int(60*UI_SCALE), border_width=2)
        self.preview_box.pack(fill="x", pady=(0, int(10*UI_SCALE)))

        self.hex_entry = self._make_input(input_col, "HEX", self.update_from_hex)
        self.rgb_entry = self._make_input(input_col, "RGB", self.update_from_rgb)

        ctk.CTkButton(main_frame, text="SELECT", font=sf(24),
                      command=self.apply).pack(side="bottom", fill="x", pady=int(10*UI_SCALE))

    def _make_input(self, parent, label, cmd):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill="x", pady=2)
        ctk.CTkLabel(f, text=label, width=int(40*UI_SCALE), font=sf(18)).pack(side="left")
        e = ctk.CTkEntry(f, font=sf(18))
        e.pack(side="right", fill="x", expand=True)
        e.bind("<Return>", cmd)
        return e

    def update_color_ui(self):
        sq = self._sq
        r, g, b = [int(x*255) for x in colorsys.hsv_to_rgb(self.h, self.s, self.v)]
        hex_val = f'#{r:02x}{g:02x}{b:02x}'
        self.preview_box.configure(fg_color=hex_val)
        self.hex_entry.delete(0, 'end'); self.hex_entry.insert(0, hex_val.upper())
        self.rgb_entry.delete(0, 'end'); self.rgb_entry.insert(0, f"{r}, {g}, {b}")

        self.hue_canvas.delete("all")
        hw = self.hue_canvas.winfo_reqwidth()
        for i in range(sq):
            hr, hg, hb = colorsys.hsv_to_rgb(i/sq, 1, 1)
            hc = f'#{int(hr*255):02x}{int(hg*255):02x}{int(hb*255):02x}'
            self.hue_canvas.create_line(0, i, hw, i, fill=hc)

        self.sv_canvas.delete("all")
        step = max(1, sq // 50)
        for i in range(0, sq, step):
            for j in range(0, sq, step):
                sr, sg, sb = colorsys.hsv_to_rgb(self.h, i/sq, 1-(j/sq))
                sc = f'#{int(sr*255):02x}{int(sg*255):02x}{int(sb*255):02x}'
                self.sv_canvas.create_rectangle(i, j, i+step, j+step, fill=sc, outline="")

    def handle_hue_click(self, e):
        self.h = max(0, min(e.y / self._sq, 1.0)); self.update_color_ui()
    def handle_sv_click(self, e):
        self.s = max(0, min(e.x / self._sq, 1.0))
        self.v = 1.0 - max(0, min(e.y / self._sq, 1.0)); self.update_color_ui()
    def update_from_hex(self, e):
        try:
            rgb = ImageColor.getrgb(self.hex_entry.get())
            self.h, self.s, self.v = colorsys.rgb_to_hsv(rgb[0]/255, rgb[1]/255, rgb[2]/255)
            self.update_color_ui()
        except: pass
    def update_from_rgb(self, e):
        try:
            parts = [int(x.strip()) for x in self.rgb_entry.get().split(",")]
            self.h, self.s, self.v = colorsys.rgb_to_hsv(parts[0]/255, parts[1]/255, parts[2]/255)
            self.update_color_ui()
        except: pass
    def apply(self):
        r, g, b = [int(x*255) for x in colorsys.hsv_to_rgb(self.h, self.s, self.v)]
        self.callback(f'#{r:02x}{g:02x}{b:02x}'); self.destroy()


class StyledFontPicker(ctk.CTkToplevel):
    def __init__(self, parent, font_list, current_font, callback):
        super().__init__(parent)
        self.title("SELECT FONT")
        w, h = int(400 * UI_SCALE), int(550 * UI_SCALE)
        self.geometry(f"{w}x{h}")
        self.callback = callback

        apply_icon(self)
        self.attributes("-topmost", True)
        self.grab_set()

        self.font_btns = {}
        ctk.CTkLabel(self, text="FONTS", font=sf(28), text_color="#28bb2f").pack(pady=int(10*UI_SCALE))
        self.search_var = ctk.StringVar()
        self.search_var.trace_add("write", self.filter_fonts)
        ctk.CTkEntry(self, textvariable=self.search_var,
                     placeholder_text="Search...", font=sf(20)).pack(fill="x", padx=int(20*UI_SCALE), pady=5)

        self.scroll_frame = ctk.CTkScrollableFrame(self)
        self.scroll_frame.pack(fill="both", expand=True, padx=int(10*UI_SCALE), pady=int(10*UI_SCALE))

        for f in font_list:
            b = ctk.CTkButton(self.scroll_frame, text=f, font=sf(20), anchor="w",
                              fg_color="transparent", command=lambda x=f: self.select(x))
            b.pack(fill="x", padx=5, pady=1)
            self.font_btns[f] = b

    def filter_fonts(self, *args):
        query = self.search_var.get().lower()
        for name, btn in self.font_btns.items():
            if query in name.lower(): btn.pack(fill="x", padx=5, pady=1)
            else: btn.pack_forget()

    def select(self, name):
        self.callback(name); self.destroy()


class StyledDialog(ctk.CTkToplevel):
    def __init__(self, parent, title, full_path):
        super().__init__(parent)
        self.title(title)
        w, h = int(650 * UI_SCALE), int(350 * UI_SCALE)
        self.geometry(f"{w}x{h}")
        self.full_path = full_path

        apply_icon(self)
        self.attributes("-topmost", True)
        self.grab_set()

        ctk.CTkLabel(self, text=title, font=sf(32),
                     text_color="#28bb2f").pack(pady=(int(30*UI_SCALE), int(10*UI_SCALE)))
        ctk.CTkLabel(self, text=full_path, font=sf(20),
                     text_color="#aaaaaa", wraplength=int(600*UI_SCALE)).pack(pady=int(15*UI_SCALE))

        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(pady=int(25*UI_SCALE))
        ctk.CTkButton(btn_frame, text="OPEN FOLDER", font=sf(20),
                      command=self.open_folder).pack(side="left", padx=int(10*UI_SCALE))
        ctk.CTkButton(btn_frame, text="DONE", font=sf(20),
                      command=self.destroy).pack(side="left", padx=int(10*UI_SCALE))

    def open_folder(self):
        if os.name == 'nt':
            subprocess.Popen(f'explorer /select,"{os.path.normpath(self.full_path)}"')
        self.destroy()


class TextNineSlicer(ctk.CTk):
    def __init__(self):
        super().__init__()
        # Try both known filenames for the Silver Font
        load_font("Silver_Font.ttf")
        load_font("SilverFont.ttf")

        self.width  = int(1400 * UI_SCALE)
        self.height = int(1050 * UI_SCALE)
        self.title("Text Nine-Slicer")

        apply_icon(self)
        self._center_window()
        self.guide_pos      = {"L": 8, "R": 8, "T": 8, "B": 8}
        self.text_color     = "#FFFFFF"
        self.current_font   = "Arial"
        self.system_fonts   = sorted(list(set(font.families())))
        self.src            = None
        self.full_res       = None
        self.preview_scale  = 1.0
        self.preview_origin = [0, 0]
        self._setup_ui()

    def _setup_ui(self):
        self.left_panel = ctk.CTkScrollableFrame(self, width=int(320 * UI_SCALE))
        self.left_panel.pack(side="left", fill="y", padx=int(15*UI_SCALE), pady=int(15*UI_SCALE))

        ctk.CTkButton(self.left_panel, text="LOAD IMAGE", font=sf(18),
                      command=self.load_image).pack(pady=int(10*UI_SCALE), padx=int(10*UI_SCALE), fill="x")

        self.inputs = {}
        self._section("SLICE")
        for label, default in [("Target Width", "320"), ("Target Height", "180")]:
            self._input(label, default)

        for m in ["Corner Method", "Side Method", "Center Method"]:
            ctk.CTkLabel(self.left_panel, text=m, font=sf(18)).pack(pady=(int(5*UI_SCALE), 0))
            cb = ctk.CTkOptionMenu(self.left_panel, values=["Scale", "Repeat"],
                                   font=sf(18), dropdown_font=sf(18),
                                   command=lambda x: self.update_preview())
            cb.set("Scale" if "Side" not in m else "Repeat")
            cb.pack(pady=2, padx=int(10*UI_SCALE), fill="x")
            self.inputs[m] = cb

        self._section("TEXT")
        self.text_content = ctk.CTkEntry(self.left_panel, font=sf(18),
                                         placeholder_text="Text content...")
        self.text_content.pack(pady=5, padx=int(10*UI_SCALE), fill="x")
        self.text_content.bind("<KeyRelease>", lambda e: self.update_preview())

        self.font_btn = ctk.CTkButton(
            self.left_panel, text=self.current_font, font=sf(18),
            command=lambda: StyledFontPicker(self, self.system_fonts, self.current_font, self.set_font))
        self.font_btn.pack(pady=5, padx=int(10*UI_SCALE), fill="x")

        self._input("Font Size", "24")
        self._input("Padding",   "10")

        self.align_cb = ctk.CTkOptionMenu(self.left_panel, values=["Center", "Left", "Right"],
                                          font=sf(18), dropdown_font=sf(18),
                                          command=lambda x: self.update_preview())
        self.align_cb.set("Center")
        self.align_cb.pack(pady=5, padx=int(10*UI_SCALE), fill="x")

        self.aa_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(self.left_panel, text="Anti-Alias", font=sf(18),
                        variable=self.aa_var, command=self.update_preview).pack(pady=5)

        self.color_btn = ctk.CTkButton(
            self.left_panel, text="COLOR", font=sf(18),
            fg_color=self.text_color, text_color="#000000",
            command=lambda: FullColorPicker(self, self.text_color, self.set_color))
        self.color_btn.pack(pady=int(10*UI_SCALE), padx=int(10*UI_SCALE), fill="x")

        ctk.CTkButton(self, text="EXPORT", fg_color="#0a8014", font=sf(18),
                      command=self.save_image).pack(side="bottom", pady=int(20*UI_SCALE),
                                                    padx=int(30*UI_SCALE), fill="x")

        self.workspace = ctk.CTkFrame(self, fg_color="transparent")
        self.workspace.pack(side="right", fill="both", expand=True,
                            padx=int(15*UI_SCALE), pady=int(15*UI_SCALE))

        ctk.CTkLabel(self.workspace, text="NINE-SLICE SOURCE",
                     font=sf(14), text_color="#28bb2f").pack(anchor="w", padx=4)

        self.src_canvas = tk.Canvas(self.workspace, bg="#1a1a1a",
                                    height=int(320*UI_SCALE), highlightthickness=0)
        self.src_canvas.pack(fill="x", pady=(0, 5))
        self.src_canvas.bind("<ButtonPress-1>", self.start_guide_drag)
        self.src_canvas.bind("<B1-Motion>",     self.do_guide_drag)
        self.src_canvas.bind("<Configure>",     lambda e: self.draw_src_canvas())

        ctk.CTkLabel(self.workspace, text="PREVIEW  [Ctrl+Scroll to zoom · Drag to pan]",
                     font=sf(14), text_color="#28bb2f").pack(anchor="w", padx=4)

        self.preview_canvas = tk.Canvas(self.workspace, bg="#111111", highlightthickness=0)
        self.preview_canvas.pack(fill="both", expand=True)
        self.preview_canvas.bind("<Control-MouseWheel>", self.on_zoom)
        self.preview_canvas.bind("<ButtonPress-1>",      self.start_pan)
        self.preview_canvas.bind("<B1-Motion>",          self.do_pan)
        self.preview_canvas.bind("<Configure>",          lambda e: self.update_preview(regen=False))

    def _section(self, text):
        ctk.CTkLabel(self.left_panel, text=text, font=sf(18),
                     text_color="#28bb2f").pack(pady=(int(15*UI_SCALE), 5))

    def _input(self, label, default):
        ctk.CTkLabel(self.left_panel, text=label, font=sf(18)).pack()
        v = ctk.StringVar(value=default)
        e = ctk.CTkEntry(self.left_panel, textvariable=v, justify="center", font=sf(18))
        e.pack(pady=2, padx=int(10*UI_SCALE), fill="x")
        def on_wheel(ev, var=v):
            cur = int(var.get() or 0)
            delta = (10 if ev.state & 0x0001 else 1) * (1 if ev.delta > 0 else -1)
            var.set(str(max(0, cur + delta)))
            self.update_preview()
            return "break"
        e.bind("<MouseWheel>", on_wheel)
        self.inputs[label] = e

    def set_font(self, n):
        self.current_font = n
        self.font_btn.configure(text=n)
        self.update_preview()

    def set_color(self, c):
        self.text_color = c
        self.color_btn.configure(fg_color=c)
        self.update_preview()

    def assemble_nine_slice(self, tw, th):
        l, r, t, b = [max(1, int(self.guide_pos[k])) for k in ["L", "R", "T", "B"]]
        iw, ih = self.src.width, self.src.height
        crops = {
            "tl": self.src.crop((0,    0,    l,    t)),
            "tm": self.src.crop((l,    0,    iw-r, t)),
            "tr": self.src.crop((iw-r, 0,    iw,   t)),
            "ml": self.src.crop((0,    t,    l,    ih-b)),
            "mm": self.src.crop((l,    t,    iw-r, ih-b)),
            "mr": self.src.crop((iw-r, t,    iw,   ih-b)),
            "bl": self.src.crop((0,    ih-b, l,    ih)),
            "bm": self.src.crop((l,    ih-b, iw-r, ih)),
            "br": self.src.crop((iw-r, ih-b, iw,   ih)),
        }
        out = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        cm, sm, ctr = [self.inputs[f"{x} Method"].get() for x in ["Corner", "Side", "Center"]]
        fill_rect(out, crops["tl"], (0,    0,    l,    t),    cm)
        fill_rect(out, crops["tr"], (tw-r, 0,    tw,   t),    cm)
        fill_rect(out, crops["bl"], (0,    th-b, l,    th),   cm)
        fill_rect(out, crops["br"], (tw-r, th-b, tw,   th),   cm)
        fill_rect(out, crops["tm"], (l,    0,    tw-r, t),    sm)
        fill_rect(out, crops["bm"], (l,    th-b, tw-r, th),   sm)
        fill_rect(out, crops["ml"], (0,    t,    l,    th-b), sm)
        fill_rect(out, crops["mr"], (tw-r, t,    tw,   th-b), sm)
        fill_rect(out, crops["mm"], (l,    t,    tw-r, th-b), ctr)

        txt = self.text_content.get()
        if txt:
            draw = ImageDraw.Draw(out)
            fs   = int(self.inputs["Font Size"].get() or 1)
            pad  = int(self.inputs["Padding"].get()   or 0)
            fnt  = resolve_font(self.current_font, fs)
            cx1, cy1, cx2, cy2 = l+pad, t+pad, tw-r-pad, th-b-pad
            if cx2 > cx1:
                align  = self.align_cb.get().lower()
                anchor = "mm" if align == "center" else ("lm" if align == "left" else "rm")
                ax = (cx1+cx2)//2 if align == "center" else (cx1 if align == "left" else cx2)
                ay = (cy1+cy2)//2
                draw.fontmode = "L" if self.aa_var.get() else "1"
                draw.text((ax, ay), txt, fill=self.text_color, font=fnt, anchor=anchor)
        return out

    def load_image(self):
        p = filedialog.askopenfilename()
        if p:
            self.src = Image.open(p).convert("RGBA")
            self.draw_src_canvas()
            self.update_preview()

    def draw_src_canvas(self):
        if not self.src: return
        canvas_h = self.src_canvas.winfo_height()
        draw_h   = max(canvas_h - 40, 10)
        self.edit_scale = draw_h / self.src.height
        dw = int(self.src.width * self.edit_scale)
        self.tk_src = ImageTk.PhotoImage(self.src.resize((dw, draw_h), Image.NEAREST))
        canvas_w = self.src_canvas.winfo_width()
        self.img_x = max(0, (canvas_w - dw) // 2) if canvas_w > 1 else 0
        self.src_canvas.delete("all")
        self.src_canvas.create_image(self.img_x, 20, image=self.tk_src, anchor="nw")
        self._update_guides()

    def _update_guides(self):
        if not self.src: return
        sc, x0 = self.edit_scale, self.img_x
        iw, ih = self.src.width, self.src.height
        ch     = self.src_canvas.winfo_height()
        lx  = x0 + self.guide_pos["L"] * sc
        rx  = x0 + (iw - self.guide_pos["R"]) * sc
        ty  = 20 + self.guide_pos["T"] * sc
        by_ = 20 + (ih - self.guide_pos["B"]) * sc
        self.src_canvas.delete("guide")
        for line in [
            (x0-20, ty,  x0+iw*sc+20, ty),
            (x0-20, by_, x0+iw*sc+20, by_),
            (lx, 0, lx, ch),
            (rx, 0, rx, ch),
        ]:
            self.src_canvas.create_line(*line, fill="#00ffcc", width=2, tags="guide")

    def start_guide_drag(self, e):
        if not self.src: return
        sc = self.edit_scale
        px = (e.x - self.img_x) / sc
        py = (e.y - 20) / sc
        # Leeway: 8% of shortest image dimension, clamped 3..20 source pixels
        leeway = max(3, min(20, int(min(self.src.width, self.src.height) * 0.08)))
        if   abs(px - self.guide_pos["L"])                     < leeway: self.drag = "L"
        elif abs(px - (self.src.width  - self.guide_pos["R"])) < leeway: self.drag = "R"
        elif abs(py - self.guide_pos["T"])                     < leeway: self.drag = "T"
        elif abs(py - (self.src.height - self.guide_pos["B"])) < leeway: self.drag = "B"
        else: self.drag = None

    def do_guide_drag(self, e):
        if not self.drag: return
        sc = self.edit_scale
        px = round((e.x - self.img_x) / sc)
        py = round((e.y - 20) / sc)
        hw, hh = self.src.width // 2, self.src.height // 2
        if   self.drag == "L": self.guide_pos["L"] = max(0, min(px, hw))
        elif self.drag == "R": self.guide_pos["R"] = max(0, min(self.src.width  - px, hw))
        elif self.drag == "T": self.guide_pos["T"] = max(0, min(py, hh))
        elif self.drag == "B": self.guide_pos["B"] = max(0, min(self.src.height - py, hh))
        self._update_guides()
        self.update_preview()

    def update_preview(self, regen=True):
        if not self.src: return
        if regen:
            self.full_res = self.assemble_nine_slice(
                int(self.inputs["Target Width"].get()  or 1),
                int(self.inputs["Target Height"].get() or 1))
        if not self.full_res: return
        w = max(1, int(self.full_res.width  * self.preview_scale))
        h = max(1, int(self.full_res.height * self.preview_scale))
        self.tk_p = ImageTk.PhotoImage(self.full_res.resize((w, h), Image.NEAREST))
        cw = self.preview_canvas.winfo_width()
        ch = self.preview_canvas.winfo_height()
        cx = cw // 2 if cw > 1 else 200
        cy = ch // 2 if ch > 1 else 200
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(cx + self.preview_origin[0],
                                          cy + self.preview_origin[1],
                                          image=self.tk_p)

    def on_zoom(self, e):
        self.preview_scale *= 1.1 if e.delta > 0 else 0.9
        self.update_preview(False)

    def start_pan(self, e): self._pstart = (e.x, e.y)
    def do_pan(self, e):
        self.preview_origin[0] += e.x - self._pstart[0]
        self.preview_origin[1] += e.y - self._pstart[1]
        self._pstart = (e.x, e.y)
        self.update_preview(False)

    def save_image(self):
        p = filedialog.asksaveasfilename(defaultextension=".png")
        if p:
            self.full_res.save(p)
            StyledDialog(self, "SAVED", p)

    def _center_window(self):
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{self.width}x{self.height}+{(sw-self.width)//2}+{(sh-self.height)//2}")


if __name__ == "__main__":
    app = TextNineSlicer()
    app.mainloop()
