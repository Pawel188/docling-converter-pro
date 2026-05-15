#!/usr/bin/env python3
import subprocess
import os
import sys
import time
import urllib.parse
from pathlib import Path

def get_page_count(file_path):
    """Zwraca liczbę stron dokumentu (DjVu lub PDF)."""
    file_path = Path(file_path)
    try:
        if file_path.suffix.lower() == ".djvu":
            res = subprocess.run(["djvused", "-e", "n", str(file_path)], capture_output=True, text=True)
            return int(res.stdout.strip())
        elif file_path.suffix.lower() == ".pdf":
            res = subprocess.run(["pdfinfo", str(file_path)], capture_output=True, text=True)
            for line in res.stdout.splitlines():
                if "Pages:" in line:
                    return int(line.split(":")[1].strip())
    except:
        pass
    return None

def check_djvu_dependencies():
    """Sprawdza czy ddjvu jest zainstalowane w systemie."""
    try:
        subprocess.run(["ddjvu", "--version"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return True, 0
    except FileNotFoundError:
        return False

def convert_djvu_to_pdf(input_path, output_path, pages=None, log_callback=print):
    """Konwertuje DjVu (lub jego fragment) do wysokiej jakości PDF."""
    cmd = ["ddjvu", "-format=pdf"]
    if pages:
        cmd.append(f"-page={pages}")
        log_callback(f"[*] Krok 1: Konwersja stron {pages} z DjVu do PDF...")
    else:
        log_callback(f"[*] Krok 1: Konwersja całego DjVu do PDF...")
    
    cmd.extend([input_path, output_path])
    
    try:
        subprocess.run(cmd, check=True)
        return True, 0
    except subprocess.CalledProcessError as e:
        log_callback(f"[!] Błąd ddjvu: {e}")
        return False

def run_conversion(input_path, output_path=None, pages=None, extract_images=True, scale=2.0, log_callback=print):
    """Główna funkcja konwersji obsługująca różne formaty."""
    input_path = Path(input_path)
    if not output_path:
        output_path = input_path.with_suffix(".md")
    else:
        output_path = Path(output_path)
        
    log_callback(f"[*] Rozpoczynanie przetwarzania: {input_path.name}")
    start_time = time.time()
    
    temp_pdf = None
    process_path = input_path
    
    # Obsługa DjVu poprzez konwersję do tymczasowego PDF
    if input_path.suffix.lower() == ".djvu":
        if not check_djvu_dependencies():
            log_callback("[!] Błąd: Narzędzie 'ddjvu' nie jest zainstalowane. (sudo apt-get install djvulibre-bin)")
            return False
            
        temp_pdf = Path(f"temp_tui_{int(time.time())}.pdf")
        if not convert_djvu_to_pdf(str(input_path), str(temp_pdf), pages, log_callback):
            return False
        process_path = temp_pdf

    # Konwersja Docling
    log_callback(f"[*] Krok: Uruchamianie silnika Docling...")
    
    md_file_path = Path(output_path)
    image_dir = md_file_path.parent / f"{md_file_path.stem}_images"
    
    if extract_images and not image_dir.exists():
        image_dir.mkdir(parents=True, exist_ok=True)
        
    try:
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption
        from docling_core.types.doc import ImageRefMode
        
        # Konfiguracja opcji
        pipeline_options = PdfPipelineOptions()
        pipeline_options.generate_picture_images = extract_images
        pipeline_options.images_scale = scale
        
        # Mapowanie rozszerzeń na formaty Docling
        format_options = {
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
        
        converter = DocumentConverter(format_options=format_options)
        
        # Jeśli mamy zakres stron dla PDF (nie DjVu), Docling obsługuje page_range
        # Ale dla DjVu już wycięliśmy strony w kroku 1.
        conv_kwargs = {}
        if pages and input_path.suffix.lower() != ".djvu":
            # Prosta próba parsowania zakresu "1-5" na krotkę
            try:
                p_start, p_end = map(int, pages.split("-"))
                conv_kwargs["page_range"] = (p_start, p_end)
            except:
                pass
        
        result = converter.convert(process_path, **conv_kwargs)
        
        # Eksport do MD
        log_callback(f"[*] Krok: Zapisywanie pliku Markdown...")
        image_dir_quoted = urllib.parse.quote(image_dir.name)
        
        result.document.save_as_markdown(
            filename=str(output_path),
            artifacts_dir=image_dir if extract_images else None,
            image_mode=ImageRefMode.REFERENCED if extract_images else ImageRefMode.EMBEDDED
        )

        # Naprawiamy ścieżki: robimy je względnymi i kodujemy spacje
        with open(output_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        # 1. Zamiana ścieżek absolutnych na względne
        # Docling często wpisuje pełną ścieżkę do artifacts_dir
        abs_image_path = str(image_dir.absolute())
        if abs_image_path in content:
            content = content.replace(abs_image_path, image_dir.name)
            
        # 2. Kodowanie spacji w ścieżkach (np. "moja teczka" -> "moja%20teczka")
        if " " in image_dir.name:
            content = content.replace(image_dir.name, image_dir_quoted)
            
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)
            
        elapsed = time.time() - start_time
        log_callback(f"[+] Sukces! Konwersja zakończona w {elapsed:.2f}s")
        if extract_images:
            log_callback(f"[*] Obrazy zapisano w: {image_dir.name}")
        return True, 0
        
    except Exception as e:
        log_callback(f"[!] Błąd krytyczny: {e}")
        return False
    finally:
        if temp_pdf and temp_pdf.exists():
            temp_pdf.unlink()

if __name__ == "__main__":
    # Zachowujemy kompatybilność z CLI dla testów
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("input")
    parser.add_argument("--pages")
    args = parser.parse_args()
    run_conversion(args.input, pages=args.pages)
