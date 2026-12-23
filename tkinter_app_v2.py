from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from typing import Any

# Try v2 pipeline first, fall back to v1
try:
    from document_pipeline_v2 import (
        PageRecord,
        build_index_chunks,
        document_to_dict,
        process_pdf_bytes,
        process_text,
    )
    PIPELINE_VERSION = "v2 (with cmap repair)"
except ImportError:
    from document_pipeline import (
        PageRecord,
        build_index_chunks,
        document_to_dict,
        process_pdf_bytes,
        process_text,
    )
    PIPELINE_VERSION = "v1 (standard)"

try:
    from ocr_fallback_v2 import OcrUnavailableError
except ImportError:
    from ocr_fallback import OcrUnavailableError

from rag_store import RagStore

ROOT = Path(__file__).resolve().parent


class GreekRagApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"Greek Public Documents RAG - Portable ({PIPELINE_VERSION})")
        self.geometry("1200x850")

        self.pages: list[PageRecord] = []
        self.document_name = ""
        self._store: RagStore | None = None
        self._events: queue.Queue[tuple[str, Any]] = queue.Queue()
        self._update_log_window: tk.Toplevel | None = None
        self._update_log_text: ScrolledText | None = None

        self.path_var = tk.StringVar()
        self.page_number = tk.IntVar(value=1)
        self.query_var = tk.StringVar()
        self.result_count = tk.IntVar(value=5)
        self.status_var = tk.StringVar(value="Choose a PDF or text file.")
        self.remove_boilerplate = tk.BooleanVar(value=True)
        self.semantic_boilerplate = tk.BooleanVar(value=False)
        self.use_ocr = tk.BooleanVar(value=False)
        self.ocr_backend = tk.StringVar(value="auto")
        self.ocr_dpi = tk.IntVar(value=150)

        self._build_widgets()
        self.after(100, self._poll_events)

    def _build_widgets(self) -> None:
        main = ttk.Frame(self, padding=10)
        main.pack(fill="both", expand=True)

        # Header with version info and local library updater
        header_frame = ttk.Frame(main)
        header_frame.pack(fill="x", pady=(0, 5))
        ttk.Label(
            header_frame,
            text=f"Pipeline: {PIPELINE_VERSION} | Portable Edition",
            font=("Segoe UI", 9),
            foreground="gray",
        ).pack(side="left")
        self.update_libs_button = ttk.Button(
            header_frame,
            text="Update local libraries",
            command=self.start_update_libraries,
        )
        self.update_libs_button.pack(side="right")

        document_frame = ttk.LabelFrame(main, text="1. Document", padding=8)
        document_frame.pack(fill="x")
        ttk.Entry(document_frame, textvariable=self.path_var, width=90).grid(
            row=0, column=0, sticky="ew", padx=(0, 8)
        )
        ttk.Button(
            document_frame, text="Browse...", command=self.browse_file
        ).grid(row=0, column=1)
        document_frame.columnconfigure(0, weight=1)

        options = ttk.Frame(document_frame)
        options.grid(row=1, column=0, columnspan=2, sticky="w", pady=(8, 0))
        ttk.Checkbutton(
            options,
            text="Remove boilerplate (conservative)",
            variable=self.remove_boilerplate,
        ).pack(side="left", padx=(0, 12))
        ttk.Checkbutton(
            options,
            text="Use OCR for flagged pages",
            variable=self.use_ocr,
        ).pack(side="left", padx=(0, 12))
        ttk.Label(options, text="OCR engine:").pack(side="left")
        ttk.Combobox(
            options,
            textvariable=self.ocr_backend,
            values=["auto", "onnx", "tesseract"],
            state="readonly",
            width=12,
        ).pack(side="left", padx=(4, 12))
        ttk.Label(options, text="DPI:").pack(side="left")
        ttk.Spinbox(
            options,
            from_=100,
            to=300,
            width=5,
            textvariable=self.ocr_dpi,
        ).pack(side="left", padx=(4, 12))
        ttk.Checkbutton(
            options,
            text="Semantic boilerplate",
            variable=self.semantic_boilerplate,
        ).pack(side="left")

        self.process_button = ttk.Button(
            document_frame,
            text="Process document",
            command=self.start_process,
        )
        self.process_button.grid(
            row=2, column=0, columnspan=2, sticky="w", pady=(8, 0)
        )
        ttk.Label(document_frame, textvariable=self.status_var).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(6, 0)
        )

        notebook = ttk.Notebook(main)
        notebook.pack(fill="both", expand=True, pady=(10, 0))
        extraction_tab = ttk.Frame(notebook, padding=6)
        search_tab = ttk.Frame(notebook, padding=6)
        cmap_tab = ttk.Frame(notebook, padding=6)
        notebook.add(extraction_tab, text="2. Extraction review")
        notebook.add(cmap_tab, text="3. CMAP repairs")
        notebook.add(search_tab, text="4. Index and search")

        controls = ttk.Frame(extraction_tab)
        controls.pack(fill="x")
        ttk.Label(controls, text="Page:").pack(side="left")
        self.page_spin = ttk.Spinbox(
            controls,
            from_=1,
            to=1,
            width=6,
            textvariable=self.page_number,
            command=self.show_page,
        )
        self.page_spin.pack(side="left", padx=(4, 12))
        self.page_spin.bind("<Return>", lambda _event: self.show_page())
        ttk.Button(
            controls, text="Export JSON", command=self.export_json
        ).pack(side="right")

        text_notebook = ttk.Notebook(extraction_tab)
        text_notebook.pack(fill="both", expand=True, pady=(6, 0))
        self.cleaned_text = self._text_tab(text_notebook, "Cleaned text")
        self.raw_text = self._text_tab(text_notebook, "Raw text")
        self.diagnostics_text = self._text_tab(text_notebook, "Diagnostics")
        self.removed_text = self._text_tab(text_notebook, "Removed boilerplate")

        # CMAP repairs tab
        ttk.Label(
            cmap_tab,
            text="CMAP table repairs applied (Microsoft printing driver fixes):",
            font=("Segoe UI", 10, "bold")
        ).pack(fill="x", pady=(0, 10))
        self.cmap_text = ScrolledText(cmap_tab, wrap="word", state="disabled", font=("Consolas", 10))
        self.cmap_text.pack(fill="both", expand=True)

        search_controls = ttk.Frame(search_tab)
        search_controls.pack(fill="x")
        self.index_button = ttk.Button(
            search_controls, text="Index cleaned text", command=self.index_document
        )
        self.index_button.pack(side="left", padx=(0, 12))
        ttk.Label(search_controls, text="Question:").pack(side="left")
        ttk.Entry(search_controls, textvariable=self.query_var, width=55).pack(
            side="left", padx=(4, 12)
        )
        ttk.Label(search_controls, text="Results:").pack(side="left")
        ttk.Spinbox(
            search_controls,
            from_=1,
            to=10,
            width=4,
            textvariable=self.result_count,
        ).pack(side="left", padx=(4, 12))
        self.search_button = ttk.Button(
            search_controls, text="Search", command=self.search
        )
        self.search_button.pack(side="left")
        self.results_text = ScrolledText(
            search_tab, wrap="word", state="disabled", font=("Consolas", 10)
        )
        self.results_text.pack(fill="both", expand=True, pady=(8, 0))

    @staticmethod
    def _text_tab(notebook: ttk.Notebook, title: str) -> ScrolledText:
        tab = ttk.Frame(notebook)
        notebook.add(tab, text=title)
        widget = ScrolledText(
            tab, wrap="word", state="disabled", font=("Consolas", 10)
        )
        widget.pack(fill="both", expand=True)
        return widget

    @staticmethod
    def _set_text(widget: ScrolledText, content: str) -> None:
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", content)
        widget.configure(state="disabled")

    def browse_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Choose a document",
            filetypes=[("PDF or text", "*.pdf *.txt"), ("All files", "*.*")],
        )
        if path:
            self.path_var.set(path)

    def get_store(self) -> RagStore:
        if self._store is None:
            self._store = RagStore(db_dir=str(ROOT / "chroma_db"))
        return self._store

    def start_process(self) -> None:
        path = Path(self.path_var.get().strip())
        if not path.is_file():
            messagebox.showwarning("Document required", "Choose an existing PDF or text file.")
            return
        options = {
            "remove_boilerplate": self.remove_boilerplate.get(),
            "semantic_boilerplate": self.semantic_boilerplate.get(),
            "use_ocr": self.use_ocr.get(),
            "ocr_backend": self.ocr_backend.get(),
            "ocr_dpi": self.ocr_dpi.get(),
        }
        self.process_button.configure(state="disabled")
        self.status_var.set(f"Processing {path.name}...")
        threading.Thread(
            target=self._process_worker, args=(path, options), daemon=True
        ).start()

    def _process_worker(self, path: Path, options: dict[str, Any]) -> None:
        warning: str | None = None
        try:
            data = path.read_bytes()
            embedding_function = None
            if options["semantic_boilerplate"]:
                embedding_function = self.get_store().get_embedding_function()

            if path.suffix.lower() == ".pdf":
                try:
                    pages = process_pdf_bytes(
                        data,
                        remove_boilerplate=options["remove_boilerplate"],
                        ocr_enabled=options["use_ocr"],
                        ocr_backend=options["ocr_backend"],
                        semantic_embedding_function=embedding_function,
                    )
                except OcrUnavailableError as exc:
                    warning = str(exc)
                    pages = process_pdf_bytes(
                        data,
                        remove_boilerplate=options["remove_boilerplate"],
                        ocr_enabled=False,
                        semantic_embedding_function=embedding_function,
                    )
            else:
                pages = process_text(
                    data.decode("utf-8", errors="replace"),
                    remove_boilerplate=options["remove_boilerplate"],
                    semantic_embedding_function=embedding_function,
                )
            self._events.put(("processed", (path.name, pages, warning)))
        except Exception as exc:
            self._events.put(("error", str(exc)))

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self._events.get_nowait()
                if kind == "processed":
                    name, pages, warning = payload
                    self.document_name = name
                    self.pages = pages
                    self.page_number.set(1)
                    self.page_spin.configure(to=max(1, len(pages)))
                    self.process_button.configure(state="normal")
                    self.status_var.set(f"Processed {len(pages)} page(s) from {name}.")
                    self.show_page()
                    if warning:
                        messagebox.showwarning("OCR fallback", warning)
                elif kind == "error":
                    self._set_idle()
                    self.status_var.set("Operation failed.")
                    messagebox.showerror("Operation failed", str(payload))
                elif kind == "indexed":
                    self.index_button.configure(state="normal")
                    self.status_var.set(f"Indexed {payload} chunk(s).")
                elif kind == "results":
                    self.search_button.configure(state="normal")
                    self._show_results(payload)
                elif kind == "lib_log":
                    self._append_update_log(str(payload))
                elif kind == "lib_done":
                    success, code = payload
                    self.update_libs_button.configure(state="normal")
                    if success:
                        self.status_var.set("Local libraries updated. Restart the app to use new versions.")
                        self._append_update_log("\nDone. Please restart the application to load updated libraries.\n")
                        messagebox.showinfo(
                            "Update complete",
                            "Local libraries in portable_lib were updated successfully.\n"
                            "Please restart the application for all changes to take effect.",
                        )
                    else:
                        self.status_var.set(f"Library update failed (exit code {code}).")
                        self._append_update_log(f"\nUpdate failed with exit code {code}.\n")
                        messagebox.showerror(
                            "Update failed",
                            f"Updating local libraries failed (exit code {code}).\n"
                            "Check the update log window for details.",
                        )
        except queue.Empty:
            pass
        self.after(100, self._poll_events)

    def _set_idle(self) -> None:
        self.process_button.configure(state="normal")
        self.index_button.configure(state="normal")
        self.search_button.configure(state="normal")
        self.update_libs_button.configure(state="normal")

    def _open_update_log_window(self) -> None:
        if self._update_log_window is not None and self._update_log_window.winfo_exists():
            self._update_log_window.lift()
            return
        win = tk.Toplevel(self)
        win.title("Update Local Libraries (portable_lib)")
        win.geometry("760x420")
        text = ScrolledText(win, wrap="word", state="disabled", font=("Consolas", 9))
        text.pack(fill="both", expand=True, padx=8, pady=8)
        self._update_log_window = win
        self._update_log_text = text

    def _append_update_log(self, line: str) -> None:
        if self._update_log_text is None or not self._update_log_text.winfo_exists():
            return
        self._update_log_text.configure(state="normal")
        self._update_log_text.insert("end", line)
        self._update_log_text.see("end")
        self._update_log_text.configure(state="disabled")

    @staticmethod
    def _collect_local_packages() -> list[str]:
        packages: list[str] = []
        seen: set[str] = set()

        def _add(spec: str) -> None:
            key = re.split(r"[<>=!~;\[]", spec, maxsplit=1)[0].strip().lower()
            if key and key not in seen:
                seen.add(key)
                packages.append(spec.strip())

        req_file = ROOT / "requirements-local.txt"
        if req_file.is_file():
            for raw in req_file.read_text(encoding="utf-8", errors="replace").splitlines():
                line = raw.strip()
                if line and not line.startswith("#"):
                    _add(line)

        for extra in (
            "pypdf>=5.0",
            "fonttools>=4.0",
            "overrides>=7.3.1",
            "pymupdf>=2.3",
            "pytesseract>=0.3.13",
            "Pillow",
            "chromadb>=0.5",
            "rapidocr-onnxruntime>=1.2.3",
            "pip",
        ):
            _add(extra)
        return packages

    def start_update_libraries(self) -> None:
        portable_lib = ROOT / "portable_lib"
        if not messagebox.askyesno(
            "Update local libraries",
            f"This will download and update local Python libraries inside:\n{portable_lib}\n\n"
            "No administrator rights are required.\n"
            "Continue?",
        ):
            return
        self.update_libs_button.configure(state="disabled")
        self.status_var.set("Updating local libraries...")
        self._open_update_log_window()
        self._append_update_log(f"Updating libraries in: {portable_lib}\n\n")
        threading.Thread(target=self._update_libraries_worker, daemon=True).start()

    def _update_libraries_worker(self) -> None:
        portable_lib = ROOT / "portable_lib"
        portable_lib.mkdir(parents=True, exist_ok=True)
        cache_dir = ROOT / ".pip_cache"
        cache_dir.mkdir(parents=True, exist_ok=True)
        packages = self._collect_local_packages()

        # Run pip via runpy with portable_lib on sys.path so embedded Python works
        # without requiring system Python or administrator privileges.
        runner = (
            "import sys, runpy; "
            "lib = sys.argv[1]; "
            "sys.path.insert(0, lib); "
            "sys.argv = ['pip', 'install', '--target', lib, '--upgrade', "
            "'--upgrade-strategy', 'only-if-needed', '--no-warn-script-location'] + sys.argv[2:]; "
            "runpy.run_module('pip', run_name='__main__')"
        )
        cmd = [sys.executable, "-c", runner, str(portable_lib), *packages]
        env = os.environ.copy()
        env["PYTHONNOUSERSITE"] = "1"
        env["PIP_CACHE_DIR"] = str(cache_dir)
        env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0

        try:
            proc = subprocess.Popen(
                cmd,
                cwd=str(ROOT),
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creationflags,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                self._events.put(("lib_log", line))
            rc = proc.wait()
            self._events.put(("lib_done", (rc == 0, rc)))
        except Exception as exc:
            self._events.put(("lib_log", f"\nError: {exc}\n"))
            self._events.put(("lib_done", (False, -1)))

    def show_page(self) -> None:
        if not self.pages:
            return
        number = min(max(int(self.page_number.get()), 1), len(self.pages))
        self.page_number.set(number)
        page = self.pages[number - 1]
        self._set_text(self.cleaned_text, page.clean_text)
        self._set_text(self.raw_text, page.raw_text)
        self._set_text(
            self.diagnostics_text,
            json.dumps(page.diagnostics, ensure_ascii=False, indent=2),
        )
        self._set_text(self.removed_text, "\n".join(page.boilerplate_removed))
        
        # Show cmap repairs
        if hasattr(page, 'cmap_repairs') and page.cmap_repairs:
            cmap_lines = [
                f"Page {page.page}: {len(page.cmap_repairs)} repair(s)"
            ]
            for old, new, pos in page.cmap_repairs[:20]:  # Limit display
                cmap_lines.append(
                    f"  Position {pos}: U+{ord(old):04X} ({old}) -> U+{ord(new):04X} ({new})"
                )
            if len(page.cmap_repairs) > 20:
                cmap_lines.append(f"  ... and {len(page.cmap_repairs) - 20} more")
            self._set_text(self.cmap_text, "\n".join(cmap_lines))
        else:
            self._set_text(self.cmap_text, "No CMAP repairs needed for this page.")

    def export_json(self) -> None:
        if not self.pages:
            messagebox.showwarning("Nothing to export", "Process a document first.")
            return
        safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", self.document_name)
        path = filedialog.asksaveasfilename(
            title="Export cleaned document",
            defaultextension=".json",
            initialfile=f"{safe_name}.cleaned.json",
            filetypes=[("JSON", "*.json")],
        )
        if not path:
            return
        payload = document_to_dict(self.document_name, self.pages)
        Path(path).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        self.status_var.set(f"Exported {Path(path).name}.")

    def index_document(self) -> None:
        if not self.pages:
            messagebox.showwarning("Nothing to index", "Process a document first.")
            return
        pages = list(self.pages)
        source = self.document_name
        self.index_button.configure(state="disabled")
        self.status_var.set("Indexing cleaned text...")

        def worker() -> None:
            try:
                count = self.get_store().index_chunks(
                    build_index_chunks(pages), source=source
                )
                self._events.put(("indexed", count))
            except Exception as exc:
                self._events.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def search(self) -> None:
        query = self.query_var.get().strip()
        if not query:
            messagebox.showwarning("Question required", "Enter a question first.")
            return
        count = int(self.result_count.get())
        self.search_button.configure(state="disabled")
        self.status_var.set("Searching indexed documents...")

        def worker() -> None:
            try:
                self._events.put(("results", self.get_store().query(query, k=count)))
            except Exception as exc:
                self._events.put(("error", str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _show_results(self, results: list[dict[str, Any]]) -> None:
        self.status_var.set(f"Found {len(results)} result(s).")
        if not results:
            self._set_text(self.results_text, "No relevant passages were found.")
            return
        blocks = []
        for result in results:
            blocks.append(
                f"{result['filename']} - page {result['page']} | "
                f"Similarity: {result['similarity_pct']}% | "
                f"OCR used: {result['is_ocr']}\n\n{result['text']}"
            )
        self._set_text(self.results_text, "\n\n---\n\n".join(blocks))


def main() -> None:
    app = GreekRagApp()
    app.mainloop()


if __name__ == "__main__":
    main()
