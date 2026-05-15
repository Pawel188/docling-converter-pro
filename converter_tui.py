from textual.app import App, ComposeResult
from textual.widgets import Header, Footer, DirectoryTree, Input, Button, Label, Checkbox, Log, ProgressBar, Static
from textual.containers import Container, Horizontal, Vertical
from textual.binding import Binding
from textual import work
from pathlib import Path
import os
import sys
import time

# Importujemy nasz silnik
from engine import run_conversion, get_page_count

class DoclingTUI(App):
    TITLE = "Docling Document Converter"
    SUB_TITLE = "DjVu, PDF, DOCX -> Markdown"
    CSS = """
    Screen {
        background: #1e1e1e;
    }
    #main_container {
        layout: grid;
        grid-size: 2;
        grid-columns: 1fr 2fr;
    }
    #left_panel {
        border: solid #333;
        padding: 1;
    }
    #right_panel {
        border: solid #333;
        padding: 1;
    }
    .setting-row {
        height: 3;
        margin-bottom: 1;
    }
    #log_console {
        height: 1fr;
        border: tall #444;
        background: #000;
        margin-top: 1;
    }
    #progress_bar {
        margin: 1 0;
        width: 100%;
    }
    #eta_label {
        color: #00ff00;
        text-align: center;
        width: 100%;
        margin-bottom: 1;
    }
    Button {
        width: 100%;
        margin-top: 1;
    }
    Input {
        width: 100%;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("r", "refresh", "Refresh Files"),
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        with Container(id="main_container"):
            with Vertical(id="left_panel"):
                yield Label("Select File:")
                yield DirectoryTree("./", id="file_tree")
            
            with Vertical(id="right_panel"):
                yield Label("Configuration", id="config_title")
                
                with Horizontal(classes="setting-row"):
                    yield Label("Pages (e.g. 1-10): ")
                    yield Input(placeholder="all", id="input_pages")
                
                with Horizontal(classes="setting-row"):
                    yield Label("Extract Images: ")
                    yield Checkbox(value=True, id="check_images")
                
                yield Button("START CONVERSION", variant="success", id="btn_start")
                
                yield Label("Progress:")
                yield ProgressBar(id="progress_bar", show_eta=False)
                yield Label("ETA: --:--", id="eta_label")
                
                yield Label("Logs:")
                yield Log(id="log_console")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(Log).write_line("Welcome to Docling Converter TUI!")
        self.query_one(Log).write_line("Select a file from the left panel to begin.")
        self.eta_timer = None

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        self.selected_file = event.path
        self.query_one(Log).write_line(f"Selected: {self.selected_file.name}")

    def action_refresh(self) -> None:
        self.query_one(DirectoryTree).reload()

    def update_eta(self) -> None:
        if not hasattr(self, "start_time") or not hasattr(self, "total_pages"):
            return
            
        elapsed = time.time() - self.start_time
        # Szacunek: 10 sekund na stronę (CPU)
        total_est = self.total_pages * 10 
        remaining = max(0, total_est - elapsed)
        
        if remaining > 0:
            m, s = divmod(int(remaining), 60)
            h, m = divmod(m, 60)
            time_str = f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"
            self.query_one("#eta_label", Label).update(f"Estimated time remaining: {time_str}")
        else:
            self.query_one("#eta_label", Label).update("Finishing soon...")

    @work(exclusive=True, thread=True)
    async def run_process(self, file_path: Path, pages: str, images: bool) -> None:
        log = self.query_one(Log)
        progress = self.query_one(ProgressBar)
        eta_label = self.query_one("#eta_label", Label)
        
        self.start_time = time.time()
        
        # Pobieramy liczbę stron do ETA
        p_count = get_page_count(file_path)
        if pages and "-" in pages:
            try:
                s, e = map(int, pages.split("-"))
                self.total_pages = e - s + 1
            except:
                self.total_pages = p_count or 1
        else:
            self.total_pages = p_count or 1

        self.call_from_thread(log.write_line, f"[*] Document contains ~{self.total_pages} pages.")
        
        # Startujemy timer ETA w UI
        self.eta_interval = self.set_interval(1, self.update_eta)

        def tui_log(msg):
            self.call_from_thread(log.write_line, msg)
            if "[*] Krok" in msg:
                # Każdy krok to postęp, ale silnik Docling to 80% pracy
                self.call_from_thread(progress.advance, 10)
            elif "[+]" in msg or "[OK]" in msg:
                self.call_from_thread(progress.update, total=100, progress=100)

        self.call_from_thread(progress.update, total=100, progress=0)
        
        # Wywołujemy silnik
        success = run_conversion(
            input_path=file_path,
            pages=pages if pages else None,
            extract_images=images,
            log_callback=tui_log
        )
        
        # Stopujemy timer ETA
        self.eta_interval.stop()
        
        if success:
            self.call_from_thread(log.write_line, "--- FINISHED SUCCESS ---")
            self.call_from_thread(eta_label.update, "COMPLETED")
        else:
            self.call_from_thread(log.write_line, "--- FAILED ---")
            self.call_from_thread(eta_label.update, "ERROR")
        
        self.call_from_thread(self.query_one(Button).set_loading, False)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn_start":
            if not hasattr(self, "selected_file"):
                self.query_one(Log).write_line("[!] Please select a file first!")
                return
            
            pages = self.query_one("#input_pages", Input).value
            images = self.query_one("#check_images", Checkbox).value
            
            event.button.loading = True
            self.run_process(self.selected_file, pages, images)

if __name__ == "__main__":
    app = DoclingTUI()
    app.run()
