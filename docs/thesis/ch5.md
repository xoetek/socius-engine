## 5. Podsumowanie i wnioski

### 5.1. Zrealizowany zakres

W pracy zaprojektowano i zaimplementowano architekturę orkiestracji autonomicznych agentów opartą na grafowej bazie danych pełniącej rolę jednego źródła prawdy. System został zrealizowany jako deterministyczny rdzeń typu headless, udostępniający bibliotekę, interfejs wiersza poleceń oraz interfejs programistyczny REST i WebSocket. Rdzeń obejmuje warstwę trwałości z modelem widoczności wiedzy, mechanizm GraphRAG wycinający ego-centryczny podgraf, potok walidacji i bramę transakcyjną, hybrydową warstwę wnioskowania z podziałem na System 1 i System 2 oraz mechanizmy współbieżności i odtwarzania po awarii. Warstwa modeli jest przy tym wymienna: rdzeń nie zawiera silnika inferencji, lecz jest klientem zewnętrznego dostawcy API, dzięki czemu ten sam kod działa w trybie w pełni lokalnym, hybrydowym i w pełni chmurowym. Determinizm dotyczy rdzenia orkiestracji, walidacji, kolejności i zapisu, a nie treści decyzji generowanych przez model: symulacja jako całość jest niedeterministyczna z założenia, natomiast każdy przebieg jest odtwarzalny z zapisanego śladu decyzji (WN_07).

Zakres zrealizowany różni się w dwóch punktach od pierwotnych założeń szkicu. Po pierwsze, zrezygnowano z wbudowanego wizualnego środowiska testowego na rzecz referencyjnego adaptera środowiska i przeglądarki śladów; interfejs graficzny jest warstwą zewnętrzną, którą integrator może dostarczyć niezależnie. Po drugie, zrezygnowano z trenowania adapterów LoRA; model bazowy w kwantyzacji 4-bitowej z dekodowaniem ograniczonym gramatyką okazał się wystarczający dla celów weryfikacji architektury, a dostrajanie pozostawiono jako kierunek dalszych prac. Obie zmiany wynikają z analizy z rozdziału 2 i zostały uzasadnione w rozdziale 3.

### 5.2. Odpowiedzi na pytania badawcze

Odpowiedź na pierwsze pytanie badawcze dotyczy precyzji odzyskiwania wiedzy. Architektura zapewnia deterministyczne wycinanie podgrafu oraz filtrowanie widoczności na poziomie zapytania, dzięki czemu kontekst zawiera wyłącznie elementy osiągalne z rdzenia agenta i dozwolone przez model widoczności. Porównanie z baseline'em wektorowym i pełnym kontekstem wykonano w podrozdziale 4.7.6; tabela 4.5 zestawia koszt kontekstu. Pomiar kosztu kontekstu dla trzech konfiguracji (GraphRAG, wektorowy top-k, pełny kontekst) przy tym samym budżecie 1200 tokenów wykonano w macierzy 30 uruchomień (tabela 5.4); średni koszt kontekstu wyniósł 779–849 tokenów dla GraphRAG, 932–933 dla baseline'u wektorowego i 1125–1143 dla pełnego kontekstu przy 50 i 200 turach. **Ograniczenie:** odsetka fałszywych dopasowań nie zmierzono — wymaga on oceny sędziego LLM, a w środowisku pomiarowym nie był dostępny żaden dostawca modelu (patrz 5.5). Hipoteza o niższym odsetku fałszywych dopasowań pozostaje zatem niepotwierdzona pomiarowo; wspiera ją wyłącznie analiza konstrukcji zapytania i testy niezmienników widoczności (C12, INV-13).

Odpowiedź na drugie pytanie badawcze dotyczy odporności na zatrucie wiedzy. Rozdzielenie prawdy świata i przekonań oraz brama transakcyjna tworzą mechanizm, w którym twierdzenie modelu może stać się wyłącznie przekonaniem, a nie faktem świata. Testy wstrzyknięcia błędnej wiedzy z podrozdziału 4.7.7 sprawdzają, czy przygotowane odpowiedzi są odrzucane, a graf pozostaje niezmieniony. Testy wstrzyknięcia błędnej wiedzy są wykonywane przez `socius consistency-check` na grafie po uruchomieniu: w czystym świecie wszystkie 14 reguł zwraca zero naruszeń, a po celowym uszkodzeniu (usunięcie krawędzi `LOCATED_IN`, usunięcie `visibility`) polecenie kończy się kodem 5 i wskazuje regułę (C05, C12). Wstrzyknięcie twierdzenia modelu pozostaje `truth='claim'`; promocja do prawdy świata wymaga jawnej akcji orkiestratora z dowodem. **Ograniczenie:** nie przeprowadzono serii z sędzią LLM, więc liczby z tabeli 4.6 obejmują wyłącznie reguły deterministyczne.

Odpowiedź na trzecie pytanie badawcze dotyczy skali. Selektywna aktywacja i przetwarzanie wsadowe zostały zaprojektowane tak, aby liczba wywołań modelu rosła wolniej niż liczba agentów, ponieważ większość zachowań jest realizowana deterministycznie. Pomiary dla 50, 200 i 1000 agentów wykonano w podrozdziale 4.7.5 (`bench/scale.py`, artefakt `benchmarks/scale.json`, znacznik commita i flaga `dirty=false` w każdym wierszu): 1000 agentów × 100 przebiegów zakończyło się w **252,7 s** przy **9,8 %** agentów aktywnych na turę, **98,2** wywołań modelu na turę (limit 160) i **0** turach zdegradowanych; dla 200 agentów 49,9 s przy 9,8 %, a dla 50 agentów 14,8 s przy 9,1 %. Cel ≤ 30 min został zatem osiągnięty, ale **przy zastępczym, deterministycznym modelu** (bez rzeczywistej inferencji): pomiar obejmuje koszt orkiestracji i grafu, nie opóźnienie modelu.

Odpowiedź na czwarte pytanie badawcze dotyczy opóźnienia pojedynczej decyzji. Model lokalny w kwantyzacji 4-bitowej z dekodowaniem ograniczonym gramatyką jest uruchamiany z parametrami deterministycznymi i rozgrzewany przed pomiarem, co ogranicza wariancję. **Pomiaru nie wykonano.** W środowisku, w którym prowadzono prace, nie było ani serwera inferencji (porty 8080/8081 nieosiągalne), ani karty graficznej z pamięcią VRAM możliwą do zmierzenia; nie wygenerowano więc percentyli TTFT ani zużycia VRAM. Zgodnie z zasadą nieprzedstawiania niezmierzonych wartości, WN_01 i WN_02 pozostają **niezweryfikowane**, a rozdział 4.5 opisuje mechanizm (trzy fazy budżetu: nagłówki, pierwszy token, ogon generacji) i instrumentację, nie wynik. Weryfikacja wymaga uruchomienia profilu referencyjnego na sprzęcie opisanym w podrozdziale 4.7.2.

### 5.3. Wkład pracy

Głównym wkładem pracy jest przeniesienie odpowiedzialności za spójność stanu z modelu językowego na deterministyczną warstwę orkiestracji. W praktyce oznacza to pięć elementów. Pierwszym jest model danych rozdzielający prawdę świata, przekonania i twierdzenia modelu, wraz z mechanizmem promowania twierdzenia do faktu wyłącznie na podstawie dowodów. Drugim jest GraphRAG z filtrowaniem widoczności, w którym o zawartości kontekstu decyduje topologia i uprawnienia, a nie podobieństwo wektorowe. Trzecim jest model współbieżności oparty na barierze tury, dzierżawach, wersjonowaniu optymistycznym i skrzynce nadawczej, który pozwala bezpiecznie przetwarzać równoległe tury. Czwartym jest mechanizm selektywnej aktywacji i przetwarzania wsadowego, który czyni symulację tysiąca agentów wykonalną na jednym hoście bez rezygnacji z wnioskowania modelu tam, gdzie jest ono potrzebne. Piątym jest elastyczność wdrożenia: ten sam kontrakt pozwala uruchomić modele lokalnie, hybrydowo albo przez API, a wybór należy do integratora i nie wymaga zmian w rdzeniu.

Wkładem porządkującym jest również sposób traktowania warstw: środowisko, interfejs użytkownika i dostawca modelu są wymienne, a rdzeń pozostaje niezmieniony. Dzięki temu praca nie jest opisem jednej aplikacji, lecz propozycją architektury, którą można osadzić w różnych systemach docelowych.

Należy wyraźnie odróżnić rozszerzalność od kierunków dalszych prac. Rozszerzalność nie jest postulatem na przyszłość, lecz właściwością dostarczonego rozwiązania: adapter środowiska, interfejs wnioskowania, model danych i warstwa interfejsu są wydzielone za portami, a ich wymiana nie wymaga modyfikacji rdzenia. Kierunki opisane w podrozdziale 5.5 dotyczą konkretnych implementacji tych punktów rozszerzeń, a nie samej możliwości rozbudowy systemu.

### 5.4. Ograniczenia

Najważniejszym ograniczeniem jest charakter weryfikacji: pomiary są wykonywane na jednym hoście i w jednej konfiguracji sprzętowej, a świat symulacyjny jest uproszczony. Wyniki liczbowe należy zatem traktować jako referencyjne dla opisanej konfiguracji, a nie jako uniwersalne wartości progowe. Drugim ograniczeniem jest rezygnacja z dostrajania modelu, co oznacza, że jakość decyzji zależy od modelu bazowego i użytego promptu. Trzecim jest ograniczony zestaw scenariuszy współbieżności: mimo powtarzania prób nie wyczerpują one wszystkich możliwych przeplotów.

Ograniczeniem jest również zakres weryfikacji integracji: pomiary obejmują wyłącznie adapter referencyjny i dwa modele lokalne, mimo że architektura dopuszcza inne adaptery i innych dostawców modeli. Sama wymienność jest zaprojektowana i przetestowana na poziomie kontraktów, ale nie została zweryfikowana w rzeczywistym silniku gry. Podobnie tryb API nie został objęty pomiarami porównawczymi: jego opóźnienie i koszt zależą od dostawcy, więc wymagałyby odrębnego eksperymentu. Odtwarzalność przebiegu nie opiera się przy tym na determinizmie wyjścia modelu: orkiestrator jest deterministyczny przy ustalonym stanie świata, zdarzeniach i ziarnie, decyzje agentów są próbkowane, a przebieg odtwarza się z zapisanego dziennika decyzji (wierność bajtowa wyłącznie w profilu replay/mock).

Ograniczeniem pomiaru jest również zastępczy embedder baseline’u wektorowego (deterministyczny worek słów zamiast modelu all-MiniLM), co może zaniżać jakość wyszukiwania wektorowego; macierz kontekstu jest przez to porównaniem kosztu, a nie pełnym porównaniem trafności.

Ograniczeniem jest również brak oceny z udziałem ludzi. Kryteria takie jak zasadność decyzji czy jakość dialogu są oceniane przez reguły i przez model sędziego, co wprowadza ryzyko obciążenia. W pracy raportowane są zarówno metryki automatyczne, jak i założenia przyjęte przy ocenie, aby umożliwić czytelnikowi oszacowanie tego ryzyka.

### 5.5. Kierunki dalszych prac

Wymienione poniżej kierunki nie oznaczają konieczności przebudowy architektury. Każdy z nich wykorzystuje punkt rozszerzeń opisany w rozdziale 3, a różnica dotyczy zakresu implementacji, nie samej struktury systemu.

Pierwszym kierunkiem jest dostrajanie modelu. Adaptery LoRA mogłyby poprawić jakość decyzji i skrócić prompt, a dane treningowe mogłyby pochodzić z zatwierdzonych śladów symulacji. Drugim kierunkiem jest rozproszenie obliczeń: wiele hostów z niezależnymi partiami agentów i wspólną bazą wymagałoby jednak zaawansowanego protokołu uzgadniania stanu, co wykracza poza zakres pracy. Trzecim kierunkiem jest wzbogacenie środowiska: rzeczywisty silnik gry, więcej typów akcji i bardziej złożone interakcje społeczne pozwoliłyby ocenić architekturę w warunkach bliższych praktyce.

Czwartym kierunkiem jest rozwój warstwy narratora: generowanie zdarzeń globalnych, streszczeń i kronik wymaga dalszych badań nad tym, jak walidować treści narracyjne, które nie są faktami świata. Piątym kierunkiem jest interfejs użytkownika: opcjonalna przeglądarka śladów mogłaby stać się pełnym narzędziem diagnostycznym dla integratorów.

### 5.6. Zakończenie

Praca pokazuje, że spójna pamięć długoterminowa agentów nie jest problemem modelu językowego, lecz problemem inżynierii danych. Model może formułować propozycje, ale o stanie świata powinien decydować deterministyczny mechanizm, który potrafi zweryfikować, zapisać i odtworzyć każdą zmianę. Przyjęta architektura realizuje tę zasadę w sposób możliwy do wdrożenia lokalnie lub w modelu hybrydowym, tani w utrzymaniu i odporny na typowe błędy modeli generatywnych: halucynacje, mylenie przekonań z faktami oraz utratę spójności przy równoległych zapisach.

Jednocześnie praca pokazuje granice takiego podejścia: deterministyczny rdzeń nie zastępuje jakości modelu, a mechanizmy walidacji nie eliminują błędów semantycznych, lecz ograniczają ich skutki. Dalszy rozwój powinien zatem obejmować zarówno doskonalenie modeli, jak i rozwijanie architektury w kierunku większej skali i bogatszych środowisk.

### 5.7. Wariant zdalny (eksperyment opcjonalny)

Po zakończeniu pomiarów lokalnych wykonano dodatkowy, wyraźnie wydzielony eksperyment z dostawcą
zdalnym zgodnym z interfejsem OpenAI (model `deepseek-flash`, endpoint `https://api.deepseek.com`), aby
uzyskać (a) punkt odniesienia dla opóźnienia zdalnego oraz (b) pomiar odsetka decyzji poprawnych
semantycznie, którego środowisko lokalne nie mogło dostarczyć. **Liczby te nie wchodzą do kolumny
lokalnej** (tabela 4.3 pozostaje pusta, WN_01 i WN_02 pozostają niezweryfikowane dla profilu
lokalnego) i nie zastępują pomiaru VRAM (WN_02), którego dostawca zdalny nie ujawnia.

| Parametr | Wartość |
|---|---|
| Model / endpoint | `deepseek-flash` / `https://api.deepseek.com` |
| Wykryte możliwości | `json_schema=False`, `json_object=True`, `grammar=False` |
| Tryb ustrukturyzowany (negocjowany) | `json_object` + kontrakt w promptcie |
| Tury / przebiegi | 20 tur, 10 przebiegów, ziarno 42 |
| Tury zdegradowane | 2 z 20 |
| Odsetek tur wymagających naprawy | 50 % |
| Średnia liczba prób na turę | 1.6 |
| Tokeny kontekstu (średnia) | 467.1 |
| Czas ścienny | 183.68 s (z 2 s przerwą między turami) |

Pomiar ujawnił trzy rzeczy, których nie pokazałby model zastępczy. Po pierwsze, dostawca **odrzuca**
`response_format` typu `json_schema` (HTTP 400), więc rdzeń negocjuje tryb `json_object` i przekazuje
kontrakt decyzji w promptcie; bez tego model wymyśla własny kształt JSON i wszystkie tury degradują.
Po drugie, ziarno 64-bitowe wykraczało poza dopuszczalny zakres dostawcy — rdzeń maskuje je teraz do
63 bitów, co pozostaje deterministyczne. Po trzecie, `task_ref` okazał się metadanymi kontekstu, a nie
decyzją: gdy model go pomijał, był to najczęstszy powód odrzucenia, więc potok uzupełnia go ze zrzutu.

Opóźnienie zdalne jest o rząd wielkości większe niż próg WN_01 (p50 ok. 2,7 s, p95 ok. 11,5 s przy
20 turach), co potwierdza tezę pracy, że profil lokalny jest jedynym właściwym odniesieniem dla
wymagania czasu odpowiedzi; wariant zdalny należy traktować jako funkcjonalny, nie wydajnościowy.
Eksperyment jest odtwarzalny poleceniem `uv run python bench/external_pilot.py --ticks 10`, a wynik
znajduje się w `benchmarks/results/external/pilot.json`.

**Pomiar A/B (80 ticków).** Aby zmierzyć wpływ normalizacji koperty decyzji na odsetek napraw
(D16), porównano dwie odsłony po 80 ticków: trzy agenty, scenariusz `demo-42`, ziarno 42, świeży graf
przed każdą odsłoną (`reset_verified=true`), tryb `json_object`, budżet kontekstu 1200 tokenów,
`MAX_DECISION_TOKENS=1600`, System 2 **wyłączony w obu odnogach**. Odnoga A to historyczny baseline
`4386cac`, którego **nie próbkowano ponownie**: dostawca jest niedeterministyczny, więc nowy przebieg
dodałby szum próbkowania, a nie informację. Odnoga B to świeży przebieg na commicie D16 `d95d966`
z `dirty=false`. Odnogi B i B+S2 używają tych samych **parametrów próbkowania** co pomiar X2, ale
odnoga A nie jest wobec B odniesieniem wyłącznie normalizacyjnym: to historyczna próbka `4386cac`,
pobrana przed przebudową `SYSTEM_PROMPT` i `_structured_hint` w ramach X2, przed zmianą budowniczego
kontekstu i przy budżecie decyzji 700 tokenów (`MAX_DECISION_TOKENS=700`). Sam D16 nie zmienił ani
promptu, ani budowniczego kontekstu — `git diff main..HEAD -- src/socius_engine/orchestrator/context_builder.py`
jest pusty, a stałe promptu pozostają przez tę bramę nietknięte — więc różnica A→B jest **efektem
łącznym X2 i D16**, a nie samą normalizacją; porównaniem wyłącznie D16 jest `B_x2` (`c0cf5d8`) →
`B_d16` (`d95d966`). Normalizator działa między parsowaniem a walidacją. Dostawca to `deepseek-flash`
(rozwiązany identyfikator `deepseek-flash`, nazwa `DeepSeek-V4.1-Flash`), limit czasu 60 000 ms,
2 ponowienia; obie nowe ślady przechodzą weryfikację odtwarzania. Pełny zapis poleceń, commitów
i metryk znajduje się w `benchmarks/results/external/ab-summary.json` oraz w `ab-armB-d16/summary.json`.

Tabela 5.1. Porównanie A/B na dostawcy zdalnym (80 ticków, jedno ziarno)
| Metryka | A (`4386cac`) | B (D16, `d95d966`) |
|---|---|---|
| Tury | 38 | 25 |
| Tury zdegradowane | 16 | **1** |
| Tury z wieloma próbami (próby > 1, bez tur transportowych) | 17 (60,7 % z 28) | **7 (29,2 % z 24)** |
| Naprawy schematu (próby > 1 i odrzucenie inne niż transport — definicja T3) | — (ślad sprzed diagnostyki odrzuceń: 17 tur nieklasyfikowalnych) | **7 (29,2 % z 24)** |
| Tury z wieloma próbami na wszystkich turach | 17 (44,7 % z 38) | 7 (28,0 % z 25) |
| Awarie transportu | 10 | 1 (`RetryableError: empty response`) |
| `E_SCHEMA_MISSING_FIELD` (`turn_errors`) | 0 | 6 |
| `E_UNKNOWN_ACTION` (`turn_errors`) | 17 | 2 |
| `E_TASK_ILLEGAL_TRANSITION` (`turn_errors`) | 12 | 0 |
| `E_SCHEMA_ENUM` (`turn_errors`) | 2 | 0 |
| `InferenceClientError` (`turn_errors`) | 10 | 1 |
| `E_JSON_PARSE` (`metrics.errors`) | — | 2 |
| Akcje (`actions`, wszystkie tury) | 17 SPEAK, 20 WAIT, 1 BEGIN | 16 SPEAK, 7 WAIT, 2 BEGIN |
| Zamknięte zadania | 0 | 0 |
| Zdarzenia w kontekście (zachowane / odrzucone) | 135 / 48 | 150 / 13 |
| Tokeny kontekstu (maks.) | 1196 | 1197 |
| TTFT p50 / p95 [ms] | 2396 / 4080 | 3061 / 5917 |

Denominatory tabeli są jawne, ponieważ D16 rozdzielił starą, pojedynczą liczbę napraw na dwie miary,
a trzecia pozostaje historyczna. Pierwsza to `multi_attempt_rate`: udział tur z liczbą prób większą
niż jeden (licznik `multi_attempt_turns`), mierzony po turach bez awarii transportu; jest to ta sama
wielkość, którą pomiar X2 zapisywał pod kluczem `repair_rate`, a wiersz „tury z wieloma próbami na
wszystkich turach” podaje jej surowy udział po wszystkich turach (`multi_attempt_rate_all_turns`).
Druga to wąska definicja kontraktu T3: `schema_repair_rate` liczy wyłącznie tury z liczbą prób
większą niż jeden, w których co najmniej jedna odrzucona próba ma kod błędu inny niż awaria
transportu; tura zakończona awarią transportu nie jest naprawą i wypada z mianownika, a licznik
wymaga obecności rekordu odrzucenia. Trzecia, `schema_repair_rate_all_turns`, dzieli ten sam wąski
licznik przez wszystkie tury. W odniesieniu A wąska miara jest `—`: ślad `4386cac` powstał przed
diagnostyką odrzuceń i nie zawiera `rejected_attempts`, więc wszystkie 17 tur z wieloma próbami jest
**nieklasyfikowalnych** (0 sklasyfikowanych) i **nie** są one raportowane jako naprawy schematu, tylko
jako tury z wieloma próbami. W odniesieniu B nieklasyfikowalnych tur nie ma (7 = 7), a w B+S2 jest
jedna: tick 61 z `attempts=3` i `E_STALE_SNAPSHOT`, bez rekordów odrzuceń. Awarie transportu są liczone
osobno (A: 10, B: 1), ponieważ nie ponawiają tury, więc nie są naprawami schematu. Wiersz
`E_JSON_PARSE` to `metrics.errors`, czyli odrzucenia zdiagnozowane przy ponowieniu; dla odnogi A jest
on `—`, ponieważ jej ślad powstał przed diagnostyką odrzuceń
(`rejected_attempts`), a nie dlatego, że odrzuceń nie było. Histogram `finish_reason` jest w obu
odnogach w całości `none` (A: 38, B: 25), ponieważ dostawca nie przesyła powodu zakończenia strumienia.
Akcje liczą wszystkie tury, także zdegradowane `WAIT` (A: 20 `WAIT`, nie 4); wszystkie liczby pochodzą
z jednego bloku `metrics` w `ab-summary.json`.

Odnoga B obniża odsetek tur z wieloma próbami z 60,7 % do 29,2 % na turach porównywalnych (44,7 % →
28,0 % na wszystkich turach), a wąska miara napraw schematu zmienia się z 17 tur nieklasyfikowalnych
w A na 7 w B; B zmniejsza przy tym liczbę awarii transportu z 10 do 1 i tur zdegradowanych z 16 do 1.
Ta różnica A→B jest jednak **efektem łącznym X2 i D16**, a nie samą normalizacją, ponieważ odnoga A
powstała przed przebudową promptu, budowniczego kontekstu i budżetu decyzji. Porównaniem wyłącznie
D16 jest odniesienie przednormalizacyjne `B_x2` (`c0cf5d8`): przy 22,7 % (5 z 22 tur porównywalnych) w
`B_x2` wielokrotne próby w B wynoszą 29,2 % (7 z 24) i 28,0 % (7 z 25), czyli w tej próbce **nie ma
poprawy**, a przy jednym ziarnie i niedeterministycznym dostawcy wynik nie rozstrzyga o efekcie
normalizacji w żadną stronę. **Nie jest to wynik poniżej 10 %** i taki wniosek nie jest tu stawiany.
Normalizacja **nie** eliminuje tur zdegradowanych i w tej próbce **nie** zamyka żadnego zadania:
wątek długu Kaela i Barrisa pozostaje otwarty w ticku 80, z terminem renegocjowanym na tick 90; jedno
zadanie zamyka dopiero odnoga B+S2. Siedem tur naprawy to osiem odrzuceń: dwa `E_JSON_PARSE` i sześć
`E_SCHEMA_MISSING_FIELD`; tick 72 niesie oba (`attempts=3`). Odrzucenia `E_JSON_PARSE`: odpowiedź
dostawcy została urwana w środku napisu, a strumień nie zgłosił `finish_reason` (urwanie transportowe,
nie limit tokenów; ścieżka `finish_reason="length"` z ponowieniem większego budżetu jest pokryta
testem). Odrzucenia `E_SCHEMA_MISSING_FIELD`: model pomija **poziom decyzji** pole `rationale`,
wypełniając jednocześnie `action.rationale` (6/6 w B, 3/3 w B+S2), więc normalizator nie ma czego
przenieść i nie może tego pola wymyślić. Normalizator D16 zmierzył przy tym **zero** odrzuconych
kluczy koperty (`dropped_keys` = 0) i **zero** odrzuceń nadmiarowych kluczy
(`extra_key_rejections` = 0) w obu świeżych odnogach, czyli dryf kształtu, który
przerwał próbę przedbramową, w tej próbce się nie powtórzył; o poprawności normalizatora rozstrzygają
deterministyczne testy jednostkowe i kontraktowe, nie ten przebieg. Klasa braku dialogu wyniosła 0 w
obu odnogach (w przerwanej próbie przed D16 było to 23 próby, zapisane w `aborted-attempts.json`).

**Proveniencja pomiaru A/B.** Tabela 5.1 opisuje świeżą próbkę D16 z commita `d95d966`
(`dirty=false`); oba nowe ślady przechodzą weryfikację odtwarzania (`digests_verified=true`, 80/80
ticków w B i w B+S2). Odnoga A to historyczna próbka `4386cac`, niepróbkowana ponownie: jej ślad
został wyłącznie przeliczony checksumowo (treść i metryki bez zmian); różni się ona od B także
promptem, budowniczym kontekstu i budżetem decyzji, więc różnica A→B jest efektem łącznym X2 i D16
(patrz akapit wprowadzający), a nie samą normalizacją. `model_resolved` jest `null`,
ponieważ rozwiązywanie identyfikatora modelu przez `GET /v1/models` nie istniało w tym commicie, więc
identyfikator po stronie dostawcy jest niepoznawalny retrospektywnie i nie jest zgadywany. Historyczna
odnoga X2 (`c0cf5d8`) pozostaje w `ab-summary.json` jako `B_x2` (`B_x2_with_s2`): jest to czytana
tylko referencja przednormalizacyjna, utrzymywana w schemacie metryk X2, a nie pomiar D16. Przerwana
próba na drzewie końcowym pozostaje zapisana w `benchmarks/results/external/aborted-attempts.json` i
nie jest raportowana jako odnoga. Z perspektywy inżynierskiej brama ujawniła defekt zapisu:
`recorded_digest` był wyliczany przed dopisaniem skumulowanych liczników Systemu 2 do rekordu, więc
każdy tick narratora był utrwalany ze skrótem, którego odtwarzanie nie mogło odtworzyć; skrót jest
teraz liczony z rekordu końcowego i świeży ślad B+S2 przechodzi weryfikację odtwarzania. Pomiar
obejmuje jedno ziarno (42) i niedeterministycznego dostawcę, więc jest porównaniem kierunkowym, a nie
statystycznym.

Rozmowa pozostaje stanowa w obu odnogach, a w B wątek Kael–Barris konsekwentnie odwołuje się do
poprzednich linii: t48 („Dobrze, Barris — słyszałem tick 55…”) wyznacza termin, t58 („minął tick
55…”) egzekwuje go, t60 i t61 ustalają dług jako 15 sztuk złota, z 3 płatnymi od razu i 12 wymagalnymi
do ticka 90, t70 („Czekam na odpowiedź, o którą prosiłem w ticku 67…”) przypomina pytanie, t72
(„potwierdzam wprost: 12 sztuk domykam do ticka 90”) je zamyka, a t73 („usłyszałem tick 72 i
zapamiętałem…”) potwierdza odbiór. To ta sama rozmowa, nie monolog.

**Konfirmacja z Systemem 2 (80 ticków, poza A/B).** Osobny przebieg B z włączonym narratorem wykonał
80 ticków i odnotował `system2_calls=8`, `system2_skipped=72`, `system2_committed=8`,
`system2_rejected=0`, `system2_errors=0`. Osiem propozycji trafiło do grafu przez bramę
transakcyjną, m.in. `7c1f4c2e-9a3b-4d21-8b57-2f6d0c4e5a11` (`REFLECTION`, tick 0) i
`c3f1a7de-5b29-4a86-9a10-2f7d84be6c41` (`REFLECTION`, tick 70); każda jest widoczna w śladzie jako
`system2_last_committed`. Czas ticku nie zależy od narratora: średnia/maksimum 2811,7/33 204 ms w B
wobec 1753,8/21 339 ms w B+S2. Dwie z 23 tur były zdegradowane, obie z powodu `E_STALE_SNAPSHOT`
(ticki 61 i 71) — to odłożona konkurencja zapisów S2 z turami agentów (D15); jest raportowana, a nie
ukrywana. Niezależnie od obecności narratora odnotowano trzy tury naprawy schematu (13,0 %), a czwarta
tura z wieloma próbami (tick 61, `attempts=3`, `E_STALE_SNAPSHOT`) jest odłożoną kontencją D15 i nie
jest naprawą schematu; przebieg zamknął jedno zadanie (`COMPLETE_TASK`).
Artefakt: `benchmarks/results/external/ab-armB-s2-d16/summary.json`
(pola `metrics.degraded_reasons` i `metrics.stale_snapshot`).

**Brama D20: naprawa i degeneracja (80 ticków).** Po D16 zmierzono świeżą odnogę B na commicie D20 `0062d2d` (`dirty=false`, 80/80 ticków, `reset_verified=true`); dostawca rozwiązał ten sam identyfikator `DeepSeek-V4.1-Flash` co baseline `B_d16`, więc baseline'u nie próbkowano ponownie. Odnoga D20 ma 23 tury, **zero** tur z wieloma próbami i **zero** napraw schematu (D16: 7 z 24, 29,2 %); odrzucenia `E_SCHEMA_MISSING_FIELD` w tej próbce **nie wystąpiły** (w D16: sześć). Normalizator przeniósł na poziom decyzji 2 wartości `rationale` (3 w B+S2) i 15 wartości `dialogue` (16 w B+S2), ale tylko przeniesienie `rationale` może zmienić wynik walidacji: poziom decyzji `dialogue` jest opcjonalny, więc przeniesienia dialogu są telemetrią, a nie warunkiem akceptacji. Brak tych odrzuceń dotyczy innej próbki (23 tury wobec 25 w D16), więc nie jest przypisywany samym przeniesieniom; górna granica wpływu przeniesień `rationale` na naprawy to 2 z 23 tur. Odnoga B+S2 ma 25 tur, 4 tury z wieloma próbami i **jedną** naprawę schematu (`E_REF_UNKNOWN_NODE`, 4,0 %); trzy tury zostały urwane przez budżet tokenów (`E_TRUNCATED`) i wszystkie odzyskane w drugiej próbie przy większym budżecie, przy zerowych awariach transportu i zerowych pustych odpowiedziach. Bramka powtórzeń dialogu nie zablokowała w tej próbce żadnej propozycji (`repetitions_blocked=0`), więc liczby nie dowodzą jej wpływu — jej działanie pokrywają deterministyczne testy jednostkowe. Blok degeneracji jest diagnostyczny, nie jakościowy i **nie poprawia się** w tej próbce: w D20 15/15 wypowiedzi jest różnych (0 dosłownych powtórzeń), otwieracze 0,133 (D16: 0,188), ponowne użycie 6-gramów 15,97 % (D16: 2,88 %), MATTR-50 0,8278 (D16: 0,8368); w B+S2 13/13 różnych wypowiedzi, otwieracze 0,154 (D16: 0,385), 6-gramy 6,27 % (D16: 3,89 %), MATTR-50 0,8483 (D16: 0,8730). Jedynym dopasowaniem „słownika silnika” jest słowo `tick`, którego użycia wymaga prompt; pełny blok jest w artefakcie. To **nie** jest twierdzenie o poprawie prozy ani wynik „< 10 %”; pomiar obejmuje jedno ziarno i jednego dostawcę, więc jest kierunkowy, nie statystyczny. Artefakt: `benchmarks/results/external/ab-summary.json` (`d20_repair`).

**Brama D21: kontrakt promptu — `rationale` ogłaszane raz (80 ticków).** D20 usunął objaw
niejednoznacznego promptu (przeniesienie w kodzie), a D21 sprawdził jego przyczynę, zmieniając
**jedną** zmienną: z bloku `_structured_hint` usunięto pole `rationale` z sześciu kształtów akcji,
zostawiając je wyłącznie na poziomie decyzji (pole wymagane, `decision.py:233`). `SYSTEM_PROMPT`,
warunek wstrzykiwania podpowiedzi i budowniczy kontekstu pozostały bajtowo identyczne. Zmierzono dwie
świeże odnogi w jednym oknie, przy tym samym rozwiązanym identyfikatorze `DeepSeek-V4.1-Flash`:
`B_d21_base` na commicie `39ea820` i `B_d21` na commicie `329ef3b`, obie `dirty=false`, 80/80 ticków,
`reset_verified=true`. Odnoga bazowa ma 21 tur, 22 próby, jedną turę z wieloma próbami, **zero**
napraw schematu, jedno urwanie `E_TRUNCATED` (odzyskane w drugiej próbie), jedno odrzucenie
`E_CYPHER_LEAK` i jedno odrzucenie brakującego `/rationale` pochodzące z urwanej odpowiedzi;
normalizator przeniósł 2 wartości `rationale` z akcji na poziom decyzji (oraz 12 `dialogue` i 1
`action.rationale`). Odnoga po zmianie ma 22 tury, 22 próby, **zero** tur z wieloma próbami, **zero**
napraw schematu, zero urwań i zero błędów; klucz `hoisted_key_histogram.rationale` **nie występuje**
(0 wobec 2–3 w bazie, gdzie 2–3 to zmierzony szum między dwoma przebiegami tej samej konfiguracji
bazowej). To potwierdza mechanizm: model umieścił wymagane `rationale` wyłącznie na poziomie decyzji,
więc niejednoznaczność zniknęła. Ponieważ `ActionBase.rationale` jest polem wymaganym w każdym modelu
akcji (`actions.py:37`), brak tego pola w podpowiedzi oznacza, że co turę wypełnia je normalizator
D16 w kierunku decyzja→akcja (22/22 tury, 1 w bazie) — to nadal przeniesienie wartości obecnej w
payloadzie, nie jej wymyślanie, a payload bez `rationale` w obu miejscach jest nadal odrzucany
testem `test_missing_rationale_everywhere_is_still_rejected`. Zgodność klas napraw nie pogarsza się
(`schema_repairs` 0→0, `truncated` 1→0), ale różnica ±1 próby jest szumem, więc **nie** jest
twierdzeniem o poprawie napraw. Blok degeneracji **nie poprawia się** i jest raportowany: 14/14
różnych wypowiedzi i 0 dosłownych powtórzeń w obu odnogach, ale otwieracze 0,143 (baza 0,417),
ponowne użycie 6-gramów 17,03 % (baza 2,73 %), „słownik silnika” 0,357 (`tick` ×5; baza 0,0) i
MATTR-50 0,8506 (baza 0,9354). Artefakt: `benchmarks/results/external/ab-summary.json`
(`d21_prompt_contract`). Pomiar obejmuje jedno ziarno i jednego dostawcę; zero przeniesień
`rationale` to twierdzenie o mechanizmie, a nie o jakości prozy ani o wyniku „< 10 %”.
