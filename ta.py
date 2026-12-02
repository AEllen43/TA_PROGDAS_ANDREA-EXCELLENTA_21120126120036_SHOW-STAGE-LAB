from collections import deque
from PIL import ImageGrab
from copy import deepcopy
import json, math, os
import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox, ttk

BENTUK = [
    "Kotak",
    "Lingkaran",
    "Segitiga",
    "Wajik",
    "Hati",
    "Bintang",
    "Segi Lima",
    "Segi Enam",
    "Tanda Tambah",
]


def poligon(cv, cx, cy, r, sisi, wrn, grs, tbl, rot=-90):
    pts = [
        v
        for i in range(sisi)
        for v in (
            cx + r * math.cos(math.radians(rot + i * 360 / sisi)),
            cy + r * math.sin(math.radians(rot + i * 360 / sisi)),
        )
    ]
    cv.create_polygon(pts, fill=wrn, outline=grs, width=tbl)


class Peserta:
    def __init__(self, urutan, nomor, bentuk, warna, kol, brs, garis=True):
        (
            self.urutan,
            self.nomor,
            self.bentuk,
            self.warna,
            self.kol,
            self.brs,
            self.garis,
        ) = urutan, nomor, bentuk, warna, kol, brs, garis

    def gambar(self, cv, cx, cy, r, aktif=False):
        grs, tbl = ("#FACC15", 3) if aktif else ("#040B1A", 2)
        match self.bentuk:
            case "Kotak":
                cv.create_rectangle(
                    cx - r * 0.85,
                    cy - r * 0.85,
                    cx + r * 0.85,
                    cy + r * 0.85,
                    fill=self.warna,
                    outline=grs,
                    width=tbl,
                )
            case "Lingkaran":
                cv.create_oval(
                    cx - r * 0.9,
                    cy - r * 0.9,
                    cx + r * 0.9,
                    cy + r * 0.9,
                    fill=self.warna,
                    outline=grs,
                    width=tbl,
                )
            case "Segitiga" | "Wajik" | "Segi Lima" | "Segi Enam":
                poligon(
                    cv,
                    cx,
                    cy,
                    r,
                    {"Segitiga": 3, "Wajik": 4, "Segi Lima": 5, "Segi Enam": 6}[
                        self.bentuk
                    ],
                    self.warna,
                    grs,
                    tbl,
                )
            case "Hati":
                pts = [
                    v
                    for d in range(0, 360, 15)
                    for v in (
                        cx + (16 * math.sin(math.radians(d)) ** 3) / 16 * r,
                        cy
                        - (
                            13 * math.cos(math.radians(d))
                            - 5 * math.cos(2 * math.radians(d))
                            - 2 * math.cos(3 * math.radians(d))
                            - math.cos(4 * math.radians(d))
                        )
                        / 16
                        * r,
                    )
                ]
                cv.create_polygon(
                    pts, fill=self.warna, outline=grs, width=tbl, smooth=True
                )
            case "Bintang":
                pts = [
                    v
                    for i in range(10)
                    for v in (
                        cx
                        + (r if i % 2 == 0 else r * 0.45)
                        * math.cos(math.radians(-90 + i * 36)),
                        cy
                        + (r if i % 2 == 0 else r * 0.45)
                        * math.sin(math.radians(-90 + i * 36)),
                    )
                ]
                cv.create_polygon(pts, fill=self.warna, outline=grs, width=tbl)
            case _:
                w, s = r * 0.35, r * 0.9
                cv.create_polygon(
                    [
                        cx - w,
                        cy - s,
                        cx + w,
                        cy - s,
                        cx + w,
                        cy - w,
                        cx + s,
                        cy - w,
                        cx + s,
                        cy + w,
                        cx + w,
                        cy + w,
                        cx + w,
                        cy + s,
                        cx - w,
                        cy + s,
                        cx - w,
                        cy + w,
                        cx - s,
                        cy + w,
                        cx - s,
                        cy - w,
                        cx - w,
                        cy - w,
                    ],
                    fill=self.warna,
                    outline=grs,
                    width=tbl,
                )
        cv.create_text(
            cx,
            cy + (3 if self.bentuk == "Segitiga" else 0),
            text=self.nomor,
            fill="#FFFFFF",
            font=("Segoe UI", 9, "bold"),
        )


class Layer:
    def __init__(self, judul, peserta=None):
        self.judul, self.peserta = judul, peserta if peserta is not None else []


class ShowStageLab:
    def __init__(self, root):
        self.root, self.kol, self.brs, self.sel, self.mgn = root, 16, 12, 44, 34
        self.bg_u, self.bg_k, self.bg_g, self.gr_g, self.aksen, self.teks = (
            "#060E24",
            "#0E1C3F",
            "#08132E",
            "#1E3A78",
            "#38BDF8",
            "#F8FAFC",
        )
        self.depan = "PENONTON / JURI / DEPAN PANGGUNG"
        self.layers, self.idx, self.animasi, self.seret, self.terpilih = (
            [Layer("Formasi 1")],
            0,
            False,
            False,
            None,
        )
        self.undo_s, self.redo_s = [], []
        self.root.title("Show Stage Lab")
        self.root.geometry("1200x760")
        self._tema()
        self._gui()
        self._segarkan()

    def _tema(self):
        self.root.configure(bg=self.bg_u)
        s = ttk.Style(self.root)
        s.theme_use("clam")
        for w, bg, fg in [
            ("TFrame", self.bg_u, self.teks),
            ("Card.TFrame", self.bg_k, self.teks),
            ("TLabel", self.bg_k, self.teks),
            ("TLabelframe", self.bg_k, self.aksen),
        ]:
            s.configure(w, background=bg, foreground=fg)
        s.configure(
            "Header.TLabel",
            background=self.bg_u,
            foreground=self.teks,
            font=("Segoe UI", 14, "bold"),
        )
        s.configure(
            "TLabelframe.Label",
            background=self.bg_k,
            foreground=self.aksen,
            font=("Segoe UI", 9, "bold"),
        )
        s.configure(
            "TButton",
            background="#162D61",
            foreground=self.teks,
            padding=(7, 4),
            font=("Segoe UI", 9, "bold"),
        )
        s.map(
            "TButton",
            background=[("active", "#0284C7")],
            foreground=[("active", "#FFFFFF")],
        )
        s.configure(
            "C.TCheckbutton",
            background=self.bg_k,
            foreground=self.teks,
            indicatorcolor="#08132E",
        )
        s.map(
            "C.TCheckbutton",
            background=[("active", self.bg_k), ("selected", self.bg_k)],
            foreground=[("active", self.aksen), ("selected", self.teks)],
            indicatorcolor=[("selected", self.aksen)],
        )

    def _entry(self, p, val="", w=10, side=None, padx=2):
        e = ttk.Entry(p, width=w)
        e.insert(0, val)
        e.pack(side=side, padx=padx) if side else None
        return e

    def _chk(self, p, txt, var, cmd=None, side=None, padx=0):
        c = ttk.Checkbutton(
            p, text=txt, variable=var, style="C.TCheckbutton", command=cmd
        )
        c.pack(side=side, padx=padx) if side else None
        return c

    def _gui(self):
        top = ttk.Frame(self.root)
        top.pack(fill="x", padx=12, pady=6)
        ttk.Label(top, text="SHOW STAGE LAB", style="Header.TLabel").pack(side="left")
        for lbl, fn in [
            ("Simpan", self.simpan_png),
            ("Buka", self.muat_json),
            ("Redo ↷", lambda: self._hist(True)),
            ("↶ Undo", lambda: self._hist(False)),
        ]:
            ttk.Button(top, text=lbl, command=fn).pack(side="right", padx=2)

        pw = ttk.PanedWindow(self.root, orient="horizontal")
        pw.pack(fill="both", expand=True, padx=12, pady=4)
        kiri, kanan = ttk.Frame(pw, width=345), ttk.Frame(pw)
        pw.add(kiri, weight=1)
        pw.add(kanan, weight=3)

        g1 = ttk.LabelFrame(kiri, text="1. Simbol Peserta", padding=6)
        g1.pack(fill="x", pady=2)
        ttk.Label(g1, text="Bentuk:").grid(row=0, column=0, sticky="w")
        self.cb_bnt = ttk.Combobox(g1, values=BENTUK, width=18)
        self.cb_bnt.set("Kotak")
        self.cb_bnt.grid(row=0, column=1, columnspan=2, pady=2, sticky="w")
        ttk.Label(g1, text="No/Huruf:").grid(row=1, column=0, sticky="w")
        self.e_no = self._entry(g1, "1", 9)
        self.e_no.grid(row=1, column=1, pady=2, sticky="w")
        self.v_auto = tk.BooleanVar(value=True)
        self._chk(g1, "Auto +1", self.v_auto).grid(row=1, column=2, sticky="w")
        ttk.Label(g1, text="Warna:").grid(row=2, column=0, sticky="w")
        self.e_wrn = self._entry(g1, "#38BDF8", 9)
        self.e_wrn.grid(row=2, column=1, pady=2, sticky="w")
        ttk.Button(g1, text="Pilih", command=lambda: self._wrn_dialog(self.e_wrn)).grid(
            row=2, column=2, sticky="w"
        )
        self.v_grs = tk.BooleanVar(value=True)
        self._chk(g1, "Di Garis Grid (Rapat)", self.v_grs, self._gambar).grid(
            row=3, column=0, columnspan=3, sticky="w", pady=2
        )

        g2 = ttk.LabelFrame(kiri, text="2. Layer & Animasi", padding=6)
        g2.pack(fill="x", pady=2)
        self.e_lyr = self._entry(g2, "", 15)
        self.e_lyr.grid(row=0, column=0, padx=(0, 3), sticky="ew")
        ttk.Button(g2, text="+ Layer", command=self.tambah_layer).grid(
            row=0, column=1, sticky="ew"
        )
        ttk.Button(g2, text="Hapus", command=self.hapus_layer).grid(
            row=0, column=2, padx=(3, 0)
        )
        self.lb = tk.Listbox(
            g2,
            height=4,
            bg=self.bg_g,
            fg=self.teks,
            selectbackground="#0369A1",
            relief="flat",
        )
        self.lb.grid(row=1, column=0, columnspan=3, sticky="ew", pady=3)
        self.lb.bind("<<ListboxSelect>>", self._pilih_layer)
        fc = ttk.Frame(g2, style="Card.TFrame")
        fc.grid(row=2, column=0, columnspan=3, sticky="w")
        self.v_ctr, self.v_jjk = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        self._chk(fc, "Silang Centre", self.v_ctr, self._gambar, "left", (0, 8))
        self._chk(fc, "Jejak Gerak", self.v_jjk, side="left")
        fp = ttk.Frame(g2, style="Card.TFrame")
        fp.grid(row=3, column=0, columnspan=3, sticky="ew", pady=(3, 0))
        ttk.Button(fp, text="▶ Putar Semua (Queue)", command=self.putar_queue).pack(
            side="left", fill="x", expand=True, padx=(0, 3)
        )
        ttk.Button(fp, text="Catatan", command=self.catatan).pack(side="left")

        g3 = ttk.LabelFrame(kiri, text="3. Grid, Penonton & Biru Tua", padding=6)
        g3.pack(fill="x", pady=2)
        fg = ttk.Frame(g3, style="Card.TFrame")
        fg.pack(fill="x", pady=1)
        ttk.Label(fg, text="Kol x Brs:").pack(side="left")
        self.e_kol, self.e_brs = (
            self._entry(fg, "16", 5, "left", 2),
            self._entry(fg, "12", 5, "left", 2),
        )
        ttk.Button(fg, text="Set", command=self.ubah_grid).pack(side="left", padx=2)
        fd = ttk.Frame(g3, style="Card.TFrame")
        fd.pack(fill="x", pady=2)
        self.e_dpn = self._entry(fd, self.depan, 20, "left", 0)
        self.e_dpn.pack_configure(fill="x", expand=True)
        ttk.Button(fd, text="Teks Depan", command=self.ubah_depan).pack(
            side="left", padx=(3, 0)
        )
        ttk.Button(g3, text="Custom Biru Tua", command=self.custom_biru).pack(
            fill="x", pady=(2, 0)
        )

        self.log = tk.Text(
            kiri,
            height=4,
            bg=self.bg_g,
            fg=self.teks,
            relief="flat",
            state="disabled",
            font=("Segoe UI", 8),
        )
        self.log.pack(fill="both", expand=True, pady=(3, 0))
        self._tulis(
            "Klik grid untuk tambah. Klik kiri simbol untuk edit/hapus di bawah."
        )

        gc = ttk.LabelFrame(kanan, text="Panggung / Lapangan", padding=6)
        gc.pack(fill="both", expand=True)
        self.lbl_st = ttk.Label(
            gc, text="", font=("Segoe UI", 9, "bold"), foreground=self.aksen
        )
        self.lbl_st.pack(anchor="w")
        fsc = ttk.Frame(gc, style="Card.TFrame")
        fsc.pack(fill="both", expand=True)
        sy, sx = (
            ttk.Scrollbar(fsc, orient="vertical"),
            ttk.Scrollbar(fsc, orient="horizontal"),
        )
        self.cv = tk.Canvas(
            fsc,
            bg=self.bg_g,
            highlightthickness=1,
            highlightbackground=self.gr_g,
            xscrollcommand=sx.set,
            yscrollcommand=sy.set,
        )
        sy.config(command=self.cv.yview)
        sx.config(command=self.cv.xview)
        sy.pack(side="right", fill="y")
        sx.pack(side="bottom", fill="x")
        self.cv.pack(side="left", fill="both", expand=True)
        self.cv.bind("<Button-1>", self._klik)
        self.cv.bind("<B1-Motion>", self._seret)
        self.cv.bind("<ButtonRelease-1>", lambda _e: setattr(self, "seret", False))

        self.pb = ttk.LabelFrame(kanan, text="Detail & Edit Simbol Terpilih", padding=7)
        self.pb.pack(fill="x", pady=(5, 0))
        self.lbl_k = ttk.Label(
            self.pb,
            text="Klik kiri simbol di atas untuk melihat urutan muncul, edit warna, nomor/huruf, atau hapus.",
        )
        self.lbl_k.pack(anchor="w")
        self.fe = ttk.Frame(self.pb, style="Card.TFrame")
        self.lbl_u = ttk.Label(
            self.fe, text="", font=("Segoe UI", 9, "bold"), foreground="#FACC15"
        )
        self.lbl_u.pack(side="left", padx=(0, 10))
        ttk.Label(self.fe, text="No/Huruf:").pack(side="left")
        self.ee_no = self._entry(self.fe, "", 8, "left", 3)
        ttk.Label(self.fe, text="Warna:").pack(side="left")
        self.ee_wr = self._entry(self.fe, "", 9, "left", 3)
        ttk.Button(
            self.fe, text="Warna", command=lambda: self._wrn_dialog(self.ee_wr)
        ).pack(side="left", padx=2)
        ttk.Button(self.fe, text="Simpan", command=self._aksi_simbol("edit")).pack(
            side="left", padx=5
        )
        ttk.Button(self.fe, text="Hapus", command=self._aksi_simbol("hapus")).pack(
            side="left"
        )

    def _tulis(self, m):
        self.log.config(state="normal")
        self.log.insert("end", f"• {m}\n")
        self.log.see("end")
        self.log.config(state="disabled")

    def _push_undo(self):
        self.undo_s.append((deepcopy(self.layers), self.idx, self.kol, self.brs))
        self.redo_s.clear()

    def _hist(self, is_redo):
        src, dst = (self.redo_s, self.undo_s) if is_redo else (self.undo_s, self.redo_s)
        if src and not self.animasi:
            dst.append((deepcopy(self.layers), self.idx, self.kol, self.brs))
            self.layers, self.idx, self.kol, self.brs = src.pop()
            self.terpilih = None
            self._segarkan()

    def _wrn_dialog(self, ent):
        _, h = colorchooser.askcolor(parent=self.root)
        if h:
            ent.delete(0, "end")
            ent.insert(0, h.upper())

    def _segarkan(self):
        self.lb.delete(0, "end")
        for i, l in enumerate(self.layers):
            self.lb.insert(
                "end",
                f"{i + 1}. {l.judul} ({len(l.peserta)})"
                + (" [Aktif]" if i == self.idx else ""),
            )
        self.lb.selection_set(self.idx)
        if self.terpilih is None:
            self.fe.pack_forget()
            self.lbl_k.pack(anchor="w")
        else:
            self.lbl_k.pack_forget()
            self.lbl_u.config(
                text=f"Urutan ke-#{self.terpilih.urutan} ({self.terpilih.bentuk})"
            )
            self.ee_no.delete(0, "end")
            self.ee_no.insert(0, self.terpilih.nomor)
            self.ee_wr.delete(0, "end")
            self.ee_wr.insert(0, self.terpilih.warna)
            self.fe.pack(fill="x")
        self._gambar()

    def _aksi_simbol(self, mode):
        def run():
            if not self.terpilih or self.animasi:
                return
            self._push_undo()
            if mode == "edit" and self.ee_no.get().strip():
                self.terpilih.nomor, self.terpilih.warna = (
                    self.ee_no.get().strip(),
                    self.ee_wr.get().strip(),
                )
            elif mode == "hapus":
                self.layers[self.idx].peserta = [
                    p
                    for p in self.layers[self.idx].peserta
                    if p.urutan != self.terpilih.urutan
                ]
                self.terpilih = None
            self._segarkan()

        return run

    def ubah_grid(self):
        try:
            k, b = int(self.e_kol.get()), int(self.e_brs.get())
            if k >= 1 and b >= 1:
                self._push_undo()
                self.kol, self.brs = k, b
                self._gambar()
        except ValueError:
            messagebox.showwarning("Input", "Kolom dan baris harus angka bulat >= 1.")

    def ubah_depan(self):
        self.depan = self.e_dpn.get().strip() or "DEPAN PANGGUNG"
        self._gambar()

    def custom_biru(self):
        _, h = colorchooser.askcolor(initialcolor=self.bg_u, parent=self.root)
        if h:
            h = h.lstrip("#")
            r, g, b = (
                min(35, int(h[0:2], 16) // 2),
                min(65, int(h[2:4], 16) // 2),
                max(50, min(120, int(int(h[4:6], 16) * 0.75) + 20)),
            )
            self.bg_u, self.bg_k, self.bg_g = (
                f"#{r:02X}{g:02X}{b:02X}",
                f"#{r + 14:02X}{g + 18:02X}{b + 28:02X}",
                f"#{max(4, r - 2):02X}{max(10, g - 4):02X}{max(24, b - 8):02X}",
            )
            self._tema()
            for w in (self.lb, self.log, self.cv):
                w.config(bg=self.bg_g)
            self._gambar()

    def _px(self, k, b, g):
        return self.mgn + (k + (0.0 if g else 0.5)) * self.sel, self.mgn + (
            b + (0.0 if g else 0.5)
        ) * self.sel

    def _snap(self, v, g):
        return (
            round((v - self.mgn) / self.sel) if g else int((v - self.mgn) // self.sel)
        )

    def _latar(self):
        self.cv.delete("all")
        w, h = self.mgn * 2 + self.kol * self.sel, self.mgn * 2 + self.brs * self.sel
        self.cv.config(scrollregion=(0, 0, w, h))
        self.cv.create_rectangle(
            self.mgn, 4, w - self.mgn, 23, fill=self.bg_k, outline=self.gr_g
        )
        self.cv.create_text(
            w / 2,
            13,
            text=f"▲ {self.depan} ▲",
            fill=self.aksen,
            font=("Segoe UI", 9, "bold"),
        )
        for r in range(self.brs):
            for k in range(self.kol):
                x1, y1 = self.mgn + k * self.sel, self.mgn + r * self.sel
                self.cv.create_rectangle(
                    x1,
                    y1,
                    x1 + self.sel,
                    y1 + self.sel,
                    fill=self.bg_g if (r + k) % 2 == 0 else self.bg_k,
                    outline=self.gr_g,
                )
        if self.v_grs.get():
            for r in range(self.brs + 1):
                for k in range(self.kol + 1):
                    gx, gy = self._px(k, r, True)
                    self.cv.create_oval(
                        gx - 1.5,
                        gy - 1.5,
                        gx + 1.5,
                        gy + 1.5,
                        fill=self.aksen,
                        outline="",
                    )
        if self.v_ctr.get():
            cx, cy = (
                self.mgn + (self.kol / 2) * self.sel,
                self.mgn + (self.brs / 2) * self.sel,
            )
            self.cv.create_line(
                cx, 23, cx, self.mgn + self.brs * self.sel, fill="#FACC15", dash=(5, 4)
            )
            for ty in (cy, float(self.mgn)):
                self.cv.create_line(
                    cx - 8, ty - 8, cx + 8, ty + 8, fill="#FACC15", width=2
                )
                self.cv.create_line(
                    cx - 8, ty + 8, cx + 8, ty - 8, fill="#FACC15", width=2
                )
            self.cv.create_text(
                cx + 28,
                self.mgn - 8,
                text="CENTRE",
                fill="#FACC15",
                font=("Segoe UI", 7, "bold"),
            )

    def _gambar(self):
        self._latar()
        lyr = self.layers[self.idx]
        self.lbl_st.config(text=f"Aktif: {lyr.judul} • Peserta: {len(lyr.peserta)}")
        for p in sorted(lyr.peserta, key=lambda x: x.urutan):
            cx, cy = self._px(p.kol, p.brs, p.garis)
            p.gambar(
                self.cv,
                cx,
                cy,
                self.sel * 0.35,
                aktif=bool(self.terpilih and self.terpilih.urutan == p.urutan),
            )

    def _klik(self, e):
        if self.animasi:
            return
        px, py, g = self.cv.canvasx(e.x), self.cv.canvasy(e.y), self.v_grs.get()
        for p in reversed(self.layers[self.idx].peserta):
            sx, sy = self._px(p.kol, p.brs, p.garis)
            if math.hypot(px - sx, py - sy) <= self.sel * 0.42:
                self.terpilih, self.seret = p, True
                self._segarkan()
                return
        k, b = self._snap(px, g), self._snap(py, g)
        if not (
            0 <= k <= (self.kol if g else self.kol - 1)
            and 0 <= b <= (self.brs if g else self.brs - 1)
        ):
            return
        self._push_undo()
        df, no = self.layers[self.idx].peserta, self.e_no.get().strip() or "1"
        baru = Peserta(
            max((x.urutan for x in df), default=0) + 1,
            no,
            self.cb_bnt.get(),
            self.e_wrn.get().strip() or "#38BDF8",
            k,
            b,
            g,
        )
        df.append(baru)
        self.terpilih = baru
        if self.v_auto.get():
            self.e_no.delete(0, "end")
            self.e_no.insert(
                0,
                str(int(no) + 1)
                if no.isdigit()
                else (chr(ord(no) + 1) if len(no) == 1 and no.isalpha() else no),
            )
        self._segarkan()

    def _seret(self, e):
        if self.seret and self.terpilih and not self.animasi:
            g, px, py = self.v_grs.get(), self.cv.canvasx(e.x), self.cv.canvasy(e.y)
            self.terpilih.kol = max(
                0, min(self.kol if g else self.kol - 1, self._snap(px, g))
            )
            self.terpilih.brs = max(
                0, min(self.brs if g else self.brs - 1, self._snap(py, g))
            )
            self.terpilih.garis = g
            self._gambar()

    def tambah_layer(self):
        if not self.animasi:
            self._push_undo()
            self.layers.append(
                Layer(
                    self.e_lyr.get().strip() or f"Formasi {len(self.layers) + 1}",
                    deepcopy(self.layers[self.idx].peserta),
                )
            )
            self.idx = len(self.layers) - 1
            self.e_lyr.delete(0, "end")
            self._segarkan()

    def hapus_layer(self):
        if self.animasi or len(self.layers) <= 1:
            return
        self._push_undo()
        self.layers.pop(self.idx)
        self.idx = max(0, self.idx - 1)
        self.terpilih = None
        self._segarkan()

    def _pilih_layer(self, _e):
        s = self.lb.curselection()
        if s and not self.animasi and int(s[0]) != self.idx:
            self._anim(self.idx, int(s[0]))

    def _anim(self, a, b, cb=None):
        p1_map, p2_list = (
            {p.urutan: p for p in self.layers[a].peserta},
            sorted(self.layers[b].peserta, key=lambda x: x.urutan),
        )
        if not p2_list:
            self.idx = b
            self._segarkan()
            cb() if cb else None
            return
        self.animasi, tot, f = True, 0.8 + max(0, len(p2_list) - 1) * 0.1, 0
        frames = max(18, int(tot * 25))

        def step():
            nonlocal f
            t = (f / frames) * tot
            self._latar()
            for i, p2 in enumerate(p2_list):
                p1 = p1_map.get(p2.urutan, p2)
                tl = max(0.0, min(1.0, (t - i * 0.1) / 0.8))
                th = 3 * tl**2 - 2 * tl**3
                x1, y1 = self._px(p1.kol, p1.brs, p1.garis)
                x2, y2 = self._px(p2.kol, p2.brs, p2.garis)
                if self.v_jjk.get() and (x1 != x2 or y1 != y2):
                    self.cv.create_line(
                        x1,
                        y1,
                        x2,
                        y2,
                        fill=p2.warna,
                        width=2,
                        dash=(4, 3),
                        arrow=tk.LAST,
                    )
                p2.gambar(
                    self.cv,
                    x1 + (x2 - x1) * th,
                    y1 + (y2 - y1) * th,
                    self.sel * 0.35,
                    aktif=(0 < tl < 1),
                )
            f += 1
            self.root.after(28, step) if f <= frames else (
                setattr(self, "animasi", False),
                setattr(self, "idx", b),
                self._segarkan(),
                cb() if cb else None,
            )

        step()

    def putar_queue(self):
        if self.animasi or len(self.layers) < 2:
            return
        q = deque((i, i + 1) for i in range(len(self.layers) - 1))

        def jalan():
            if q:
                x, y = q.popleft()
                self._anim(x, y, lambda: self.root.after(350, jalan))

        self.idx = 0
        self._segarkan()
        jalan()

    def catatan(self):
        self._tulis(
            "\n"
            + "\n".join(
                f"L{i + 1} ({l.judul}): "
                + ", ".join(
                    f"#{p.urutan}[{p.nomor}]({p.kol + 1},{p.brs + 1})"
                    for p in l.peserta
                )
                for i, l in enumerate(self.layers)
            )
        )

    def simpan_png(self):
        p = filedialog.asksaveasfilename(
            defaultextension=".png",
            initialfile="stage_show_lab.png",
            filetypes=[("PNG Image", "*.png")],
        )
        if not p:
            return
        self.root.update_idletasks()
        x1, y1 = self.cv.winfo_rootx(), self.cv.winfo_rooty()
        x2, y2 = x1 + self.cv.winfo_width(), y1 + self.cv.winfo_height()
        ImageGrab.grab(bbox=(x1, y1, x2, y2)).save(p, "PNG")
        self._tulis(f"Tersimpan PNG: {os.path.basename(p)}")

    def simpan_json(self):
        p = filedialog.asksaveasfilename(
            defaultextension=".json",
            initialfile="stage_show_lab.json",
            filetypes=[("JSON", "*.json")],
        )
        if p:
            with open(p, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "kol": self.kol,
                        "brs": self.brs,
                        "depan": self.depan,
                        "layers": [
                            {"judul": l.judul, "peserta": [vars(x) for x in l.peserta]}
                            for l in self.layers
                        ],
                    },
                    f,
                    indent=2,
                )
            self._tulis(f"Tersimpan: {os.path.basename(p)}")

    def muat_json(self):
        p = filedialog.askopenfilename(filetypes=[("JSON", "*.json")])
        if p:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            self._push_undo()
            self.kol, self.brs, self.depan = (
                d.get("kol", 16),
                d.get("brs", 12),
                d.get("depan", self.depan),
            )
            self.layers = [
                Layer(l["judul"], [Peserta(**x) for x in l["peserta"]])
                for l in d["layers"]
            ]
            self.idx, self.terpilih = 0, None
            self._segarkan()


if __name__ == "__main__":
    r = tk.Tk()
    ShowStageLab(r)
    r.mainloop()
