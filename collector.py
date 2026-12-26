"""PoE2 Accessibility Collector — experimental visual OCR prototype.

Recognizes selected currency labels visible on screen. Optional mouse clicking is
OFF by default. This is not a proximity detector and does not inspect or modify
game memory, files, packets, or process state.
"""
from __future__ import annotations
import os, re, sys, time, threading
import tkinter as tk
from tkinter import ttk

import mss
import pytesseract
import pyautogui
from PIL import Image, ImageOps, ImageEnhance
from pynput import keyboard

CURRENCIES = [
    "Divine Orb", "Exalted Orb", "Chaos Orb", "Orb of Annulment",
    "Orb of Alchemy", "Regal Orb", "Vaal Orb", "Jeweller's Orb",
    "Artificer's Orb", "Orb of Chance", "Glassblower's Bauble",
    "Gemcutter's Prism", "Orb of Augmentation", "Orb of Transmutation",
    "Orb of Alteration", "Regal Shard", "Chaos Shard", "Exalted Shard",
    "Mirror of Kalandra",
]

def resource_path(*parts: str) -> str:
    root = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, *parts)

# Tesseract and its English language data are bundled by the Windows build workflow.
_tesseract = resource_path("tesseract", "tesseract.exe")
if os.path.isfile(_tesseract):
    pytesseract.pytesseract.tesseract_cmd = _tesseract
    os.environ["TESSDATA_PREFIX"] = resource_path("tesseract", "tessdata")

def norm(s: str) -> str:
    s = s.lower().replace("’", "'")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", s)).strip()

class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        root.title("PoE2 Accessibility Collector")
        root.geometry("540x700")
        root.minsize(500, 600)
        root.attributes("-topmost", True)
        self.running = False
        self.listener = None
        self.last_click: dict[tuple, float] = {}
        self.vars: dict[str, tk.BooleanVar] = {}
        self.auto_click = tk.BooleanVar(value=False)
        self.interval = tk.DoubleVar(value=0.6)
        self.status = tk.StringVar(value="PARADO — F8 iniciar | F9 parar")
        self.diagnostic = tk.StringVar(value="Aguardando início.")
        self._build()
        self.listener = keyboard.Listener(on_press=self._hotkey)
        self.listener.daemon = True
        self.listener.start()
        root.protocol("WM_DELETE_WINDOW", self.close)

    def _build(self):
        outer = ttk.Frame(self.root, padding=14)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="POE2 ACCESSIBILITY COLLECTOR", font=("Segoe UI", 15, "bold")).pack(anchor="w")
        ttk.Label(outer, text="Protótipo experimental de acessibilidade • OCR visual").pack(anchor="w", pady=(0, 10))
        box = ttk.LabelFrame(outer, text="Controle", padding=10); box.pack(fill="x", pady=5)
        ttk.Label(box, textvariable=self.status, font=("Segoe UI", 10, "bold")).pack(anchor="w")
        row = ttk.Frame(box); row.pack(fill="x", pady=8)
        ttk.Button(row, text="INICIAR (F8)", command=self.start).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ttk.Button(row, text="PARAR AGORA (F9)", command=self.stop).pack(side="left", expand=True, fill="x", padx=(4, 0))
        opts = ttk.LabelFrame(outer, text="Interação", padding=10); opts.pack(fill="x", pady=5)
        ttk.Checkbutton(opts, text="Clicar automaticamente no texto reconhecido", variable=self.auto_click).pack(anchor="w")
        ttk.Label(opts, text="Comece com esta opção desmarcada. O clique é no rótulo visível; não mede proximidade.", wraplength=480).pack(anchor="w", pady=(3, 7))
        ttk.Label(opts, text="Intervalo de varredura (segundos)").pack(anchor="w")
        ttk.Scale(opts, from_=0.3, to=2.0, variable=self.interval, orient="horizontal").pack(fill="x")
        currencies = ttk.LabelFrame(outer, text="Currencies permitidas", padding=10); currencies.pack(fill="both", expand=True, pady=5)
        ttk.Label(currencies, text="Somente os itens marcados serão procurados.").pack(anchor="w", pady=(0, 5))
        canvas = tk.Canvas(currencies, highlightthickness=0)
        scroll = ttk.Scrollbar(currencies, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda _e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=scroll.set)
        canvas.pack(side="left", fill="both", expand=True); scroll.pack(side="right", fill="y")
        for item in CURRENCIES:
            var = tk.BooleanVar(value=True); self.vars[item] = var
            ttk.Checkbutton(inner, text=item, variable=var).pack(anchor="w")
        diag = ttk.LabelFrame(outer, text="Diagnóstico", padding=10); diag.pack(fill="x", pady=5)
        ttk.Label(diag, textvariable=self.diagnostic, wraplength=490).pack(anchor="w")
        ttk.Label(outer, text=("Aviso: reconhecimento OCR pode falhar ou confundir itens. Este protótipo "
            "não detecta distância/proximidade real. O uso de entradas automatizadas pode estar sujeito "
            "às regras do jogo; obtenha autorização da GGG antes de testes públicos."),
            foreground="#925900", wraplength=500, justify="left").pack(anchor="w", pady=(7, 0))

    def _hotkey(self, key):
        if key == keyboard.Key.f8: self.root.after(0, self.toggle)
        elif key == keyboard.Key.f9: self.root.after(0, self.stop)

    def toggle(self): self.stop() if self.running else self.start()
    def start(self):
        if self.running: return
        if not os.path.isfile(pytesseract.pytesseract.tesseract_cmd):
            self.status.set("ERRO: Tesseract não encontrado no pacote."); return
        self.running = True; self.status.set("ATIVO — F9 interrompe imediatamente")
        threading.Thread(target=self._loop, daemon=True).start()
    def stop(self):
        self.running = False; self.status.set("PARADO — F8 iniciar | F9 parar")

    def _scan(self):
        with mss.mss() as sct:
            monitor = sct.monitors[0]
            shot = sct.grab(monitor)
            img = Image.frombytes("RGB", shot.size, shot.rgb)
        img = ImageEnhance.Contrast(ImageOps.grayscale(img)).enhance(1.8)
        data = pytesseract.image_to_data(img, output_type=pytesseract.Output.DICT, config="--psm 11")
        lines: dict[tuple, list[int]] = {}
        for i, word in enumerate(data["text"]):
            if word.strip(): lines.setdefault((data["block_num"][i], data["par_num"][i], data["line_num"][i]), []).append(i)
        selected = [name for name, var in self.vars.items() if var.get()]
        hits = []
        for indexes in lines.values():
            text = " ".join(data["text"][i].strip() for i in indexes)
            match = next((name for name in selected if norm(name) in norm(text)), None)
            if not match: continue
            x1 = min(data["left"][i] for i in indexes); y1 = min(data["top"][i] for i in indexes)
            x2 = max(data["left"][i] + data["width"][i] for i in indexes)
            y2 = max(data["top"][i] + data["height"][i] for i in indexes)
            hits.append((match, text, x1, y1, x2-x1, y2-y1, monitor))
        return hits

    def _loop(self):
        while self.running:
            try:
                hits = self._scan()
                if hits:
                    name, text, x, y, w, h, mon = hits[0]
                    self.root.after(0, lambda n=name, t=text: self.diagnostic.set(f"Detectado: {n} | OCR: {t}"))
                    key = (name, x // 25, y // 25); now = time.time()
                    if self.auto_click.get() and now - self.last_click.get(key, 0) >= 2.0:
                        pyautogui.click(mon["left"] + x + w // 2, mon["top"] + y + h // 2)
                        self.last_click[key] = now
                else:
                    self.root.after(0, lambda: self.diagnostic.set("Nenhuma currency selecionada reconhecida na tela."))
            except Exception as exc:
                self.root.after(0, lambda e=str(exc): self.status.set("Erro: " + e[:120]))
                self.running = False
            time.sleep(max(0.3, float(self.interval.get())))

    def close(self):
        self.running = False
        if self.listener: self.listener.stop()
        self.root.destroy()

if __name__ == "__main__":
    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.05
    root = tk.Tk(); App(root); root.mainloop()
