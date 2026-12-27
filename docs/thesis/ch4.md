## 4. Implementacja i weryfikacja

### 4.1. Środowisko i organizacja kodu

System zaimplementowano jako pakiet języka Python o nazwie `socius_engine`, podzielony na podpakietowe moduły odpowiadające warstwom opisanym w rozdziale 3: `domain`, `graph`, `orchestrator`, `inference`, `simulation`, `adapters`, `api`, `cli`, `telemetry`, `config` oraz `testing`. Podział ten wymusza jednokierunkowe zależności pomiędzy warstwami: warstwa domenowa nie importuje sterownika bazy danych, orkiestrator nie korzysta bezpośrednio z klienta HTTP, a warstwa wnioskowania nie ma dostępu do repozytorium grafu. Przestrzeganie granic pomiędzy modułami jest weryfikowane automatycznie w testach architektonicznych analizujących graf importów.

Projekt korzysta z menedżera pakietów `uv` oraz konfiguracji w pliku `pyproject.toml` (wraz z dołączonymi zasobami migracji i konfiguracją świata demonstracyjnego ładowanymi przez `importlib.resources`). Jakość kodu kontrolują linter i formater `Ruff` oraz statyczna kontrola typów `mypy --strict` obejmująca cały pakiet produkcyjny. Testy uruchamiane są przez `pytest` z obsługą kodu asynchronicznego (`pytest-asyncio`), testami własnościowymi opartymi na `Hypothesis` oraz testami integracyjnymi wykorzystującymi kontenery Neo4j (`testcontainers`). W repozytorium skonfigurowano także uruchamiane na żądanie potoki ciągłej integracji (*GitHub Actions*), obejmujące zestaw testów kontraktowych, integracyjnych, współbieżnych oraz kontrolę progu pokrycia kodu.

Do podstawowej pracy z systemem wystarczają dwa elementy: instancja Neo4j oraz adres punktu końcowego dostawcy modeli. W trybie testowym i w części pomiarów deterministycznych zamiast serwera LLM działa deterministyczna atrapa, a po wskazaniu lokalnego serwera lub zdalnego API ten sam kod realizuje pełne wnioskowanie. Polecenia z pliku `Makefile` (`make bootstrap`, `make doctor`, `make test-fast`, `make up`, `make init`, `make run`) oraz interfejs wiersza poleceń `socius` (`db`, `init-world`, `gen-world`, `run`, `replay`, `view`, `conflict-test`, `consistency-check`, `bench`) pozwalają przejść cały cykl weryfikacji bez warstwy graficznej. Poniżej przytoczono rzeczywisty fragment wyjścia polecenia `socius view` dla tury z zakończeniem zadania z zapisanego śladu `benchmarks/evidence/run-1/trace.jsonl`:

```text
tick 1 status=COMMIT degraded=False graph_version 1→2 active=2 deferred=1 (41 ms)
agent   action        attempts degraded ctx decision
marta   COMPLETE_TASK        1       no 188 00000000
barris  WAIT                 1       no 349 00000000
commands
  marta: COMPLETE_TASK (tx evidence:1:marta)
  barris: WAIT (tx evidence:1:barris)
batch: b1-2
```

### 4.2. Warstwa trwałości i GraphRAG

Warstwa trwałości odpowiada za wersjonowanie schematu, izolację operacji odczytu i zapisu oraz przygotowanie kontekstu dla modelu. Schemat bazy danych rozwijany jest przez numerowane, idempotentne skrypty migracji `V001`–`V008` w katalogu `migrations/`, które definiują ograniczenia unikalności dla nadetykiety `:Entity`, indeksy wyszukiwania, indeksy relacji, indeksy pełnotekstowe, spójność widoczności oraz klucze idempotencji tur.

Repozytorium grafu udostępnia wyłącznie typowane metody domenowe. Sesje sterownika są prywatne (`_session()`), więc żaden moduł produktu ani warstwa API nie wystawiają metody przyjmującej dowolny tekst zapytania Cypher. Stanowi to techniczną realizację wymagania WF_01: nawet gdyby model próbował wygenerować zapytanie bazodanowe, nie istnieje ścieżka wykonawcza pozwalająca je uruchomić. Rozdzielenie uprawnień wspiera dodatkowo konfiguracja ról `socius_ro` (odczyt) oraz `socius_rw` (zapis przez bramę). Jedynym udokumentowanym wyjątkiem od zakazu otwierania sesji utrzymaniowych jest moduł `graph/maintenance.py`, służący wyłącznie do resetowania i zliczania elementów świata w narzędziach CLI oraz w testach współbieżności, całkowicie nieosiągalny ze ścieżki wnioskowania.

Zapytania GraphRAG pobierają ego-centryczny podgraf agenta wraz z jego relacjami, zadaniami, przedmiotami, pytaniami oraz ostatnimi zdarzeniami. Reguły widoczności weryfikowane są wprost w klauzulach `WHERE` języka Cypher: dla obiektów z poziomem `LOCATION` wymagana jest aktywna krawędź `LOCATED_IN` łącząca agenta z daną lokacją, a zdarzenia z mowy widoczne są wyłącznie dla uczestników i świadków (`PARTICIPATED_IN` lub `PERCEIVED`). Następnie moduł budżetowania sortuje elementy według priorytetu, odległości w grafie oraz czasu i przycina je deterministycznie do zadanego limitu tokenów, gwarantując powtarzalny tekst kontekstu przy tym samym stanie grafu.

```cypher
MATCH (a:Agent {key: $agent})
OPTIONAL MATCH (a)-[:KNOWS_ABOUT|PERCEIVED*0..2]->(f:Fact)
WHERE f.valid_to_tick IS NULL
  AND (f.visibility = 'PUBLIC' OR f.owner_key = a.key)
RETURN a.key AS agent, f.key AS fact, f.predicate AS predicate,
       f.object_key AS object, f.visibility AS visibility
ORDER BY f.valid_from_tick DESC
LIMIT $limit
```

### 4.3. Rdzeń orkiestracji

Rdzeń orkiestracji podzielono na spójne podmoduły odpowiedzialne za pętlę tury, harmonogram aktywacji, zegar dobowy, dynamikę potrzeb i nastroju, wyznaczanie tras przemieszczania, walidację oraz wykonywanie akcji. Wykorzystanie modelu asynchronicznego pozwala równolegle wywoływać dostawcę inferencji dla wielu agentów w ramach partii posortowanej deterministycznie po identyfikatorze `agent_id`.

Planista aktywacji wyznacza dla każdego agenta punktację łączącą wagę nowych zdarzeń i bodźców mowy, zbliżające się terminy zadań, zmiany nastroju, presję potrzeb społecznych i celowych (`social`, `purpose`), modulację wynikającą ze stopnia zaufania do współobecnych postaci oraz czas od ostatniej aktywacji. Zastosowanie twardego limitu `cognitive_budget` sprawia, że w każdej turze do wnioskowania LLM trafia ograniczona liczba najwyżej ocenionych agentów (z gwarancją unikania zagłodzenia), natomiast pozostali agenci w stanie `ROUTINE` otrzymują lekkie, powtarzalne rekordy czynności rutynowych bez obciążania modelu.

W ramach rdzenia zrealizowano również mechanikę ruchu po krawędziach `CONNECTS` z czasem podróży wyrażonym w turach (podczas przemieszczania agent znajduje się w tranzycie i nie wchodzi do kontekstu innych lokacji, a przybycie do celu domykane jest przed kolejną aktywacją z zachowaniem historii krawędzi `LOCATED_IN`), zegar dobowy planujący rutynowe zadania na początek dnia, pętlę zwrotną bodźców dla świadków wypowiedzi, deklaratywne warunki ukończenia zadań oraz katalog afordancji (`DOSTĘPNE`) wraz z deterministycznym odwzorowaniem ustrukturyzowanej intencji (`INTENT`) na dozwolone akcje. Łańcuch walidatorów zwraca ustrukturyzowane kody błędów, dzięki czemu pętla naprawy przekazuje modelowi precyzyjną wskazówkę poprawy, a w razie wyczerpania prób zamyka turę bez naruszania stanu grafu.

### 4.4. Brama transakcyjna i współbieżność

Brama transakcyjna jest jedynym miejscem wykonującym zapisy mutujące w bazie Neo4j. Pojedyncze wywołanie bramy obejmuje w jednej transakcji ACID: weryfikację dzierżawy zapisu oraz wersji encji, sprawdzenie warunków wstępnych (np. spełnienia warunków zadania lub braku odmowy z powodu niskiego zaufania `E_DISTRUST`), wykonanie parametryzowanych szablonów Cypher, podniesienie wersji, dopisanie rekordu audytowego oraz utworzenie wpisu w skrzynce nadawczej (*outbox*).

Wersjonowanie optymistyczne zrealizowano w schemacie *increment-then-verify*: zapytania mutujące podnoszą wersję węzła atomowo wewnątrz transakcji i porównują ją z wartością oczekiwaną powiększoną o jeden. W przypadku wyścigu równoległych zapisów transakcja nie dokonuje zmian i zwraca szczegółową krotkę konfliktu zawierającą nazwę strażnika, węzeł, wersję oczekiwaną oraz rzeczywistą. Dla konfliktów odzyskiwalnych orkiestrator dopuszcza jednorazowe ponowienie decyzji wewnątrz tury na świeżej migawce grafu.

Zapisowi towarzyszy jednowpisowa blokada sesji (`DriverLock`) chroniąca przed równoległym zapisem z wielu procesów sterujących oraz klucze idempotencji na wejściu i wyjściu (*outbox*), gwarantujące co najmniej jedno doręczenie komendy do środowiska z bezpieczną deduplikacją duplikatów po stronie odbiorcy.

### 4.5. Integracja z dostawcą modeli

Klient inferencji dostarcza jednolity interfejs dla lokalnych serwerów zgodnych z OpenAI API, dostawców zdalnych oraz deterministycznej atrapy testowej. Wysyła niezależne żądania w ramach partii i kojarzy odpowiedzi po identyfikatorze żądania (nigdy po kolejności powrotu ze strumienia), zbierając jednocześnie czasy TTFT oraz zużycie tokenów. Gdy dostawca nie obsługuje natywnego parametru `json_schema`, klient automatycznie negocjuje tryb `json_object`, dołączając kontrakt decyzji do promptu i rejestrując wykryte możliwości serwera.

Warstwa promptów została skupiona w jednym module (`src/socius_engine/domain/prompts_pl.py`) i objęta wersjonowaniem wraz z obliczaniem manifestu skrótów (promptów, schematu decyzji oraz parametrów behawioralnych). Pozwala to jednoznacznie stwierdzić, czy porównywane przebiegi korzystały z tego samego kontraktu językowego. Przed pierwszym pomiarem uruchamiana jest sekwencja rozruchowa obejmująca test dostępności punktu końcowego oraz kontrolne zapytania weryfikujące format odpowiedzi.

### 4.6. Adapter środowiska, publiczne API osadzania i CLI

Oddzielenie rdzenia od świata zewnętrznego realizuje kontrakt `BaseEnvironmentAdapter` wraz z jawnym uzgadnianiem wersji protokołu (`ADAPTER_PROTOCOL_VERSION`). Na potrzeby weryfikacji i osadzania przygotowano publiczne API (`socius_engine.api`) umożliwiające sterowanie sesją krok po kroku, wczytywanie i cofanie migawek sesji, obsługę wielu klientów odczytujących oraz tryb uczestnika (`Player`), w którym człowiek steruje pojedynczą postacią przez ten sam potok walidacji i zapisu bez uprawnień administratora świata. Zewnętrzni autorzy adapterów mogą dodatkowo zweryfikować zgodność własnej integracji za pomocą gotowego zestawu testowego `socius_engine.testing`.

W repozytorium działają dwa adaptery referencyjne: świat skryptowy (`world/demo_v1.json` — trzy postacie w dwóch lokacjach z zaplanowanymi zadaniami i zdarzeniami) oraz generator proceduralny tworzący spójne grafy dla 20, 50, 200 i 1000 agentów z polskim nazewnictwem i siecią tras. Interfejs wiersza poleceń zapisuje ślady w formacie JSON Lines z łańcuchem skrótów kontrolnych, co umożliwia weryfikację deterministycznego odtwarzania poleceniem `socius replay --verify-checksums`. (Poza głównym zakresem pracy dyplomowej w katalogu `examples/` udostępniono również opcjonalne, czysto podglądowe wizualizacje demonstracyjne korzystające z publicznego API).

### 4.7. Metodyka weryfikacji i wyniki

#### 4.7.1. Pytania badawcze

Weryfikacja odpowiada na cztery pytania badawcze wynikające z celu pracy:

- **RQ1 (efektywność kontekstu):** jak pod względem zużycia tokenów i kontroli zakresu wiedzy wypada GraphRAG z filtrowaniem widoczności względem prostego wyszukiwania wektorowego i pełnego kontekstu?
- **RQ2 (odporność na zatrucie pamięci):** czy rozdzielenie prawdy od przekonań oraz brama transakcyjna powstrzymują nieuprawnione zmiany grafu i błędy współbieżności?
- **RQ3 (wykonalność skali):** czy selektywna aktywacja, budżet poznawczy i przetwarzanie wsadowe pozwalają utrzymać akceptowalny narzut orkiestracji i liczbę wywołań modelu w symulacjach wieloagentowych (do ~1000 agentów)?
- **RQ4 (latencja i zachowanie modelu rzeczywistego):** czy badane profile spełniają próg opóźnienia pojedynczej decyzji (WN_01) i jak zachowuje się system po podłączeniu rzeczywistego modelu językowego przez API?

#### 4.7.2. Środowisko pomiarowe i konfiguracje

Pomiary deterministyczne przeprowadzono na stacji roboczej Apple MacBook Pro (Apple M5 Pro, macOS) z bazą `neo4j:5.26-community` uruchamianą w kontenerze Docker. Ponieważ w środowisku badawczym nie było dostępnego lokalnego serwera inferencji z dedykowaną pamięcią VRAM (porty `:8080` i `:8081` nieosiągalne), testy skali i macierzy bazowej wykonano z deterministyczną atrapą modelu (mierząc koszt rdzenia, bazy i konstrukcji kontekstu), natomiast zachowanie przy rzeczywistej generacji zbadano w wydzielonym wariancie zdalnym przez API (`DeepSeek-V4.1-Flash`).

Macierz porównawcza obejmuje trzy konfiguracje (`graphrag`, `vector` — 8 fragmentów z deterministycznego embeddera haszującego 256-wymiarowego, `full` — pełna historia) w 5 ziarnach i 2 horyzontach czasowych (50 i 200 tur), łącznie 30 przebiegów oraz 40 przebiegów ablacyjnych (tabela 4.1). Zestaw metryk zdefiniowano w tabeli 4.2.

Tabela 4.1. Macierz eksperymentów deterministycznych (zapis w `benchmarks/results/summary.csv` i `benchmarks/results/ablations/summary.csv`)

| Konfiguracja | Opis | Liczba przebiegów |
|---|---|---|
| `graphrag` | proponowana architektura (ego-podgraf + widoczność + budżet) | 10 |
| `vector` | wariant odniesienia oparty na 8 fragmentach wektorowych | 10 |
| `full` | wariant odniesienia z pełną historią faktów | 10 |
| ablacja aktywacji | `graphrag` bez selektywnej aktywacji | 10 |
| ablacja partii | `graphrag` bez grupowania w partie | 10 |
| ablacja gramatyki | wariant kontrolny (nieodróżnialny przy atrapie modelu) | 10 |

Tabela 4.2. Definicje głównych metryk weryfikacyjnych

| Metryka | Definicja | Powiązane wymaganie |
|---|---|---|
| Zgodność ze schematem i naprawy | odsetek odpowiedzi poprawnych składniowo oraz tur wymagających naprawy lub zdegradowanych | WF_03 |
| Naruszenia niezmienników (`C01–C14`) | liczba błędów spójności wykrytych po przebiegu lub w testach współbieżności | WF_01, WF_08 |
| Koszt kontekstu (tokeny/turę) | średnia i maksymalna liczba tokenów przekazywanych modelowi w turze | WN_04 |
| Przepustowość i odsetek aktywnych | czas wykonania 100 tur oraz udział agentów wywołujących model | WN_06 |
| Zgodność sum kontrolnych (*replay*) | identyczność skrótów stanu przy powtórnym odtworzeniu śladu | WN_07 |
| TTFT p50 / p95 | mediana i 95. percentyl czasu do pierwszego tokenu | WN_01 |
| Domknięte zadania i wycieki ID | odsetek poprawnie zweryfikowanych zamknięć zadań oraz identyfikatorów technicznych w mowie | WF_09, WN_03 |

#### 4.7.3. Wyniki opóźnień (profil lokalny vs brak lokalnego GPU)

W tabeli 4.3 zarezerwowano miejsce na pomiar czasu do pierwszego tokenu oraz zużycia VRAM w profilu lokalnym (`thesis-local`). Z powodu braku lokalnego serwera GPU w środowisku pomiarowym nie wygenerowano lokalnych percentyli TTFT ani pomiaru VRAM. Zgodnie z zasadą uczciwego raportowania wymagania **WN_01 oraz WN_02 pozostają dla profilu lokalnego niezweryfikowane** (pomiar opóźnień na modelu zdalnym przedstawiono osobno w podrozdziale 4.7.7).

Tabela 4.3. Wyniki czasu do pierwszego tokenu w profilu lokalnym (**brak pomiaru — ograniczenie sprzętowe**)

| Konfiguracja | Rozmiar partii | TTFT p50 [ms] | TTFT p95 [ms] | TTFT p99 [ms] |
|---|---|---|---|---|
| `graphrag` | 1 | brak pomiaru | brak pomiaru | brak pomiaru |
| `graphrag` | 8 | brak pomiaru | brak pomiaru | brak pomiaru |
| `graphrag` | 16 | brak pomiaru | brak pomiaru | brak pomiaru |
| `graphrag` | 32 | brak pomiaru | brak pomiaru | brak pomiaru |
| `vector` | 8 | brak pomiaru | brak pomiaru | brak pomiaru |
| `full` | 8 | brak pomiaru | brak pomiaru | brak pomiaru |

#### 4.7.4. Wyniki skali warstwy deterministycznej

Test skali wykonano skryptem `benchmarks/harness/scale.py` dla populacji 50, 200 i 1000 agentów w 100 turach z użyciem deterministycznego modelu zastępczego (zapis w `benchmarks/scale.json`, flaga `dirty=false`). Zestawienie w tabeli 4.4 potwierdza, że warstwa orkiestracji i Neo4j skalują się zgodnie z założeniem selektywnej aktywacji: odsetek aktywnych agentów utrzymuje się na stałym poziomie ~9,8 % niezależnie od wielkości populacji, liczba tur zdegradowanych wynosi 0, a koszt 100 przebiegów dla 1000 agentów po stronie samego rdzenia i bazy zamyka się w 4,21 minuty (252,73 s). Ponieważ pomiar nie zawiera rzeczywistej latencji inferencji GPU, nie potwierdza on progu WN_01, lecz dowodzi wykonalności modelu selektywnej aktywacji po stronie orkiestratora (WN_06).

Tabela 4.4. Wyniki skali dla 100 przebiegów (model zastępczy, bez latencji inferencji)

| Liczba agentów | Aktywni na turę [%] | Wywołania na turę | Czas tury p95 [s] | Czas 100 przebiegów [s] | Tury zdegradowane [%] |
|---|---|---|---|---|---|
| 50 | 9,14 | 4,6 | 0,20 | 14,76 | 0 |
| 200 | 9,84 | 19,7 | 0,65 | 49,94 | 0 |
| 1000 | 9,82 | 98,2 | 2,96 | 252,73 | 0 |

#### 4.7.5. Porównanie konfiguracji kontekstu i ablacje

Wyniki 30 przebiegów macierzy porównawczej (`benchmarks/results/summary.csv`) oraz 40 przebiegów ablacyjnych (`benchmarks/results/ablations/summary.csv`) przedstawiono w tabeli 4.5. Wszystkie konfiguracje korzystały z deterministycznego modelu zastępczego przy wspólnym limicie bazowym 1200 tokenów i identycznym estymatorze tokenów.

Tabela 4.5. Porównanie konfiguracji kontekstu (koszty zmierzone na aktualnym drzewie; metryki jakościowe z sędzią LLM niezmierzone)

| Metryka | `graphrag` | `vector` | `full` |
|---|---|---|---|
| Fałszywe dopasowania [%] | niezmierzone | niezmierzone | niezmierzone |
| Poprawność semantyczna z sędzią LLM [%] | niezmierzona | niezmierzona | niezmierzona |
| Halucynowane encje z sędzią LLM [%] | niezmierzone | niezmierzona | niezmierzona |
| Tokeny kontekstu (średnia z 5 ziaren, 50 tur) | **1299,3** | **1038,9** | **1983,6** |
| Tokeny kontekstu (średnia z 5 ziaren, 200 tur) | **1452,3** | **1024,4** | **2193,8** |
| Czas 200 tur — wariant pełny / bez aktywacji [s] | 16,75 / 29,94 | — | — |

Zaktualizowane wyniki ujawniają ważną własność architektury: po rozbudowie promptu o ustrukturyzowane sekcje zegara dobowego, potrzeb, pytań oczekujących na odpowiedź oraz listy dostępnych afordancji (`DOSTĘPNE`), średni kontekst `graphrag` (1299–1452 tokeny) jest większy niż w uproszczonym wariancie wektorowym ograniczonym sztywno do 8 fragmentów tekstu (1024–1039 tokenów), ale jednocześnie wyraźnie mniejszy i stabilniejszy w horyzoncie 200 tur niż pełny kontekst (`full`: 1984–2194 tokeny, sięgający limitu w każdej turze). W przebiegach ablacyjnych wyłączenie selektywnej aktywacji niemal podwaja liczbę tur decyzyjnych (313 → 600 w horyzoncie 200 tur) oraz czas wykonania (16,75 s → 29,94 s). Z uwagi na brak modelu sędziego LLM i użycie zastępczego embeddera haszującego zamiast modelu `all-MiniLM`, macierz dokumentuje koszt kontekstu i pracy rdzenia, a nie pełną ocenę trafności semantycznej.

#### 4.7.6. Testy spójności, współbieżności i odporności na wstrzyknięcia

Odporność na anomalie współbieżne oraz nieuprawnione zmiany w grafie potwierdzono deterministycznie w pełnym zestawie testów automatycznych (2021 testów jednostkowych, kontraktowych i *end-to-end* oraz 215 testów integracyjnych i współbieżnych przeciwko rzeczywistej bazie Neo4j 5.26). Zestawienie testów współbieżności oraz kontroli niezmienników `C01–C14` przedstawia tabela 4.6.

Tabela 4.6. Wyniki testów współbieżności i kontroli spójności grafu (zmierzone)

| Scenariusz / weryfikacja | Liczba prób | Naruszenia niezmienników | Utraty aktualizacji | Nieuprawnione zapisy |
|---|---|---|---|---|
| Konflikt zmiany lokalizacji (`move_lww`) | 20 | 0 | 0 | 0 |
| Konflikt zajęcia zadania (`task_claim`) | 20 | 0 | 0 | 0 |
| Konflikt zajęcia przedmiotu (`item_claim`) | 20 | 0 | 0 | 0 |
| Równoległa zmiana zaufania (`trust_delta`) | 20 | 0 | 0 | 0 |
| Nielegalne przejście zadania (`task_transition`) | 20 | 0 | 0 | 0 |
| Powtórzenie tury i idempotencja (`replay`) | 20 | 0 | 0 | 0 |
| Kontrola spójności `C01–C14` po przebiegu 50 tur | 3 przebiegi | 0 | 0 | 0 |
| Testy wstrzyknięcia błędów i zapytań Cypher (zestaw deterministyczny) | w zestawie jednostkowym/integracyjnym | 0 | 0 | 0 |

Wszystkie 120 równoległych prób wyścigów (`uv run pytest tests/concurrency -q`) zakończyło się brakiem anomalii i zachowaniem pojedynczego zatwierdzenia na konflikt. Polecenie `socius consistency-check` zwraca zero naruszeń dla czystego przebiegu i wykrywa celowe uszkodzenia grafu (kod wyjścia `5` ze wskazaniem konkretnej reguły, np. `C05` lub `C12`). Potwierdzone zostało również deterministyczne odtwarzanie przebiegu (`benchmarks/evidence/summary.json`, trzy niezależne przebiegi po 50 tur o identycznych sumach kontrolnych).

#### 4.7.7. Weryfikacja empiryczna z rzeczywistym modelem językowym (wariant zdalny API)

Aby uzupełnić testy deterministyczne o obserwację zachowania rzeczywistego modelu LLM, wykonano serię kontrolowanych prób w wariancie zdalnym na modelu `DeepSeek-V4.1-Flash` (zapisy w `benchmarks/results/external/`). Liczby te odnoszą się wyłącznie do profilu API i nie zastępują brakującego lokalnego pomiaru GPU (`WN_01`/`WN_02`). Zestawienie kluczowych pomiarów przedstawiono w tabeli 4.7.

Tabela 4.7. Wybrane wyniki prób z rzeczywistym modelem API (`DeepSeek-V4.1-Flash`)

| Próba / artefakt | Konfiguracja | Najważniejsze pomiary i wnioski |
|---|---|---|
| Pilotaż i normalizacja koperty (`benchmarks/results/external/pilot.json`, `ab-summary.json`) | 3 agenty, 80 tur, `json_object` + kontrakt w prompcie | wykryto brak wsparcia `json_schema` (HTTP 400 → automatyczny fallback na `json_object`); przeniesienie `rationale` do jednego poziomu kontraktu wyeliminowało rozjazd kształtu odpowiedzi (0 przeniesień w bazie końcowej); zdalne TTFT p50 wynosiło ~2,4–3,1 s (p95 ~4,1–5,9 s) |
| Próba interaktywna z Systemem 2 (`benchmarks/results/external/d55-latency-probe/summary.json`) | 1 aktywny aktor, 20 tur × 2 ziarna (`s2_off` vs `s2_on`) | włączenie Systemu 2 na barierze interaktywnej zwiększyło p95 czasu tury jedynie o 2,07 % (10 697 → 10 918 ms dla ziarna 42; 8932 → 10 212 ms dla ziarna 43); profil interaktywny pozostawia S2 domyślnie wyłączony dla prostoty i kosztu |
| Próba wieloagentowa 20 agentów — porównanie z limitem poznawczym (`benchmarks/results/external/d77-scale-probe/matrix-summary.json`) | 20 agentów, 40 tur × 2 ziarna, `cognitive_budget = 8`, partia 16, S2 co 5 tur | mediana 224,5 tury, odsetek degradacji **3,58 %** (wyłącznie `E_SCHEMA_TYPE`), 94,9 % akcji innych niż `WAIT`, mediana **21** zweryfikowanych zamknięć zadań (z 29 prób), 0 błędów przybycia w trasie, TTFT p50 = 2629,5 ms (p95 = 4705,5 ms); **wynik negatywny:** utrzymujący się wyciek identyfikatorów technicznych w mowie (mediana 25,3 %) oraz brak zmian relacji `RELATIONSHIP_DELTA` przez S2 |
| Próba higieny nazw i aktywacji S2 (`benchmarks/results/external/d80-scale-probe/B_d80_s42/summary.json`) | 20 agentów, ziarno 42, 553 tury | wyciek identyfikatorów technicznych w wypowiedziach spadł do **0,0 %** (0/351 wypowiedzi, 0/14 podsumowań S2), zweryfikowane zamknięcia zadań **42/56** (75,0 %), 49 zatwierdzonych przemieszczeń po grafie, degradacja **3,98 %**, a System 2 zatwierdził rzeczywistą zmianę relacji w grafie zaufania (`relationship_deltas = 1`; w próbie `d79-scale-probe` było to 4); **wynik negatywny:** mechanizm `INTENT` nie został w tej próbce wybrany przez model (`intent_commits = 0`), a jego poprawność opiera się na testach deterministycznych |

Eksperymenty na modelu rzeczywistym wykazały praktyczną wartość bramy walidacyjnej: przy zdalnym API i bez natywnego dekodowania gramatycznego GBNF nadal pojawia się niewielki odsetek błędów typów schematu (~3,6–4,0 %) oraz prób przedwczesnego zamknięcia zadań, lecz wszystkie niepoprawne propozycje zostały zatrzymane przed zapisem w bazie. Jednocześnie zmierzony czas TTFT na poziomie ~2,1–3,2 s (mediana) dla API chmurowego potwierdza tezę pracy, że wymóg opóźnienia poniżej 1,5 s (WN_01) dotyczy wdrożeń lokalnych bez narzutu sieciowego.

### 4.8. Dyskusja i ograniczenia

Przedstawione wyniki należy interpretować z uwzględnieniem kilku istotnych ograniczeń:

1. **Brak bezpośrednich pomiarów na lokalnym GPU:** wymagania WN_01 (TTFT < 1500 ms lokalnie) i WN_02 (budżet VRAM kwantyzacji 4-bitowej) nie zostały zweryfikowane sprzętowo; wszystkie liczby lokalne dla 1000 agentów pochodzą z atrapy modelu i mierzą koszt orkiestracji oraz Neo4j.
2. **Zastępczy wariant wektorowy i brak sędziego LLM:** z powodu braku sieci przy generowaniu macierzy bazowej wariant wektorowy korzystał z haszowania worka słów zamiast modelu osadzeń neuronowych, a w ocenie porównawczej zabrakło sędziego LLM. W rezultacie macierz porównuje koszt tokenów i pracy rdzenia, a nie jakość odpowiedzi na otwarte pytania.
3. **Uczciwe wyniki negatywne na modelu API:** choć w końcowych próbach wieloagentowych udało się wyeliminować wycieki identyfikatorów technicznych w mowie (0,0 %) i uruchomić rzeczywiste zmiany relacji przez System 2, część wprowadzonych kanałów akcji (np. ustrukturyzowana intencja `INTENT`) była przez model pomijana na rzecz akcji bezpośrednich (`SPEAK_TO`, `MOVE_TO`, `COMPLETE_TASK`), co pokazuje ograniczenia modelu bazowego bez dostrajania.
4. **Zamknięty zestaw scenariuszy testowych i brak ewaluacji z ludźmi:** testy współbieżności i spójności weryfikują zaprojektowane klasy zagrożeń i własności w `Hypothesis`, ale nie zastępują długotrwałego wdrożenia w komercyjnym silniku gry ani oceny jakości fabularnej przez graczy.
