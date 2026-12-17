"""hexed - a read-only hex viewer. Opens any file, reads it one page at a time."""
import os
import re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

PAGE_ROWS = 256


def config_dir(name="hexed"):
    base = os.environ.get("APPDATA") if os.name == "nt" else os.path.expanduser("~/.config")
    path = os.path.join(base or os.path.expanduser("~"), name)
    os.makedirs(path, exist_ok=True)
    return path


def format_row(offset, chunk, width):
    """Return (offset text, hex text, ascii text) for one row of bytes."""
    hexes = " ".join("%02x" % b for b in chunk).ljust(width * 3 - 1)
    text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
    return "%08x" % offset, hexes, text


def parse_hex(text):
    """Turn 'de ad BE ef' or 'deadbeef' into bytes; raises ValueError if invalid."""
    cleaned = re.sub(r"[\s,]|0x", "", text)
    if not cleaned or len(cleaned) % 2:
        raise ValueError("Hex needs an even number of digits")
    return bytes.fromhex(cleaned)


def find_bytes(path, needle, start):
    """Search a file in blocks for needle at or after start; return offset or -1."""
    block = 1 << 20
    keep = len(needle) - 1
    pos = start
    with open(path, "rb") as fh:
        while True:
            fh.seek(pos)
            data = fh.read(block + keep)
            if not data:
                return -1
            hit = data.find(needle)
            if hit >= 0:
                return pos + hit
            if len(data) <= keep:
                return -1
            pos += block


class Hexed:
    def __init__(self, root):
        self.root = root
        root.title("hexed")
        root.geometry("900x600")
        self.path = None
        self.size = 0
        self.page = 0
        self.width = tk.IntVar(value=16)
        self.mode = tk.StringVar(value="hex")
        self.build()
        root.bind("<Control-o>", lambda e: self.open_file())
        root.bind("<Control-g>", lambda e: self.goto_entry.focus_set())
        root.bind("<Control-f>", lambda e: self.find_entry.focus_set())
        root.bind("<F3>", lambda e: self.find_next())
        root.bind("<Next>", lambda e: self.change_page(1))
        root.bind("<Prior>", lambda e: self.change_page(-1))

    def build(self):
        bar = ttk.Frame(self.root, padding=4)
        bar.pack(fill="x")
        ttk.Button(bar, text="Open...", command=self.open_file).pack(side="left")
        ttk.Label(bar, text=" Bytes/row").pack(side="left")
        box = ttk.Combobox(bar, textvariable=self.width, width=4, state="readonly",
                           values=(8, 16, 24, 32))
        box.pack(side="left")
        box.bind("<<ComboboxSelected>>", lambda e: self.show_page(self.offset_now()))
        ttk.Label(bar, text="  Go to").pack(side="left")
        self.goto_entry = ttk.Entry(bar, width=12)
        self.goto_entry.pack(side="left")
        self.goto_entry.bind("<Return>", lambda e: self.goto())
        ttk.Label(bar, text="  Find").pack(side="left")
        self.find_entry = ttk.Entry(bar, width=20)
        self.find_entry.pack(side="left")
        self.find_entry.bind("<Return>", lambda e: self.find_next(True))
        ttk.Radiobutton(bar, text="hex", variable=self.mode, value="hex").pack(side="left")
        ttk.Radiobutton(bar, text="text", variable=self.mode, value="text").pack(side="left")
        ttk.Button(bar, text="Next", command=self.find_next).pack(side="left")
        self.text = tk.Text(self.root, font=("Courier", 12), wrap="none", state="disabled")
        self.text.pack(fill="both", expand=True)
        self.text.tag_configure("hit", background="#ffe066")
        self.status = ttk.Label(self.root, text="Open a file (Ctrl+O)", anchor="w")
        self.status.pack(fill="x")

    def page_bytes(self):
        return PAGE_ROWS * self.width.get()

    def offset_now(self):
        return self.page * self.page_bytes()

    def open_file(self, path=None):
        path = path or filedialog.askopenfilename()
        if not path:
            return
        try:
            self.size = os.path.getsize(path)
            open(path, "rb").close()
        except OSError as err:
            messagebox.showerror("hexed", str(err))
            return
        self.path = path
        self.show_page(0)

    def show_page(self, offset, highlight=None):
        if not self.path:
            return
        step = self.page_bytes()
        self.page = offset // step
        with open(self.path, "rb") as fh:
            fh.seek(self.page * step)
            data = fh.read(step)
        w = self.width.get()
        lines = []
        for i in range(0, len(data), w):
            lines.append("  ".join(format_row(self.page * step + i, data[i:i + w], w)))
        header = "Offset    " + " ".join("%02x" % i for i in range(w))
        self.text.config(state="normal")
        self.text.delete("1.0", "end")
        self.text.insert("1.0", header + "\n" + "\n".join(lines))
        self.text.config(state="disabled")
        pages = max(1, -(-self.size // step))
        self.status.config(text="%s - %d bytes - page %d/%d" % (
            os.path.basename(self.path), self.size, self.page + 1, pages))
        if highlight is not None:
            self.mark(highlight - self.page * step)

    def mark(self, rel):
        w = self.width.get()
        row, col = divmod(rel, w)
        line = row + 2
        start = 10 + col * 3 + 0
        self.text.tag_remove("hit", "1.0", "end")
        self.text.tag_add("hit", "%d.%d" % (line, start), "%d.%d" % (line, start + 2))
        self.text.see("%d.0" % line)

    def change_page(self, delta):
        if self.path and 0 <= self.page + delta < max(1, -(-self.size // self.page_bytes())):
            self.show_page((self.page + delta) * self.page_bytes())

    def goto(self):
        raw = self.goto_entry.get().strip().lower()
        try:
            target = int(raw, 16) if raw.startswith("0x") else int(raw)
        except ValueError:
            self.status.config(text="Offset must be decimal or 0x hex")
            return
        if self.path and 0 <= target < max(self.size, 1):
            self.show_page(target, highlight=target)

    def find_next(self, restart=False):
        if not self.path:
            return
        query = self.find_entry.get()
        try:
            needle = parse_hex(query) if self.mode.get() == "hex" else query.encode()
        except ValueError as err:
            self.status.config(text=str(err))
            return
        if not needle:
            return
        start = 0 if restart or not getattr(self, "last_hit", None) else self.last_hit + 1
        hit = find_bytes(self.path, needle, start)
        if hit < 0 and start:
            hit = find_bytes(self.path, needle, 0)
        if hit < 0:
            self.status.config(text="Not found")
            self.last_hit = None
            return
        self.last_hit = hit
        self.show_page(hit, highlight=hit)
        self.status.config(text=self.status.cget("text") + " - match at 0x%x" % hit)


def main():
    root = tk.Tk()
    Hexed(root)
    root.mainloop()


if __name__ == "__main__":
    main()
