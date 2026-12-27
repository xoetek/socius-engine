#!/usr/bin/env python3
"""Build the thesis DOCX (the deliverable format; Apple Pages is not required).

Chapter 1-2 text and the original figures are imported once from the archival
.pages bundle; chapters 2.7-2.9 and 3-5 are read from docs/thesis/*.md. The
output is a self-contained Office Open XML document (styles, numbering, footers,
TOC fields and images embedded), so it can be edited and submitted as a DOCX
without any conversion step.

Edits after the first build belong in docs/thesis/*.md (for chapters 3-5 and the
2.7-2.9 additions) or directly in Word; the .pages file is archival.

Usage: python3 tools/pages_to_docx.py "docs/thesis/praca inzynierska Marcin Nisio.pages" "docs/thesis/praca inzynierska Marcin Nisio.docx"
"""
import os
import re
import shutil
import struct
import sys
import tempfile
import zipfile
import zlib
from xml.sax.saxutils import escape

# --------------------------------------------------------------------------
# 1. Read the Pages bundle (IWA = [type:1][len:3 LE][payload]; type 0 = snappy)
# --------------------------------------------------------------------------

def snappy_decompress(data: bytes) -> bytes:
    pos = 0
    length = 0
    shift = 0
    while True:
        b = data[pos]
        pos += 1
        length |= (b & 0x7F) << shift
        if not b & 0x80:
            break
        shift += 7
    out = bytearray()
    while pos < len(data):
        tag = data[pos]
        pos += 1
        kind = tag & 3
        if kind == 0:
            ln = tag >> 2
            if ln < 60:
                n = ln + 1
            else:
                nb = ln - 59
                n = int.from_bytes(data[pos:pos + nb], "little") + 1
                pos += nb
            out += data[pos:pos + n]
            pos += n
        else:
            if kind == 1:
                ln = ((tag >> 2) & 7) + 4
                off = ((tag >> 5) << 8) | data[pos]
                pos += 1
            elif kind == 2:
                ln = (tag >> 2) + 1
                off = int.from_bytes(data[pos:pos + 2], "little")
                pos += 2
            else:
                ln = (tag >> 2) + 1
                off = int.from_bytes(data[pos:pos + 4], "little")
                pos += 4
            start = len(out) - off
            for i in range(ln):
                out.append(out[start + i])
    if len(out) != length:
        raise ValueError("snappy length mismatch")
    return bytes(out)


def iwa_streams(path: str):
    data = open(path, "rb").read()
    pos = 0
    while pos + 4 <= len(data):
        kind = data[pos]
        ln = int.from_bytes(data[pos + 1:pos + 4], "little")
        payload = data[pos + 4:pos + 4 + ln]
        pos += 4 + ln
        yield snappy_decompress(payload) if kind == 0 else payload


def bundle_text(bundle_dir: str) -> str:
    raw = b"\n".join(iwa_streams(os.path.join(bundle_dir, "Index", "Document.iwa")))
    text = raw.decode("utf-8", "replace")
    keep = []
    for ch in text:
        if ch == "\ufffd":
            continue
        if ch in "\n\t\ufffc" or ch.isprintable():
            keep.append(ch)
    return "".join(keep)


# --------------------------------------------------------------------------
# 2. Extracted content that cannot be recovered as flowing text
# --------------------------------------------------------------------------

FIGURES = {
    "fig1_1": ("pasted-movie-37.png", "Rys. 1.1. Schemat komunikacji z bezstanowym modelem LLM obrazujący problem narastania okna kontekstowego w kolejnych iteracjach"),
    "fig1_2": ("pasted-movie-39.png", "Rys. 1.2. Schemat przepływu danych i wstrzykiwania kontekstu w klasycznej architekturze Retrieval-Augmented Generation (RAG)."),
    "fig1_3": ("pasted-movie-43.png", "Rys. 1.3. Porównanie sposobu odzyskiwania wiedzy: semantyczne przybliżenie w przestrzeni wektorowej (Vector RAG) kontra strukturalne mapowanie relacji (GraphRAG na bazie LPG)."),
    "fig1_4": ("pasted-movie-45.png", "Rys. 1.4. Architektura metody Low-Rank Adaptation (LoRA), ilustrująca redukcję trenowanych parametrów poprzez zastosowanie macierzy niskiego rzędu."),
    "fig2_1": ("Screenshot 2026-09-27 at 19.43.36-47.png", "Rys. 2.1. Diagram przypadków użycia dla systemu orkiestracji autonomicznych agentów."),
}
FIG_SOURCES = {
    "fig1_1": "Źródło: Opracowanie własne.",
    "fig1_2": "Źródło: Opracowanie własne.",
    "fig1_3": "Źródło: Opracowanie własne.",
    "fig1_4": "Źródło: Opracowanie własne na podstawie [1].",
    "fig2_1": "Źródło: Opracowanie własne.",
}

# Cell strings below are taken verbatim from Index/Tables/DataList*.iwa
TABLE1 = [
    ["Cecha", "Inworld AI", "Generative Agents (Stanford)"],
    ["Rodzaj rozwiązania",
     "Komercyjna platforma chmurowa (SaaS) przeznaczona do integracji w komercyjnych środowiskach wykonawczych.",
     "Akademicki projekt badawczy udostępniony w formie eksperymentalnego symulatora 2D."],
    ["Środowisko działania",
     "Chmura obliczeniowa (API), integracja po stronie klienta poprzez dedykowane SDK (np. Unity, Unreal).",
     "Lokalne skrypty sterujące (Python) wykonujące zapytania do API (OpenAI) oraz prosta wizualizacja webowa."],
    ["Reprezentacja wiedzy",
     "Predefiniowane profile postaci, z pamięcią relacyjną rozproszoną na poziomie poszczególnych instancji agentów.",
     "Strumień pamięci (Memory Stream) gromadzący surowe obserwacje w postaci ciągów tekstowych."],
    ["Mechanizm odzyskiwania pamięci",
     "Zamknięty (Black-Box), bazujący prawdopodobnie na hybrydowym wyszukiwaniu wektorowym (Vector RAG).",
     "Wektorowy RAG wykorzystujący funkcję oceny łączącą trafność semantyczną, wagę emocjonalną oraz czas."],
    ["Utrzymanie bazy faktów (State)",
     "Podatne na desynchronizację w relacjach między wieloma agentami (brak jednego globalnego grafu).",
     "Mechanizm „refleksji” (Reflection), syntezujący nowe wspomnienia za pomocą LLM na bazie starych."],
    ["Strukturyzacja wyjścia",
     "System zwraca ustrukturyzowane obiekty zawierające dialog, stany emocjonalne i wyzwalacze (triggers).",
     "Surowe generowanie tekstu parsowane do formatu JSON przy użyciu podstawowej inżynierii promptów."],
    ["Generowanie opóźnień (Latencja)",
     "Umiarkowana do wysokiej, zależna od obciążenia sieci i infrastruktury chmurowej dostawcy.",
     "Bardzo wysoka, uniemożliwiająca interakcję w czasie rzeczywistym (wykorzystanie modeli o bardzo dużej liczbie parametrów)."],
    ["Możliwość rozszerzenia",
     "Ograniczona do funkcjonalności udostępnionych przez dostawcę w ramach zamkniętego interfejsu API.",
     "Pełna modyfikacja kodu źródłowego, jednak architektura nie jest zoptymalizowana pod kątem wydajności."],
]

TABLE21 = [
    ["Identyfikator", "Moduł Systemowy", "Opis Wymagania", "Priorytet (MoSCoW)"],
    ["WF_01", "Baza Grafowa",
     "System musi uniemożliwiać bezpośrednią modyfikację rekordu przez LLM; zapis do bazy musi przechodzić przez rygorystyczną logikę kontroli zapytań mutujących.", "Must Have"],
    ["WF_02", "Moduł Orkiestracji",
     "System musi posiadać mechanizm wstrzykiwania wyekstrahowanego kontekstu grafowego do okna wejściowego modelu LLM (GraphRAG).", "Must Have"],
    ["WF_03", "Moduł Orkiestracji",
     "System musi weryfikować poprawność składniową wygenerowanej przez model odpowiedzi względem zdefiniowanego schematu strukturalnego (JSON Schema).", "Must Have"],
    ["WF_04", "Moduł Orkiestracji",
     "System musi pozwalać na odpytywanie bazy poprzez dedykowany język zapytań (np. Cypher) w celu pobrania ego-centrycznego podgrafu wiedzy dla danego agenta.", "Must Have"],
    ["WF_05", "Integracja API",
     "System musi udostępniać interfejs komunikacyjny (np. REST lub WebSocket), przyjmujący wejściowe wektory obserwacji ze środowiska i zwracający sparsowane obiekty akcji.", "Should Have"],
    ["WF_06", "Baza Grafowa",
     "System musi umożliwiać inicjalizację profilu agenta (bazy wiedzy) w postaci węzłów i krawędzi reprezentujących fakty, atrybuty i relacje.", "Must Have"],
    ["WF_07", "Moduł Wnioskujący",
     "System musi wspierać nakładanie macierzy adaptacyjnych (LoRA) na bazowe wagi modelu w celu sterowania ustrukturyzowanym procesem generacji.", "Should Have — poza zakresem implementacji"],
    ["WF_08", "Baza Grafowa + Orkiestracja",
     "System musi ograniczać kontekst agenta do wiedzy, do której agent ma prawo w danej turze, wyznaczanej przez topologię grafu oraz poziom widoczności.", "Must Have"],
    ["WF_09", "Baza Grafowa + Orkiestracja",
     "System musi prowadzić cykl życia zadań agenta (wybór, zajęcie, realizacja, zakończenie) i uniemożliwiać modelowi tworzenie zadań poza tą ścieżką.", "Must Have"],
    ["WF_10", "Moduł Wnioskujący",
     "System musi umożliwiać asynchroniczną refleksję narratora, której wynik jest propozycją zapisu podlegającą tej samej walidacji co decyzje agentów.", "Could Have"],
]

TABLE22 = [
    ["Identyfikator", "Kategoria", "Opis Wymagania"],
    ["WN_01", "Wydajność / Latencja",
     "Wskaźnik Time-To-First-Token (TTFT) dla zapytań orkiestratora nie powinien przekraczać 1500 ms, aby zminimalizować asynchroniczne blokowanie symulacji."],
    ["WN_02", "Użycie zasobów (VRAM)",
     "System nie może wymagać lokalnego GPU: musi działać z dostawcą API. W wariancie z modelem lokalnym musi obsługiwać dostawcę w kwantyzacji 4-bitowej, aby zmieścić się w budżecie VRAM."],
    ["WN_03", "Niezawodność",
     "Współczynnik fałszywych dopasowań (rozmycia kontekstu) podczas odzyskiwania historii postaci musi być drastycznie zredukowany w stosunku do tradycyjnego wektorowego RAG, polegając na deterministycznym parsowaniu ścieżek grafowych."],
    ["WN_04", "Skalowalność okna kontekstowego",
     "Architektura orkiestracji musi ograniczać rozmiar bufora pamięci w oknie kontekstowym, dostarczając modelowi wyłącznie niezbędne, przefiltrowane dane (Graph Traversal), aby zapobiec degradacji precyzji wnioskowania (Lost in the Middle)."],
    ["WN_05", "Architektura (Elastyczność wdrożenia)",
     "System musi umożliwiać pełne wdrożenie lokalne (baza danych, orkiestrator i oba modele) oraz niezależne korzystanie z modeli przez API. Wybór trybu jest konfiguracją, a nie zmianą kodu; tryb lokalny musi działać bez dostępu do sieci."],
    ["WN_06", "Skalowalność",
     "System musi umożliwiać przeprowadzenie stu przebiegów symulacji dla około 1000 agentów w akceptowalnym czasie na jednym hoście, dzięki selektywnej aktywacji poznawczej i przetwarzaniu wsadowemu."],
    ["WN_07", "Powtarzalność i audytowalność",
     "Każda tura musi być odtwarzalna na podstawie zapisanego ziarna i śladu decyzji, a każda zmiana stanu musi mieć wpis audytowy pozwalający ustalić jej pochodzenie."],
]

TITLE_PAGE = [
    ("inst", "W A R S Z A W S K A"),
    ("inst", "W Y Ż S Z A  S Z K O Ł A  I N F O R M A T Y K I"),
    ("blank", ""),
    ("inst2", "PRACA DYPLOMOWA"),
    ("inst2", "STUDIA PIERWSZEGO STOPNIA"),
    ("blank", ""),
    ("blank", ""),
    ("author", "Marcin Nisio"),
    ("author", "Numer albumu 10631"),
    ("blank", ""),
    ("title", "Wykorzystanie grafowych baz danych i wielkich modeli językowych do budowy autonomicznych agentów ze spójną pamięcią długoterminową"),
    ("blank", ""),
    ("blank", ""),
    ("author", "Promotor:"),
    ("author", "mgr inż. Ptasznik Andrzej"),
    ("blank", ""),
    ("blank", ""),
    ("small", "Praca spełnia wymagania stawiane pracom dyplomowym na studiach pierwszego stopnia."),
    ("blank", ""),
    ("blank", ""),
    ("blank", ""),
    ("inst2", "W A R S Z A W A  2026"),
]

# Statement paragraphs that were bulleted / numbered in Pages.
LIST_PREFIXES = (
    "Zaprojektowanie rygorystycznego potoku danych",
    "Architekturę wstrzykiwania kontekstu",
    "Sterowanie formatowaniem wyjścia",
    "Implementację wizualnego środowiska testowego",
    "Ekstrakcja Zdarzenia",
    "Odpytywanie SSoT",
    "Wstrzyknięcie Kontekstu",
    "Walidacja i Zmiana Stanu",
    "Dyspozycja (Execution)",
    "Inicjalizacja profilu agenta",
    "Aktualizacja wektora stanu",
    "Generowanie planu akcji",
    "Rozpoczęcie wątku",
    "Wygenerowanie przez orkiestrator",
    "Złożenie wektora wejściowego",
    "Przekazanie danych do Modułu",
    "Węzeł decyzyjny",
    "Jeśli struktura jest nieprawidłowa",
    "Jeśli struktura jest prawidłowa",
    "Zakończenie aktywności",
)


# --------------------------------------------------------------------------
# 3. Paragraph model
# --------------------------------------------------------------------------

H1_RE = re.compile(r"^(\d+)\.\s+(.+)$")
H2_RE = re.compile(r"^(\d+\.\d+)\.\s+(.+)$")
H3_RE = re.compile(r"^(\d+\.\d+\.\d+)\.\s+(.+)$")


def clean_paragraph(p: str) -> str:
    p = p.replace("\t", " ")
    p = re.sub(r"[ ]{2,}", " ", p)
    return p.strip()


def build_blocks(text: str):
    start = text.find("W A R S Z A W S K A")
    end_marker = "Zakończenie aktywności po potwierdzeniu zapisu."
    end = text.find(end_marker)
    if start < 0 or end < 0:
        raise SystemExit("could not locate the body in Document.iwa")
    body = text[start:end + len(end_marker)]
    paragraphs = [clean_paragraph(p) for p in body.split("\n")]

    blocks = []
    i = 0
    # --- title page -------------------------------------------------------
    blocks.append({"kind": "titlepage"})
    while i < len(paragraphs) and not ("W A R S Z A W A" in paragraphs[i] and "2026" in paragraphs[i]):
        i += 1
    i += 1
    # skip the table-of-contents field cache until the first body paragraph
    while i < len(paragraphs) and not paragraphs[i].startswith("Rozwój wielkich modeli"):
        i += 1

    # --- restored chapter/section titles (present in the ToC, missing in body)
    blocks.append({"kind": "h1", "text": "1. Wprowadzenie teoretyczne"})
    blocks.append({"kind": "h2", "text": "1.1. Wyzwania w utrzymaniu integralności danych w architekturach wieloagentowych"})

    def last_text():
        return blocks[-1].get("text", "") if blocks else ""

    while i < len(paragraphs):
        p = paragraphs[i]
        i += 1
        if not p or p == "*":
            continue

        prev = last_text().replace("\ufffc", "").strip()

        # anchors that occupy their own paragraph (tables, display formula)
        if p.strip() == "\ufffc":
            if prev.endswith("w tabeli 1."):
                blocks.append({"kind": "table", "caption": "Tabela 1 – Porównanie istniejących rozwiązań", "rows": TABLE1, "widths": (3.6, 6.0, 6.0), "font": 9})
            elif "Tabeli 2.1" in prev:
                blocks.append({"kind": "table", "caption": "Tabela 2.1. Specyfikacja wymagań funkcjonalnych", "rows": TABLE21, "widths": (2.2, 3.4, 8.4, 2.0), "font": 9})
            elif "Tabeli 2.2" in prev:
                blocks.append({"kind": "table", "caption": "Tabela 2.2. Specyfikacja wymagań niefunkcjonalnych", "rows": TABLE22, "widths": (2.2, 3.4, 10.4), "font": 9})
            elif prev.endswith("obliczane jako:"):
                blocks.append({"kind": "display_equation", "text": "h = Wx + ΔWx = Wx + BAx"})
            continue

        # figures anchored at the end of the preceding paragraph
        if prev.endswith("Rysunku 1.1."):
            blocks.append({"kind": "figure", "fig": "fig1_1"})
        elif prev.endswith("Rysunku 1.2."):
            blocks.append({"kind": "figure", "fig": "fig1_2"})
        elif prev.endswith("Rysunku 1.3."):
            blocks.append({"kind": "figure", "fig": "fig1_3"})
        elif prev.endswith("Rysunku 1.4."):
            blocks.append({"kind": "figure", "fig": "fig1_4"})
        elif prev.endswith("JSON-a."):
            blocks.append({"kind": "figure", "fig": "fig2_1"})

        m3 = H3_RE.match(p)
        m2 = H2_RE.match(p)
        m1 = H1_RE.match(p)
        if m3:
            blocks.append({"kind": "h3", "text": p})
        elif m2:
            blocks.append({"kind": "h2", "text": p})
        elif m1:
            blocks.append({"kind": "h1", "text": p})
        elif p == "Wnioski z przeprowadzonej analizy":
            blocks.append({"kind": "h3", "text": p})
        elif p.startswith("Rys."):
            blocks.append({"kind": "figcaption", "text": p})
        elif p.startswith(LIST_PREFIXES):
            blocks.append({"kind": "list", "text": p, "auto_lead": True})
        elif p.startswith("Zamiast aktualizować"):
            blocks.append({"kind": "equations_paragraph", "text": p})
        elif p.startswith("Schemat architektoniczny metody LoRA"):
            blocks.append({"kind": "body", "text": p})
        else:
            blocks.append({"kind": "body", "text": p})
    return blocks



RENAMES = {
    "2.2. Analiza wymagań funkcjonalnych": "2.3. Analiza wymagań funkcjonalnych",
    "2.3. Analiza wymagań niefunkcjonalnych": "2.4. Analiza wymagań niefunkcjonalnych",
    "2.4. Architektura przepływu danych (Data Flow Analysis)": "2.5. Architektura przepływu danych (Data Flow Analysis)",
    "2.5. Modelowanie systemu (UML)": "2.6. Modelowanie systemu (UML)",
    "2.5.1. Model przypadków użycia (Use Case)": "2.6.1. Model przypadków użycia (Use Case)",
    "2.5.2. Diagram aktywności": "2.6.2. Diagram aktywności",
}

REWRITES = [
    ("podrozdziale 2.4", "podrozdziale 2.5"),
    ("Implementację wizualnego środowiska testowego: Opracowanie prostej aplikacji symulacyjnej, pełniącej rolę graficznego interfejsu weryfikacyjnego. Umożliwi ona użytkownikowi bezpośrednią interakcję z modułem orkiestracji oraz ciągły, wizualny podgląd zachowań i zmian wektora stanu agentów autonomicznych w czasie rzeczywistym.",
     "Implementację referencyjnego adaptera środowiska i przeglądarki śladów: Opracowanie prostego adaptera symulacyjnego oraz narzędzia do przeglądania zapisanych tur, umożliwiającego weryfikację decyzji agentów, zmian stanu i kontekstu przekazanego modelowi, bez konieczności budowania graficznego interfejsu użytkownika."),
    ("Sterowanie formatowaniem wyjścia: Zastosowanie technik inżynierii danych i dostrajania (Fine-Tuning) do wymuszenia na modelu generatywnym zwracania danych w ścisłym, parsowalnym formacie (np. JSON), co umożliwi bezawaryjną komunikację z silnikiem symulacyjnym.",
     "Sterowanie formatowaniem wyjścia: Zastosowanie modelu w kwantyzacji 4-bitowej oraz dekodowania ograniczonego gramatyką do wymuszenia na modelu generatywnym zwracania danych w ścisłym, parsowalnym formacie (np. JSON), co umożliwi bezawaryjną komunikację z silnikiem symulacyjnym."),
    ("Wykorzystując wytrenowane wagi LoRA (Supervised Fine-Tuning), model przeprowadza dedukcję",
     "Wykorzystując model 4-bit z dekodowaniem ograniczonym gramatyką, model przeprowadza dedukcję"),
    ("aplikuje wagi adaptacyjne (LoRA) i generuje ciąg znaków",
     "stosuje dekodowanie ograniczone gramatyką i generuje ciąg znaków"),
    ("nadzorowanie procesu dostrajania (Fine-Tuning) modeli językowych",
     "nadzorowanie wersji promptów i schematów wyjścia"),
    ("Projektowana architektura powinna eliminować problem zamkniętego ekosystemu poprzez wykorzystanie modeli działających lokalnie lub we własnym środowisku wykonawczym.",
     "Projektowana architektura powinna eliminować problem zamkniętego ekosystemu poprzez rozdzielenie warstwy modeli od warstwy stanu i umożliwienie zarówno wnioskowania lokalnego, jak i korzystania z modeli przez API. O wyborze trybu decyduje integrator, a nie dostawca platformy, przy zachowaniu tego samego kontraktu danych."),
    ("Moduł Wnioskujący (LLM Inference Engine): Samodzielny węzeł obliczeniowy wyposażony w lokalnie hostowany wielki model językowy.",
     "Moduł Wnioskujący (LLM API): Zewnętrzna usługa obliczeniowa udostępniająca wielki model językowy, uruchamiany lokalnie albo przez API; wybór jest elementem konfiguracji wdrożenia. Moduł ten nie wchodzi w skład rdzenia systemu."),
    ("wyposażony w lokalnie hostowany wielki model językowy",
     "wyposażony w wielki model językowy uruchamiany lokalnie albo udostępniany przez API (wybór jest elementem konfiguracji wdrożenia)"),
    ("(ang. Single Source of Truth, SSoT).",
     "(ang. Single Source of Truth, SSoT). Celem pracy jest zaprojektowanie i implementacja architektury orkiestracji wieloagentowej, wykorzystującej grafową bazę danych jako centralne, spójne źródło prawdy (SSoT) oraz modele LLM do autonomicznego wnioskowania."),
]


def normalise_blocks(blocks):
    for b in blocks:
        if "text" in b:
            t = RENAMES.get(b["text"], b["text"])
            for old, new in REWRITES:
                t = t.replace(old, new)
            b["text"] = t
    return blocks


def _strip_md(text: str) -> str:
    return text.replace("**", "").replace("*", "").replace("`", "")


def _table_block(lines):
    rows = [c.strip() for c in lines[0].strip().strip("|").split("|")]
    body = []
    for line in lines[1:]:
        if line.strip().startswith("|") and "---" not in line:
            body.append([c.strip() for c in line.strip().strip("|").split("|")])
    floors = []
    desired = []
    for idx in range(len(rows)):
        header_word = max((len(w) for w in _strip_md(rows[idx]).split()), default=4)
        longest = max(len(_strip_md(r[idx])) if idx < len(r) else 0 for r in [rows] + body)
        floor_cm = max(1.6, min(3.0, header_word * 0.17 + 0.45))
        desired_cm = max(floor_cm, (longest ** 0.72) / 2.2)
        floors.append(floor_cm)
        desired.append(desired_cm)
    total_floor = sum(floors)
    if total_floor >= 15.5:
        scale = 15.5 / total_floor
        widths = tuple(round(f * scale, 1) for f in floors)
    else:
        extra = 15.5 - total_floor
        slack = [max(0.0, d - f) for d, f in zip(desired, floors)]
        total_slack = sum(slack)
        widths = tuple(
            round(f + (extra * s / total_slack if total_slack > 0 else extra / len(floors)), 1)
            for f, s in zip(floors, slack)
        )
    return rows, body, widths


ORDERED_LIST_RE = re.compile(r"^(\d+)\.\s+(.+)$")
REAL_FIGURES = {"1.1", "1.2", "1.3", "1.4", "2.1"}


def _is_prose_line(line: str) -> bool:
    s = line.strip()
    if not s:
        return False
    if s.startswith(("#", "```", "[RYS:", "Tabela ", "|")):
        return False
    if line.lstrip().startswith("- "):
        return False
    return not ORDERED_LIST_RE.match(line)


def parse_markdown(path):
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    blocks = []
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        if line.startswith("#### "):
            blocks.append({"kind": "h3", "text": line[5:].strip()})
        elif line.startswith("### "):
            blocks.append({"kind": "h2", "text": line[4:].strip()})
        elif line.startswith("## "):
            blocks.append({"kind": "h1", "text": line[3:].strip()})
        elif line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i].rstrip())
                i += 1
            blocks.append({"kind": "code", "lines": code})
        elif line.lstrip().startswith("- "):
            while i < len(lines) and lines[i].lstrip().startswith("- "):
                raw_line = lines[i].rstrip()
                indent_spaces = len(raw_line) - len(raw_line.lstrip(" "))
                item = {"kind": "list", "text": raw_line.lstrip()[2:].strip()}
                if indent_spaces >= 2:
                    item["sub"] = True
                blocks.append(item)
                i += 1
            continue
        elif (om := ORDERED_LIST_RE.match(line)):
            blocks.append({"kind": "ordered_list", "num": om.group(1), "text": om.group(2).strip()})
        elif line.startswith("[RYS:"):
            inner = line[5:].rstrip("]")
            num_raw, _, caption = inner.partition("|")
            num = num_raw.strip()
            if num in REAL_FIGURES:
                blocks.append({"kind": "figure", "fig": f"fig{num.replace('.', '_')}"})
            else:
                blocks.append({"kind": "figplaceholder", "num": num, "caption": caption.strip()})
        elif line.startswith("Tabela "):
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            if j < len(lines) and lines[j].strip().startswith("|"):
                caption = line.strip()
                tbl = []
                while j < len(lines) and lines[j].strip().startswith("|"):
                    tbl.append(lines[j].strip())
                    j += 1
                rows, body, widths = _table_block(tbl)
                blocks.append({"kind": "table", "caption": caption, "rows": [rows] + body,
                               "widths": widths, "font": 9})
                i = j
                continue
            para_lines = [line.strip()]
            i += 1
            while i < len(lines):
                nxt = lines[i].rstrip()
                if not _is_prose_line(nxt):
                    break
                para_lines.append(nxt.strip())
                i += 1
            blocks.append({"kind": "body", "text": " ".join(para_lines)})
            continue
        elif line.strip().startswith("|"):
            tbl = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                tbl.append(lines[i].strip())
                i += 1
            rows, body, widths = _table_block(tbl)
            blocks.append({"kind": "table", "caption": "", "rows": [rows] + body,
                           "widths": widths, "font": 9})
            continue
        else:
            para_lines = [line.strip()]
            i += 1
            while i < len(lines):
                nxt = lines[i].rstrip()
                if not _is_prose_line(nxt):
                    break
                para_lines.append(nxt.strip())
                i += 1
            blocks.append({"kind": "body", "text": " ".join(para_lines)})
            continue
        i += 1
    return blocks

# --------------------------------------------------------------------------
# 4. DOCX generation (raw OOXML, no external dependencies)
# --------------------------------------------------------------------------

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
R = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
NS_DECL = (W + " " + R +
           ' xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
           ' xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
           ' xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"')

EMU_CM = 360000


def run(text, bold=False, italic=False, sup=False, size=None, font=None, color=None):
    rpr = []
    if font:
        rpr.append(f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>')
    if bold:
        rpr.append("<w:b/><w:bCs/>")
    if italic:
        rpr.append("<w:i/><w:iCs/>")
    if color:
        rpr.append(f'<w:color w:val="{color}"/>')
    if size:
        rpr.append(f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
    if sup:
        rpr.append('<w:vertAlign w:val="superscript"/>')
    props = f"<w:rPr>{''.join(rpr)}</w:rPr>" if rpr else ""
    return f'<w:r>{props}<w:t xml:space="preserve">{escape(text)}</w:t></w:r>'


def para(content="", style=None, align=None, spacing=None, before=None, after=None,
         indent=None, keep_next=False, page_break=False, num=False, line=None, ilvl=0):
    ppr = []
    if style:
        ppr.append(f'<w:pStyle w:val="{style}"/>')
    if keep_next:
        ppr.append("<w:keepNext/>")
    if page_break:
        ppr.append("<w:pageBreakBefore/>")
    if num:
        ppr.append(f'<w:numPr><w:ilvl w:val="{ilvl}"/><w:numId w:val="1"/></w:numPr>')
    if spacing or before is not None or after is not None or line:
        attrs = ""
        if before is not None:
            attrs += f' w:before="{before}"'
        if after is not None:
            attrs += f' w:after="{after}"'
        if line:
            attrs += f' w:line="{line}" w:lineRule="auto"'
        ppr.append(f"<w:spacing{attrs}/>")
    if indent is not None:
        ppr.append(f'<w:ind w:left="{indent}" w:hanging="283"/>')
    if align:
        ppr.append(f'<w:jc w:val="{align}"/>')
    props = f"<w:pPr>{''.join(ppr)}</w:pPr>" if ppr else ""
    return f"<w:p>{props}{content}</w:p>"


def drawing(rel_id, ext_id, name, descr, cx, cy):
    return (
        '<w:r><w:drawing>'
        '<wp:inline distT="0" distB="0" distL="0" distR="0">'
        f'<wp:extent cx="{cx}" cy="{cy}"/>'
        f'<wp:docPr id="{ext_id}" name="Picture {ext_id}" descr="{escape(descr)}"/>'
        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
        "<pic:pic>"
        f'<pic:nvPicPr><pic:cNvPr id="{ext_id}" name="{escape(name)}"/><pic:cNvPicPr/></pic:nvPicPr>'
        f'<pic:blipFill><a:blip r:embed="{rel_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
        '<pic:spPr><a:xfrm><a:off x="0" y="0"/>'
        f'<a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr>'
        "</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>"
    )


def png_size(path):
    with open(path, "rb") as fh:
        data = fh.read(33)
    w, h = struct.unpack(">II", data[16:24])
    return w, h


def table_xml(rows, widths_cm, font_pt):
    total = sum(widths_cm)
    grid = "".join(f'<w:gridCol w:w="{int(cm / total * 9050)}"/>' for cm in widths_cm)
    out = [
        "<w:tbl>",
        '<w:tblPr><w:tblW w:w="5000" w:type="pct"/>'
        '<w:tblBorders>'
        '<w:top w:val="single" w:sz="6" w:space="0" w:color="808080"/>'
        '<w:left w:val="single" w:sz="6" w:space="0" w:color="808080"/>'
        '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="808080"/>'
        '<w:right w:val="single" w:sz="6" w:space="0" w:color="808080"/>'
        '<w:insideH w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>'
        '<w:insideV w:val="single" w:sz="4" w:space="0" w:color="A6A6A6"/>'
        "</w:tblBorders>"
        '<w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="80" w:type="dxa"/><w:left w:w="110" w:type="dxa"/>'
        '<w:bottom w:w="80" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar>'
        "</w:tblPr>",
        f"<w:tblGrid>{grid}</w:tblGrid>",
    ]
    for r_idx, row in enumerate(rows):
        header = r_idx == 0
        trpr = "<w:trPr><w:tblHeader/><w:cantSplit/></w:trPr>" if header else "<w:trPr><w:cantSplit/></w:trPr>"
        out.append(f"<w:tr>{trpr}")
        for c_idx, cell in enumerate(row):
            width = int(widths_cm[c_idx] / total * 9050)
            shade = '<w:shd w:val="clear" w:color="auto" w:fill="EDEDED"/>' if header else ""
            p = para(inline_runs(cell, bold=header, size=int(font_pt * 2)), align="left",
                     before=0, after=0, line=260)
            out.append(
                f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/>{shade}'
                '<w:vAlign w:val="center"/></w:tcPr>'
                f"{p}</w:tc>"
            )
        out.append("</w:tr>")
    out.append("</w:tbl>")
    return "".join(out)


def equation_runs(kind):
    """Inline math from the Pages equation objects (alt text was in the bundle)."""
    if kind == 0:  # W
        return run("W ∈ ℝ", italic=True, size=22) + run("d×k", sup=True, size=18)
    if kind == 1:  # A
        return run("A ∈ ℝ", italic=True, size=22) + run("r×k", sup=True, size=18)
    if kind == 2:  # B
        return run("B ∈ ℝ", italic=True, size=22) + run("d×r", sup=True, size=18)
    return run("r ≪ min(d,k)", italic=True, size=22)


def equations_paragraph(text):
    """Rebuild the LoRA paragraph from the four inline equation objects.
    Formula text is the alt text stored with the equations in the bundle."""
    parts = text.split("\ufffc")
    xml = []
    for idx, chunk in enumerate(parts):
        chunk = chunk.replace("\ufffc", "")
        if chunk:
            xml.append(run(chunk))
        if idx < len(parts) - 1:
            xml.append(equation_runs(idx))
    return para("".join(xml), align="both", before=0, after=120, line=360)



INLINE_TOKEN_RE = re.compile(
    r"`([^`\n]+)`"
    r"|\*\*(.+?)\*\*"
    r"|(?<!\*)\*(?!\*)([^*\n]+?)(?<!\*)\*(?!\*)"
)


def inline_runs(text, bold=False, italic=False, size=None, font=None, color=None):
    out = []
    pos = 0
    for m in INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            out.append(run(text[pos:m.start()], bold=bold, italic=italic, size=size, font=font, color=color))
        if m.group(1) is not None:
            out.append(run(m.group(1), bold=bold, italic=italic, size=size, font="Courier New", color=color))
        elif m.group(2) is not None:
            out.append(inline_runs(m.group(2), bold=True, italic=italic, size=size, font=font, color=color))
        else:
            out.append(inline_runs(m.group(3), bold=bold, italic=True, size=size, font=font, color=color))
        pos = m.end()
    if pos < len(text):
        out.append(run(text[pos:], bold=bold, italic=italic, size=size, font=font, color=color))
    return "".join(out)


def code_para(line):
    ppr = ('<w:pPr><w:shd w:val="clear" w:color="auto" w:fill="F4F4F4"/>'
           '<w:ind w:left="283"/><w:spacing w:before="0" w:after="0" w:line="240" w:lineRule="auto"/>'
           '<w:jc w:val="left"/></w:pPr>')
    txt = line if line.strip() else " "
    return ('<w:p>' + ppr +
            '<w:r><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New"/><w:sz w:val="17"/><w:szCs w:val="17"/></w:rPr>'
            f'<w:t xml:space="preserve">{escape(txt)}</w:t></w:r></w:p>')


def placeholder_xml(block):
    height = 2551  # 4.5 cm
    label = f'miejsce na rysunek {block["num"]} — do wykonania'
    return (
        '<w:tbl><w:tblPr><w:tblW w:w="5000" w:type="pct"/><w:tblBorders>'
        '<w:top w:val="dashed" w:sz="6" w:space="0" w:color="A6A6A6"/>'
        '<w:left w:val="dashed" w:sz="6" w:space="0" w:color="A6A6A6"/>'
        '<w:bottom w:val="dashed" w:sz="6" w:space="0" w:color="A6A6A6"/>'
        '<w:right w:val="dashed" w:sz="6" w:space="0" w:color="A6A6A6"/>'
        '</w:tblBorders></w:tblPr>'
        '<w:tblGrid><w:gridCol w:w="9050"/></w:tblGrid>'
        f'<w:tr><w:trPr><w:trHeight w:val="{height}" w:hRule="atLeast"/></w:trPr>'
        '<w:tc><w:tcPr><w:tcW w:w="9050" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'
        + para(run(label, italic=True, size=18, color="808080"), align="center", before=0, after=0, line=240) +
        '</w:tc></w:tr></w:tbl>'
    )

def build_document(blocks, media_rel, media_paths, toc_entries):
    body = []
    bookmarks = {text: name for _lvl, text, name in toc_entries}
    docpr_id = 1
    first_h1 = True

    for block_index, b in enumerate(blocks):
        kind = b["kind"]
        if kind == "titlepage":
            for style, text in TITLE_PAGE:
                if style == "blank":
                    body.append(para("", before=0, after=0, line=240))
                elif style == "inst":
                    body.append(para(run(text, size=24), align="center", before=0, after=60, line=240))
                elif style == "inst2":
                    body.append(para(run(text, bold=True, size=24), align="center", before=120, after=120, line=240))
                elif style == "author":
                    body.append(para(run(text, size=24), align="center", before=0, after=60, line=240))
                elif style == "title":
                    body.append(para(run(text, bold=True, size=32), align="center", before=240, after=240, line=300))
                elif style == "small":
                    body.append(para(run(text, italic=True, size=20), align="center", before=0, after=0, line=240))
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        elif kind == "toc":
            pass
        elif kind == "h1":
            pb = not first_h1
            first_h1 = False
            bm = bookmarks.get(b["text"], "")
            mark = (f'<w:bookmarkStart w:id="{900000 + block_index}" w:name="{bm}"/>' if bm else "")
            mark_end = (f'<w:bookmarkEnd w:id="{900000 + block_index}"/>' if bm else "")
            body.append(para(mark + run(b["text"].replace("\ufffc", ""), size=28) + mark_end, style="Heading1", page_break=pb, before=0, after=240))
        elif kind == "h2":
            bm = bookmarks.get(b["text"], "")
            mark = (f'<w:bookmarkStart w:id="{900000 + block_index}" w:name="{bm}"/>' if bm else "")
            mark_end = (f'<w:bookmarkEnd w:id="{900000 + block_index}"/>' if bm else "")
            body.append(para(mark + run(b["text"].replace("\ufffc", ""), size=26) + mark_end, style="Heading2", before=240, after=120, keep_next=True))
        elif kind == "h3":
            bm = bookmarks.get(b["text"], "")
            mark = (f'<w:bookmarkStart w:id="{900000 + block_index}" w:name="{bm}"/>' if bm else "")
            mark_end = (f'<w:bookmarkEnd w:id="{900000 + block_index}"/>' if bm else "")
            body.append(para(mark + run(b["text"].replace("\ufffc", ""), size=24, bold=True) + mark_end, style="Heading3", before=200, after=100, keep_next=True))
        elif kind == "body":
            text = b["text"].replace("\ufffc", "").replace("Rysunek 2.X", "Rysunek 2.1")
            body.append(para(inline_runs(text), align="both", after=120))
        elif kind == "equations_paragraph":
            body.append(equations_paragraph(b["text"]))
        elif kind == "display_equation":
            body.append(para(run(b["text"], italic=True, size=24), align="center", before=60, after=180, line=240))
        elif kind == "list":
            text = b["text"].replace("\ufffc", "").replace("Rysunek 2.X", "Rysunek 2.1")
            if b.get("auto_lead"):
                lead, sep, rest = text.partition(": ")
                if sep and len(lead) <= 90:
                    content = run(lead + ":", bold=True) + inline_runs(" " + rest)
                else:
                    content = inline_runs(text)
            else:
                content = inline_runs(text)
            body.append(para(content, align="both", before=0, after=80, indent=567, num=True,
                             ilvl=1 if b.get("sub") else 0))
        elif kind == "ordered_list":
            text = b["text"].replace("\ufffc", "").replace("Rysunek 2.X", "Rysunek 2.1")
            content = run(f'{b["num"]}. ') + inline_runs(text)
            body.append(para(content, align="both", before=0, after=80, indent=567))
        elif kind == "figure":
            key = b["fig"]
            filename, caption = FIGURES[key]
            rel_id = media_rel[key]
            path = media_paths[key]
            px_w, px_h = png_size(path)
            max_w = int(15.2 * EMU_CM)
            max_h = int(19.5 * EMU_CM)
            scale = min(max_w / px_w, max_h / px_h)
            cx, cy = int(px_w * scale), int(px_h * scale)
            body.append(para(drawing(rel_id, docpr_id, filename, caption, cx, cy),
                             align="center", before=120, after=60, keep_next=True))
            docpr_id += 1
            body.append(para(run(caption, size=19), style="Caption", align="center", before=0, after=20, keep_next=True))
            body.append(para(run(FIG_SOURCES[key], size=18, italic=True), align="center", before=0, after=200))
        elif kind == "figcaption":
            if b["text"] not in [FIGURES[k][1] for k in FIGURES]:
                body.append(para(run(b["text"], size=19, italic=True), align="center", before=0, after=200))
        elif kind == "code":
            for line in b["lines"]:
                body.append(code_para(line))
            body.append(para("", before=0, after=120, line=240))
        elif kind == "figplaceholder":
            body.append(placeholder_xml(b))
            body.append(para(run(f'Rys. {b["num"]}. {b["caption"]}', size=19), align="center", before=60, after=20, keep_next=True))
            body.append(para(run("Źródło: opracowanie własne.", size=18, italic=True), align="center", before=0, after=200))
        elif kind == "table":
            if b.get("caption"):
                body.append(para(inline_runs(b["caption"], bold=True, size=20), align="center", before=180, after=80, keep_next=True))
            body.append(table_xml(b["rows"], b["widths"], b["font"]))
            body.append(para("", before=0, after=120, line=240))
    return "".join(body)


STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:docDefaults>
 <w:rPrDefault><w:rPr>
  <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/>
  <w:sz w:val="24"/><w:szCs w:val="24"/><w:lang w:val="pl-PL" w:eastAsia="pl-PL" w:bidi="ar-SA"/>
 </w:rPr></w:rPrDefault>
 <w:pPrDefault><w:pPr><w:spacing w:before="0" w:after="120" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr></w:pPrDefault>
</w:docDefaults>
<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>
 <w:pPr><w:spacing w:before="0" w:after="120" w:line="360" w:lineRule="auto"/><w:jc w:val="both"/></w:pPr>
 <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/><w:sz w:val="24"/><w:lang w:val="pl-PL"/></w:rPr>
</w:style>
<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:spacing w:before="480" w:after="240" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/><w:outlineLvl w:val="0"/></w:pPr>
 <w:rPr><w:b/><w:bCs/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>
</w:style>
<w:style w:type="paragraph" w:styleId="Heading2"><w:name w:val="heading 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:spacing w:before="240" w:after="120" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/><w:outlineLvl w:val="1"/></w:pPr>
 <w:rPr><w:b/><w:bCs/><w:sz w:val="26"/><w:szCs w:val="26"/></w:rPr>
</w:style>
<w:style w:type="paragraph" w:styleId="Heading3"><w:name w:val="heading 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:keepNext/><w:spacing w:before="200" w:after="100" w:line="240" w:lineRule="auto"/><w:jc w:val="left"/><w:outlineLvl w:val="2"/></w:pPr>
 <w:rPr><w:b/><w:i/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
</w:style>
<w:style w:type="paragraph" w:styleId="TOCHeading"><w:name w:val="TOC Heading"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>\n <w:pPr><w:keepNext/><w:spacing w:before="0" w:after="240" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>\n <w:rPr><w:b/><w:sz w:val="28"/><w:szCs w:val="28"/></w:rPr>\n</w:style>\n<w:style w:type="paragraph" w:styleId="TOC1"><w:name w:val="toc 1"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:spacing w:before="120" w:after="40" w:line="300" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>
 <w:rPr><w:b/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
</w:style>
<w:style w:type="paragraph" w:styleId="TOC2"><w:name w:val="toc 2"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:ind w:left="283"/><w:spacing w:before="0" w:after="40" w:line="300" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>
 <w:rPr><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>
</w:style>
<w:style w:type="paragraph" w:styleId="TOC3"><w:name w:val="toc 3"/><w:basedOn w:val="Normal"/><w:next w:val="Normal"/><w:qFormat/>
 <w:pPr><w:ind w:left="566"/><w:spacing w:before="0" w:after="40" w:line="300" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr>
 <w:rPr><w:sz w:val="22"/><w:szCs w:val="22"/></w:rPr>
</w:style>
<w:style w:type="paragraph" w:styleId="Caption"><w:name w:val="caption"/><w:basedOn w:val="Normal"/><w:qFormat/>
 <w:pPr><w:spacing w:before="0" w:after="40" w:line="240" w:lineRule="auto"/><w:jc w:val="center"/></w:pPr>
 <w:rPr><w:i/><w:sz w:val="19"/><w:szCs w:val="19"/></w:rPr>
</w:style>
</w:styles>"""

NUMBERING = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:numbering xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
<w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>
 <w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/>
  <w:pPr><w:ind w:left="720" w:hanging="360"/></w:pPr>
  <w:rPr><w:rFonts w:ascii="Symbol" w:hAnsi="Symbol" w:hint="default"/></w:rPr></w:lvl>
 <w:lvl w:ilvl="1"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="\u2013"/><w:lvlJc w:val="left"/>
  <w:pPr><w:ind w:left="1080" w:hanging="360"/></w:pPr>
  <w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:hint="default"/></w:rPr></w:lvl>
</w:abstractNum>
<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>
</w:numbering>"""

SETTINGS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
 <w:zoom w:percent="100"/><w:updateFields w:val="true"/><w:defaultTabStop w:val="708"/>
 <w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat>
 <w:themeFontLang w:val="pl-PL"/>
</w:settings>"""

FONTTABLE = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:fonts xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
 <w:font w:name="Times New Roman"><w:panose1 w:val="02020603050405020304"/><w:charset w:val="00"/><w:family w:val="roman"/><w:pitch w:val="variable"/></w:font>
 <w:font w:name="Symbol"><w:panose1 w:val="05050102010706020507"/><w:charset w:val="02"/><w:family w:val="roman"/><w:pitch w:val="variable"/></w:font>
 <w:font w:name="Courier New"><w:panose1 w:val="02070309020205020404"/><w:charset w:val="00"/><w:family w:val="modern"/><w:pitch w:val="fixed"/></w:font>
</w:fonts>"""


def footer_xml():
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:ftr {W}><w:p><w:pPr><w:jc w:val="center"/></w:pPr>'
            '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t xml:space="preserve">Strona </w:t></w:r>'
            '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            '<w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            '<w:r><w:t>1</w:t></w:r>'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
            '<w:r><w:rPr><w:sz w:val="20"/></w:rPr><w:t xml:space="preserve"> z </w:t></w:r>'
            '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            '<w:r><w:instrText xml:space="preserve"> NUMPAGES </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            '<w:r><w:t>1</w:t></w:r>'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>')


def toc_xml(entries):
    rows = []
    for level, text, bookmark in entries:
        style = {"h1": "TOC1", "h2": "TOC2", "h3": "TOC3"}[level]
        rows.append(
            '<w:p><w:pPr>'
            f'<w:pStyle w:val="{style}"/>'
            '<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9026"/></w:tabs>'
            '<w:spacing w:before="0" w:after="40" w:line="300" w:lineRule="auto"/>'
            '<w:jc w:val="left"/></w:pPr>'
            + run(text) +
            '<w:r><w:tab/></w:r>'
            '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
            f'<w:r><w:instrText xml:space="preserve"> PAGEREF {bookmark} \\h </w:instrText></w:r>'
            '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
            '<w:r><w:t>1</w:t></w:r>'
            '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
            '</w:p>'
        )
    return (
        para(run("Spis treści", size=28), style="TOCHeading", align="center", before=0, after=240)
        + "".join(rows)
        + '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
    )


def generate(blocks, out_path, media_paths):
    rels = []
    media_parts = {}
    media_rel = {}
    for idx, (key, (filename, _caption)) in enumerate(FIGURES.items(), start=1):
        rel_id = f"rIdImg{idx}"
        media_rel[key] = rel_id
        target = f"media/image{idx}.png"
        media_parts[target] = media_paths[key]
        rels.append(f'<Relationship Id="{rel_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{target}"/>')

    toc_entries = []
    for idx, b in enumerate(blocks):
        if b["kind"] in ("h1", "h2", "h3"):
            toc_entries.append((b["kind"], b["text"], f"_Toc{900000 + idx}"))
    body_xml = build_document(blocks, media_rel, media_paths, toc_entries)
    # insert the TOC right after the title page (first page break)
    marker = '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
    pos = body_xml.find(marker)
    body_xml = body_xml[:pos + len(marker)] + toc_xml(toc_entries) + body_xml[pos + len(marker):]

    sect = ('<w:sectPr><w:footerReference w:type="default" r:id="rIdFooter"/>'
            '<w:pgSz w:w="11906" w:h="16838"/>'
            '<w:pgMar w:top="1417" w:right="1417" w:bottom="1417" w:left="1417" '
            'w:header="708" w:footer="708" w:gutter="0"/>'
            '<w:cols w:space="708"/><w:docGrid w:linePitch="360"/></w:sectPr>')

    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                f'<w:document {NS_DECL}><w:body>{body_xml}{sect}</w:body></w:document>')

    content_types = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Default Extension="png" ContentType="image/png"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
<Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/>
<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
<Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/>
<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>"""

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>"""

    doc_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                '<Relationship Id="rIdNumbering" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/>'
                '<Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
                '<Relationship Id="rIdFontTable" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/fontTable" Target="fontTable.xml"/>'
                '<Relationship Id="rIdFooter" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
                + "".join(rels) + "</Relationships>")

    core = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
 xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/"
 xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<dc:title>Wykorzystanie grafowych baz danych i wielkich modeli językowych do budowy autonomicznych agentów ze spójną pamięcią długoterminową</dc:title>
<dc:creator>Marcin Nisio</dc:creator><cp:lastModifiedBy>Marcin Nisio</cp:lastModifiedBy>
</cp:coreProperties>"""

    app = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"
 xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
<Application>socius-engine pages2docx</Application><DocSecurity>0</DocSecurity>
</Properties>"""

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("word/document.xml", document)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/styles.xml", STYLES)
        zf.writestr("word/numbering.xml", NUMBERING)
        zf.writestr("word/settings.xml", SETTINGS)
        zf.writestr("word/fontTable.xml", FONTTABLE)
        zf.writestr("word/footer1.xml", footer_xml())
        zf.writestr("docProps/core.xml", core)
        zf.writestr("docProps/app.xml", app)
        for target, src in media_parts.items():
            with open(src, "rb") as fh:
                zf.writestr("word/" + target, fh.read())


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    pages_path, out_path = sys.argv[1], sys.argv[2]
    tmp = tempfile.mkdtemp(prefix="pages2docx-")
    try:
        with zipfile.ZipFile(pages_path) as zf:
            zf.extractall(tmp)
        base = os.path.dirname(os.path.abspath(__file__))
        thesis_dir = os.path.join(base, "..", "docs", "thesis")
        ch1_path = os.path.join(thesis_dir, "ch1.md")
        ch2_path = os.path.join(thesis_dir, "ch2.md")
        if os.path.exists(ch1_path) and os.path.exists(ch2_path):
            blocks = [{"kind": "titlepage"}]
            for chapter_file in ("ch1.md", "ch2.md", "ch2-additions.md", "ch3.md", "ch4.md", "ch5.md"):
                chapter_path = os.path.join(thesis_dir, chapter_file)
                if os.path.exists(chapter_path):
                    blocks.extend(parse_markdown(chapter_path))
        else:
            text = bundle_text(tmp)
            blocks = normalise_blocks(build_blocks(text))
            # Rys. 2.2 (activity diagram) is delivered as the enumerated swimlane prose that follows in
            # the draft; drop the dangling figure reference so no "Rysunek 2.2" is left unresolved.
            for blk in blocks:
                if "text" in blk and "Rysunek 2.2" in blk["text"]:
                    blk["text"] = blk["text"].replace(
                        "zastosowano diagram aktywności (Rysunek 2.2).",
                        "zastosowano opis potoku decyzyjnego w formie kolejnych kroków i torów pływackich.",
                    )

            # The activity diagram (Rys. 2.2 in the draft) is delivered as prose: the stages are
            # enumerated in the text itself, so no dashed placeholder is emitted.
            for chapter_file in ("ch2-additions.md", "ch3.md", "ch4.md", "ch5.md"):
                chapter_path = os.path.join(thesis_dir, chapter_file)
                if os.path.exists(chapter_path):
                    blocks.extend(parse_markdown(chapter_path))
        media_paths = {}
        for key, (filename, _caption) in FIGURES.items():
            src = os.path.join(tmp, "Data", filename)
            if not os.path.exists(src):
                alt = [f for f in os.listdir(os.path.join(tmp, "Data")) if f.startswith(filename.split(".")[0])]
                if not alt:
                    raise SystemExit(f"missing media: {filename}")
                src = os.path.join(tmp, "Data", alt[0])
            media_paths[key] = src
        generate(blocks, out_path, media_paths)
        print(f"wrote {out_path}: {len(blocks)} blocks, {len(FIGURES)} figures")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
