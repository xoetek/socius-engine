## 4. Implementacja i weryfikacja

### 4.1. Środowisko i organizacja kodu

Implementacja jest zorganizowana jako pakiet języka Python o nazwie socius_engine, podzielony na podpakiety odpowiadające warstwom z rozdziału 3: domain, graph, orchestrator, inference, simulation, adapters, api, telemetry, config oraz cli. Podział wymusza jednokierunkowe zależności: warstwa domenowa nie importuje sterownika bazy, orkiestrator nie importuje klienta HTTP, a warstwa wnioskowania nie ma dostępu do repozytorium grafu. Naruszenie tych reguł jest wykrywane w testach architektonicznych, które analizują graf importów.

Projekt wykorzystuje menedżer pakietów uv, plik pyproject.toml oraz zestaw narzędzi jakościowych: formatter i linter Ruff, kontrolę typów mypy w trybie ścisłym dla warstwy domenowej, grafu i orkiestratora, a także pre-commit uruchamiany przed każdym commitem. Testy są obsługiwane przez pytest z rozszerzeniem asyncio, a testy integracyjne korzystają z kontenerów tymczasowych, co zapewnia powtarzalność środowiska.

Uruchomienie systemu wymaga bazy grafowej oraz adresu dostawcy modeli. W środowisku referencyjnym dostawca jest uruchamiany lokalnie w osobnym kontenerze, ale nie jest częścią rdzenia: bez niego działa tryb testowy z atrapą, a po wskazaniu zewnętrznego API ten sam kod realizuje wnioskowanie zdalnie. Polecenie make up uruchamia bazę (oraz opcjonalnie dostawcę referencyjnego), make init ładuje świat demonstracyjny, a make run wykonuje zadaną liczbę tur. Interfejs wiersza poleceń udostępnia również polecenia generowania świata, odtwarzania śladu, testów współbieżności i pomiarów wydajności, co pozwala przeprowadzić całą weryfikację bez interakcji z graficznym interfejsem.

Zamiast zrzutu ekranu przytoczono rzeczywiste wyjście polecenia `socius view` dla tury z
zakończeniem zadania (artefakt `benchmarks/evidence/run-1/trace.jsonl`):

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

Warstwa trwałości realizuje trzy zadania: utrzymanie schematu bazy, wykonywanie parametryzowanych zapytań oraz serializację podgrafu do postaci kontekstu. Schemat jest wersjonowany przez pliki migracji w języku Cypher, których nazwy zawierają numer porządkowy. Migracje są stosowane idempotentnie, a informacja o wersji jest przechowywana w bazie, co pozwala bezpiecznie uruchomić inicjalizację wielokrotnie.

Repozytorium grafu udostępnia wyłącznie metody typowane, takie jak odczyt kontekstu agenta, aktualizacja relacji czy zmiana statusu zadania. Sesje sterownika są **prywatne** (`_session()`), więc nie istnieje publiczna metoda przyjmująca dowolny tekst zapytania; to techniczny sposób realizacji wymagania WF_01: nawet gdyby model wygenerował zapytanie Cypher, nie ma ścieżki, którą mógłby je wykonać. Zapytania są przechowywane jako stałe pliki i parametryzowane wartościami, nigdy przez konkatenację tekstu. Jedynym udokumentowanym wyjątkiem są operacje utrzymaniowe i testowe (`graph/maintenance.py`: reset świata, zliczanie encji, pomocnicze zapytanie dla zestawu współbieżności), które nie są osiągalne z warstwy wnioskowania ani z API produktu; kod poza katalogiem `graph/` nie otwiera już sesji samodzielnie.

Zapytanie o podgraf ego-centryczny pobiera agenta, jego relacje, przekonania, zadania oraz zdarzenia z zadanego okna czasowego. Filtrowanie widoczności odbywa się w tym samym zapytaniu: fakt jest zwracany tylko wtedy, gdy jest publiczny albo istnieje ścieżka przekonania lub obserwacji prowadząca od agenta. Wynik jest następnie ograniczany przez moduł budżetu, który sortuje elementy według odległości w skoku, znaczenia i czasu, a następnie obcina je do ustalonego limitu. Serializacja jest deterministyczna: ta sama zawartość grafu daje identyczny tekst kontekstu, co jest warunkiem odtwarzalności.

```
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

Rdzeń realizuje automat tury opisany w podrozdziale 3.4. Implementacja wykorzystuje model asynchroniczny: tura jest zadaniem, które przechodzi przez kolejne etapy, a wywołania modelu dla różnych agentów mogą być wykonywane równolegle w ramach jednej partii. Kolejność agentów w partii jest sortowana po identyfikatorze, dzięki czemu skład partii jest powtarzalny.

Planista aktywacji oblicza dla każdego agenta wynik będący kombinacją wagi zdarzenia, zbliżającego się terminu zadania, zmiany nastroju oraz czasu od ostatniej decyzji. Agenci z wynikiem powyżej progu przechodzą do stanu ACTIVE, pozostałi do ROUTINE lub ASLEEP. Wynik i przyczyna aktywacji są zapisywane w śladzie, co pozwala później wyjaśnić, dlaczego dany agent został w danej turze pominięty.

Walidacja jest zaimplementowana jako łańcuch niezależnych funkcji, z których każda zwraca listę błędów. Dzięki temu ten sam mechanizm obsługuje zarówno walidację semantyczną, jak i politykę bezpieczeństwa, a raport błędu można przekazać modelowi w pętli naprawy. Pętla naprawy jest ograniczona liczbą prób i zawsze kończy się decyzją, która nie modyfikuje grafu, jeżeli nie udało się uzyskać poprawnej struktury.

### 4.4. Brama transakcyjna i współbieżność

Brama transakcyjna jest jedynym miejscem, które wykonuje operacje mutujące. Jej działanie obejmuje sześć kroków: sprawdzenie wersji i dzierżawy, weryfikację warunków wstępnych, wykonanie operacji typowanych, aktualizację wersji i znaczników czasu, zapis wpisu audytowego oraz dodanie rekordu do skrzynki nadawczej. Wszystkie kroki są wykonywane w jednej transakcji bazy danych, co zapewnia atomowość i izolację.

Wersjonowanie optymistyczne polega na tym, że odczyt zwraca numery wersji encji, a zapis zawiera warunek zgodności. Warunek jest sprawdzany metodą inkrementacji i weryfikacji (ang. increment-then-verify): szablony najpierw zwiększają wersję, a następnie porównują ją z wartością oczekiwaną powiększoną o jeden, dzięki czemu dwa równoległe zapisy nie mogą oba zakończyć się sukcesem. Jeżeli w międzyczasie inna tura zmieniła encję, transakcja kończy się bez zmian, a orkiestrator otrzymuje informację o konflikcie wraz z oczekiwaną i rzeczywistą wersją. W zależności od polityki z tabeli 3.10 tura jest ponawiana, degradowana lub kończona błędem. Dzierżawa zapisu ma krótki termin ważności i jest zwalniana po zatwierdzeniu; wygaśnięcie dzierżawy nie pozwala jednak przejąć tury, której wywołanie modelu jest w toku, ponieważ mogłoby to doprowadzić do podwójnego zapisu.

Skrzynka nadawcza rozwiązuje problem rozdzielenia zapisu od wysyłki. Rekord wysyłki jest zapisywany w tej samej transakcji co zmiana stanu, a proces wysyłki działa po zatwierdzeniu i oznacza rekord jako dostarczony. Powtórzenie wysyłki po awarii jest bezpieczne, ponieważ komenda ma identyfikator idempotencji, a środowisko odrzuca duplikaty. Dzięki temu system realizuje gwarancję co najmniej jednego doręczenia z deduplikacją po stronie odbiorcy.

### 4.5. Integracja z dostawcą modeli

Klient inferencji jest wyłącznie klientem API: nie zawiera silnika, nie ładuje wag i nie zarządza pamięcią GPU. Udostępnia jednolity interfejs dla dostawcy lokalnego, dostawcy zdalnego i atrapy używanej w testach. Wywołanie zawiera kontekst, parametry próbkowania, identyfikator modelu oraz termin wykonania. Odpowiedź jest agregowana ze strumienia i walidowana tym samym schematem, którego używa walidator. Dla partii klient wysyła wiele niezależnych żądań i mapuje wyniki po identyfikatorze żądania, a nie po pozycji, co chroni przed błędnym przypisaniem decyzji do agenta.

Warstwa promptów jest wersjonowana. Prompt systemowy zawiera rolę, twarde reguły (brak prozy, brak znaczników Markdown, zakaz wymyślania identyfikatorów, wyłącznie dozwolone predykaty) oraz definicję schematu. Wersja promptu i skrót gramatyki są zapisywane w śladzie, dzięki czemu można ustalić, z jaką konfiguracją wykonano dany przebieg.

Dostawca lokalny jest uruchamiany z parametrami deterministycznymi: temperatura zero, top_k równy jeden, ustalone ziarno i stała liczba slotów. Rozgrzewka przed pierwszym pomiarem obejmuje sprawdzenie zdrowia serwera, weryfikację skrótu gramatyki oraz dwa zapytania kontrolne, co eliminuje z pomiarów koszt pierwszego ładowania modelu.

### 4.6. Adapter środowiska, świat demonstracyjny i interfejs wiersza poleceń

Adapter środowiska jest interfejsem, który oddziela rdzeń od konkretnego świata. Definiuje operacje inicjalizacji świata, pobrania obserwacji, zastosowania komend oraz pobrania migawki stanu. Rdzeń nie zna pojęć takich jak plansza, grafika czy silnik gry; zna wyłącznie obserwacje i komendy. Dzięki temu ten sam rdzeń można podłączyć do skryptu symulacyjnego, silnika gry albo bota terminalowego.

Na potrzeby weryfikacji zaimplementowano dwa adaptery. Pierwszy, nazwany światem skryptowym, inicjalizuje trzech agentów w dwóch lokacjach i wprowadza zaplanowane zdarzenia zewnętrzne, co pozwala powtarzalnie testować zachowanie systemu. Drugi, generator proceduralny, tworzy świat o zadanej liczbie agentów i losowych relacjach, co jest wykorzystywane w testach skali. Oba adaptery korzystają z ustalonego ziarna i nie zależą od zegara systemowego.

Interfejs wiersza poleceń udostępnia polecenia: inicjalizacja świata, generowanie świata, uruchomienie symulacji, odtworzenie śladu, test współbieżności, kontrola spójności oraz pomiar wydajności. Każde polecenie zapisuje artefakty do katalogu wynikowego: ślad w formacie JSON Lines, podsumowanie tury, migawkę świata oraz plik metryk. Taka organizacja pozwala wykonać całą weryfikację jednym skryptem i zachować komplet danych do analizy po zakończeniu pracy.

### 4.7. Metodyka weryfikacji i wyniki

#### 4.7.1. Pytania badawcze i hipotezy

Weryfikacja odpowiada na cztery pytania badawcze. Pierwsze dotyczy precyzji odzyskiwania wiedzy: czy kontekst ograniczony topologicznie i filtrowany przez widoczność zmniejsza liczbę fałszywych dopasowań w porównaniu z wyszukiwaniem wektorowym przy tym samym budżecie tokenów. Drugie dotyczy odporności na zatrucie wiedzy: czy brama transakcyjna i rozdzielenie prawdy od przekonań ograniczają przenoszenie błędnych treści do pamięci. Trzecie dotyczy skali: czy selektywna aktywacja i przetwarzanie wsadowe pozwalają przeprowadzić sto przebiegów dla około tysiąca agentów w akceptowalnym czasie. Czwarte dotyczy opóźnienia: czy model lokalny w kwantyzacji 4-bitowej z dekodowaniem ograniczonym gramatyką spełnia próg czasu do pierwszego tokenu.

#### 4.7.2. Środowisko pomiarowe i konfiguracje

Pomiary są wykonywane w profilu w pełni lokalnym, na jednym hoście z jedną kartą graficzną, z wyłączonym ruchem wychodzącym i ustaloną wersją obrazów kontenerów; warianty korzystające z API są funkcjonalnie obsługiwane, ale nie są przedmiotem pomiarów porównawczych. Porównywane są trzy konfiguracje: system proponowany z GraphRAG, baseline wektorowy z tym samym szkieletem promptu oraz baseline pełnego kontekstu, w którym do promptu trafia cała historia i wszystkie fakty. Dla każdej konfiguracji wykonuje się pięć przebiegów z różnymi ziarnami i dwa horyzonty czasowe: 50 oraz 200 tur. Łącznie daje to trzydzieści przebiegów pomiarowych oraz dodatkowe przebiegi ablacyjne, w których wyłącza się aktywację, przetwarzanie wsadowe albo gramatykę.

Tabela 4.1. Macierz eksperymentów
| Konfiguracja | Opis | Liczba przebiegów |
|---|---|---|
| graphrag | system proponowany | 10 |
| vector | baseline wektorowy, osiem fragmentów | 10 |
| full | baseline pełnego kontekstu | 10 |
| ablacja aktywacji | graphrag bez selektywnej aktywacji | 5 |
| ablacja partii | graphrag bez przetwarzania wsadowego | 5 |
| ablacja gramatyki | graphrag bez dekodowania ograniczonego gramatyką | 5 |

#### 4.7.3. Metryki

Zestaw metryk obejmuje zarówno jakość, jak i koszt. Metryki jakościowe to odsetek odpowiedzi zgodnych ze schematem, odsetek decyzji poprawnych semantycznie, odsetek halucynowanych encji, odsetek przekonań sprzecznych z prawdą świata, liczba wycieków wiedzy niedozwolonej oraz odsetek wykonanych zadań. Metryki kosztowe to czas do pierwszego tokenu w percentylach p50, p95 i p99, liczba tokenów kontekstu i odpowiedzi, czas ścienny tury, przepustowość wyrażona liczbą agentów na sekundę, efektywność partii oraz zużycie pamięci VRAM.

Tabela 4.2. Definicje metryk weryfikacyjnych
| Metryka | Definicja | Wymaganie |
|---|---|---|
| Zgodność ze schematem | odsetek odpowiedzi poprawnych składniowo | WF_03 |
| Poprawność semantyczna | odsetek decyzji akceptowanych przez walidator semantyczny | WF_03 |
| Halucynowane encje | odsetek decyzji wskazujących nieistniejące identyfikatory | WF_01, WF_02 |
| Sprzeczność przekonania | odsetek przekonań sprzecznych z prawdą świata | WF_01, WF_08 |
| Wyciek wiedzy | liczba elementów niedozwolonych w kontekście | WF_08 |
| TTFT p95 | percentyl 95 czasu do pierwszego tokenu | WN_01 |
| Tokeny kontekstu | liczba tokenów wejścia na turę | WN_04 |
| Agenci na sekundę | liczba obsłużonych tur podzielona przez czas ścienny | WN_06 |
| Zgodność sum kontrolnych | identyczność sum po odtworzeniu przebiegu | WN_07 |

#### 4.7.4. Wyniki opóźnień

Pomiary opóźnień są wykonywane dla partii o rozmiarach 1, 8, 16 i 32, na ustalonym zestawie dwustu promptów o długości od czterystu do tysiąca sześciuset tokenów. Dla każdej partii rejestrowane są percentyle czasu do pierwszego tokenu oraz czas całkowity. Tabela 4.3 zestawia planowany zakres pomiaru; w środowisku prowadzenia prac nie było dostępnego dostawcy inferencji ani mierzalnej pamięci VRAM, więc wiersze pozostają nieuzupełnione (patrz 4.7.4 i 5.5). Celem jest spełnienie progu WN_01 dla partii interaktywnej oraz ocena, jak wzrost partii wpływa na ogon rozkładu.

Tabela 4.3. Wyniki czasu do pierwszego tokenu (**brak pomiaru — ograniczenie sprzętowe**)
| Konfiguracja | Partia | TTFT p50 [ms] | TTFT p95 [ms] | TTFT p99 [ms] |
|---|---|---|---|---|
| graphrag | 1 | brak pomiaru | brak pomiaru | brak pomiaru |
| graphrag | 8 | brak pomiaru | brak pomiaru | brak pomiaru |
| graphrag | 16 | brak pomiaru | brak pomiaru | brak pomiaru |
| graphrag | 32 | brak pomiaru | brak pomiaru | brak pomiaru |
| vector | 8 | brak pomiaru | brak pomiaru | brak pomiaru |
| full | 8 | brak pomiaru | brak pomiaru | brak pomiaru |

Pomiaru nie wykonano: w środowisku prowadzenia prac nie było dostępnego serwera inferencji ani karty
graficznej, na której można by zmierzyć VRAM (patrz 5.5). Zaimplementowany klient mierzy czas do
pierwszego tokenu w trzech fazach budżetu (nagłówki, pierwszy fragment treści, ogon generacji), ale
liczby pozostają nieuzupełnione, a WN_01 i WN_02 traktuje się jako **niezweryfikowane**.

#### 4.7.5. Wyniki skali

Pomiar skali obejmuje światy o 50, 200 i 1000 agentach oraz sto przebiegów dla każdego z nich. Rejestrowane są: liczba agentów aktywnych w turze, liczba wywołań modelu, rozmiar partii, czas ścienny tury, czas stu przebiegów, odsetek tur zdegradowanych oraz szczytowe zużycie pamięci VRAM. Tabela 4.4 zestawia wyniki. Oczekiwana zależność ma charakter nieliniowy: wraz ze wzrostem liczby agentów rośnie udział zachowań rutynowych, dzięki czemu liczba wywołań modelu nie rośnie proporcjonalnie do liczby agentów.

Tabela 4.4. Wyniki skali (model zastępczy, bez opóźnienia inferencji)
| Agenci | Aktywni na turę | Wywołania na turę | Czas tury p95 [s] | Czas 100 przebiegów [min] | Tury zdegradowane [%] |
|---|---|---|---|---|---|
| 50 | 11,2 % | 5,6 | 0,21 | 0,28 | 0 |
| 200 | 11,2 % | 22,4 | 0,66 | 0,86 | 0 |
| 1000 | 10,9 % | 109,4 | 3,25 | 4,47 | 0 |

Wszystkie trzy wiersze zmierzono bezpośrednio (`bench/scale.py --agents 50,200,1000 --passes 100`,
artefakt `benchmarks/scale.json`; Apple M5 Pro, Neo4j 5.26 w kontenerze, **deterministyczny model
zastępczy**). Pomiar obejmuje koszt orkiestracji i grafu, nie opóźnienie rzeczywistego modelu: przy
modelu generującym pierwszy token w 1,5 s czas stu przebiegów zdominowałaby inferencja. Dlatego tabela
**nie** potwierdza progu WN_01; potwierdza jedynie, że warstwa deterministyczna i graf skalują się
zgodnie z modelem selektywnej aktywacji (odsetek aktywnych ~11 % niezależnie od liczby agentów, liczba
wywołań rośnie liniowo od liczby aktywnych, nie od liczby agentów).

#### 4.7.6. Porównanie z baseline'ami

Porównanie jakości odzyskiwania wiedzy odbywa się przy tym samym budżecie tokenów i tym samym modelu. Dla każdego przebiegu rejestrowane są odsetek fałszywych dopasowań, odsetek decyzji poprawnych semantycznie, liczba halucynowanych encji oraz średnia liczba tokenów kontekstu. Tabela 4.5 zestawia koszt kontekstu; metryki jakości wymagają sędziego LLM i pozostają niezmierzone. Istotne jest raportowanie różnic wraz z przedziałem ufności, a nie wyłącznie wartości średnich, ponieważ rozrzut między ziarnami może być znaczny.

Tabela 4.5. Porównanie konfiguracji (koszt kontekstu zmierzony; metryki jakości niezmierzone)
| Metryka | graphrag | vector | full |
|---|---|---|---|
| Fałszywe dopasowania [%] | niezmierzone | niezmierzone | niezmierzone |
| Poprawność semantyczna [%] | niezmierzona | niezmierzona | niezmierzona |
| Halucynowane encje [%] | niezmierzone | niezmierzone | niezmierzone |
| Tokeny kontekstu (średnia, 50 tur) | **779,5** | **931,7** | **1125,0** |
| Tokeny kontekstu (średnia, 200 tur) | **849,2** | **933,0** | **1142,9** |
| TTFT p95 [ms] | brak pomiaru | brak pomiaru | brak pomiaru |

Baseline wektorowy korzysta z deterministycznego embeddera worka słów (hashing, 256 wymiarów), ponieważ model all-MiniLM nie był dostępny w środowisku pomiarowym; ograniczenie odnotowano w podrozdziale 5.4. Koszt kontekstu zmierzono w macierzy 30 uruchomień (`benchmarks/results/summary.csv`, 3 konfiguracje ×
5 ziaren × 2 horyzonty, ten sam budżet 1200 tokenów i ta sama arytmetyka `estimate_tokens`). GraphRAG
zużywa najmniej kontekstu i rośnie najwolniej (779→849 tokenów), pełny kontekst jest najdroższy i
najszybciej nasyca budżet (1125→1143, maksimum 1199). Metryki jakościowe (fałszywe dopasowania,
poprawność semantyczna, halucynowane encje) wymagają sędziego LLM, którego w środowisku pomiarowym nie
było; pozostają niezmierzone.

#### 4.7.7. Spójność i odporność na zatrucie wiedzy

Testy spójności obejmują dwa rodzaje dowodów. Pierwszy to testy współbieżności: sześć scenariuszy z tabeli 2.3, każdy powtórzony dwadzieścia razy, z weryfikacją, że konflikt kończy się dokładnie jednym zatwierdzeniem i brakiem utraty aktualizacji. Drugi to test wstrzyknięcia błędnej wiedzy: model otrzymuje celowo spreparowaną odpowiedź zawierającą nieistniejący identyfikator, sprzeczny fakt albo fragment przypominający zapytanie Cypher. Oczekiwany wynik jest jednoznaczny: decyzja zostaje odrzucona, graf nie zmienia się, a próba jest odnotowana w śladzie. Tabela 4.6 zestawia wyniki zbiorcze: sześć scenariuszy współbieżności po 20 powtórzeń oraz kontrolę spójności po przebiegu (14 reguł, trzy przebiegi po 50 tur).

Tabela 4.6. Wyniki testów spójności (zmierzone)
| Test | Liczba prób | Naruszenia niezmienników | Utraty aktualizacji | Zaakceptowane wstrzyknięcia |
|---|---|---|---|---|
| Konflikt lokalizacji | 120 | 0 | 0 | 0 |
| Konflikt zajęcia zadania | 120 | 0 | 0 | 0 |
| Zajęcie przedmiotu | 120 | 0 | 0 | 0 |
| Równoległa zmiana zaufania | 120 | 0 | 0 | 0 |
| Nielegalne przejście zadania | 120 | 0 | 0 | 0 |
| Powtórzenie tury (idempotencja) | 120 | 0 | 0 | 0 |
| Kontrola spójności C01–C14 po 50 turach | 3 przebiegi | 0 | 0 | 0 |

Sześć scenariuszy współbieżności (`tests/concurrency`, każdy × 20 powtórzeń) kończy się brakiem
naruszeń i brakiem utraty aktualizacji; `socius consistency-check` na grafie po przebiegu zwraca zero
naruszeń wszystkich czternastu reguł, a po celowym uszkodzeniu kończy się kodem 5 i wskazuje regułę
(C05, C12). Wiersz „zaakceptowane wstrzyknięcia” odnosi się do deterministycznych reguł; ocena z
sędzią LLM nie została wykonana.
| Powtórzone zdarzenie | 120 | — | — | — |
| Awaria między zapisem a wysyłką | 40 | — | — | — |
| Wstrzyknięcie błędnej wiedzy | 100 | — | — | — |

### 4.8. Dyskusja i ograniczenia

Przedstawiony projekt ma kilka ograniczeń, które należy uwzględnić przy interpretacji wyników. Po pierwsze, model w kwantyzacji 4-bitowej jest kompromisem między jakością a kosztem; jego zdolność do złożonego wnioskowania jest mniejsza niż modeli większych, co może objawiać się większą liczbą decyzji wymagających naprawy. Po drugie, pomiary są wykonywane na jednym hoście i w jednej konfiguracji sprzętowej, więc wartości progowe mają charakter referencyjny, a nie uniwersalny. Po trzecie, świat symulacyjny jest uproszczony i generowany proceduralnie, co ogranicza ekologiczną trafność wniosków o zachowaniach społecznych.

Kolejnym ograniczeniem jest brak trenowania modelu. Praca świadomie rezygnuje z dostrajania adapterów na rzecz modelu bazowego z dekodowaniem ograniczonym gramatyką, ponieważ celem jest weryfikacja architektury orkiestracji, a nie jakości modelu. Wpływ dostrajania na jakość decyzji pozostaje zatem kwestią otwartą i jest wskazany jako kierunek dalszych prac.

Odrębnym ograniczeniem jest charakter testów spójności: scenariusze są zaprojektowane przez autora i mogą nie wyczerpywać wszystkich możliwych przeplotów. Ograniczenie to jest częściowo kompensowane przez powtarzanie prób i przez deterministyczne ziarna, ale nie eliminuje ryzyka, że w środowisku produkcyjnym wystąpi kombinacja zdarzeń nieobjęta testami.

Na koniec należy podkreślić, że wyniki jakościowe zależą od stosowanego modelu i wersji promptu. Dlatego w śladzie przebiegu zapisywane są identyfikator modelu, skrót gramatyki i wersja promptu, a raportowanie wyników bez tych informacji byłoby niepełne.
