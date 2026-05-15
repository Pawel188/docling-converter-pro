# Docling Converter Pro 🚀

Nowoczesna aplikacja TUI do konwersji dokumentów (DjVu, PDF, DOCX) na Markdown z zachowaniem struktury i obrazów.

## Struktura projektu
- `converter_tui.py`: Aplikacja terminalowa z interfejsem graficznym.
- `engine.py`: Silnik konwersji (Docling + ddjvu).
- `ocr/`: Wirtualne środowisko Python.

## Instalacja (jeśli od zera)
1. Zainstaluj zależności systemowe:
   ```bash
   sudo apt-get install djvulibre-bin poppler-utils
   ```
2. Zainstaluj biblioteki Python (w venv):
   ```bash
   ./ocr/bin/pip install docling torch textual --index-url https://download.pytorch.org/whl/cpu
   ```

## Sposób użycia

### 1. Interfejs TUI (Zalecane)
Uruchom aplikację z nowoczesnym interfejsem w terminalu:
```bash
./ocr/bin/python converter_tui.py
```
**Funkcje TUI:**
- Wybór pliku za pomocą drzewa katalogów.
- Konfiguracja zakresu stron (np. `1-10`).
- Przełącznik ekstrakcji obrazów.
- Podgląd logów i pasek postępu w czasie rzeczywistym.

### 2. Linia komend (CLI)
Jeśli wolisz klasyczne wywołanie:
```bash
./ocr/bin/python engine.py "plik.djvu" --pages 1-5
```

## Obsługiwane formaty
- **DjVu**: Poprzez automatyczną konwersję pośrednią do PDF.
- **PDF, DOCX, PPTX, XLSX**: Natywnie wspierane przez Docling.
- **Obrazy**: PNG, JPG (OCR).

## Nowości w tej wersji
- **Uniwersalność**: Obsługa wielu formatów dokumentów.
- **TUI**: Nowoczesny interfejs w terminalu.
- **Poprawka spacji**: Automatyczne kodowanie `%20` dla ścieżek obrazów w Markdown.
- **Stabilność**: Poprawiona obsługa błędów i logowanie.
