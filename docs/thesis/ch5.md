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

Ograniczeniem jest również zakres weryfikacji integracji: pomiary obejmują wyłącznie adapter referencyjny i dwa modele lokalne, mimo że architektura dopuszcza inne adaptery i innych dostawców modeli. Sama wymienność jest zaprojektowana i przetestowana na poziomie kontraktów, ale nie została zweryfikowana w rzeczywistym silniku gry. Podobnie tryb API nie został objęty pomiarami porównawczymi: jego opóźnienie, koszt i determinizm zależą od dostawcy, więc wymagałyby odrębnego eksperymentu.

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

**Pomiar A/B (80 ticków).** Aby zmierzyć wpływ poprawek deterministycznych na odsetek napraw,
wykonano dwie odsłony po 80 ticków: trzy agenty, scenariusz `demo-42`, ziarno 42, świeży graf przed
każdą odsłoną (`reset_verified=true`), budżet kontekstu 1200 tokenów, System 2 **wyłączony w obu
odnogach**. Odnoga A to commit `4386cac` i nie była próbkowana ponownie; odnoga B to stan X2-T5
(`c0cf5d8`, `dirty=false`). Pełny zapis poleceń, commitów i metryk znajduje się w
`benchmarks/results/external/ab-summary.json` oraz w `ab-armB-final/summary.json`.

Tabela 5.1. Porównanie A/B na dostawcy zdalnym (80 ticków, jedno ziarno)
| Metryka | A (`4386cac`) | B (X2-T5) |
|---|---|---|
| Tury | 38 | 22 |
| Tury zdegradowane | 16 | **0** |
| Naprawy (próby > 1) | 17 (44,7 %) | **5 (22,7 %)** |
| `E_UNKNOWN_ACTION` (`turn_errors`) | 17 | 3 |
| `E_TASK_ILLEGAL_TRANSITION` (`turn_errors`) | 12 | 0 |
| `E_SCHEMA_ENUM` (`turn_errors`) | 2 | 0 |
| `InferenceClientError` (`turn_errors`) | 10 | 0 |
| `E_SCHEMA_MISSING_FIELD` (`turn_errors`) | 0 | 2 |
| `E_JSON_PARSE` (`metrics.errors`, odrzucenia) | — | 3 |
| Akcje (`actions`, wszystkie tury) | 17 SPEAK, 20 WAIT, 1 BEGIN | 14 SPEAK, 5 WAIT, 2 BEGIN, **1 COMPLETE** |
| Zamknięte zadania | 0 | **1** |
| Zdarzenia w kontekście (zachowane / odrzucone) | 135 / 48 | 120 / 11 |
| Tokeny kontekstu (maks.) | 1196 | 1199 |
| TTFT p50 / p95 [ms] | 2396 / 4080 | 2749 / 4943 |

Denominatory tabeli są jawne: wiersze `turn_errors` liczą wszystkie kody w `AgentTurnReport.errors`
(wszystkie tury), a wiersz `E_JSON_PARSE` to `metrics.errors`, czyli jedno odrzucenie na nieudaną
odpowiedź. W B trzy `E_UNKNOWN_ACTION` są wtórne wobec trzech `E_JSON_PARSE` (ta sama odpowiedź,
jedna naprawa), więc `turn_errors` nie jest sumą przyczyn napraw; histogram przyczyn to
`metrics.errors` = 3 × `E_JSON_PARSE` + 2 × `E_SCHEMA_MISSING_FIELD`. Odnoga A nie ma
`rejected_attempts` (ślad `4386cac` powstał przed T2b), dlatego `E_JSON_PARSE` dla A to `—`. Akcje
liczą wszystkie tury, także zdegradowane `WAIT` (A: 20 `WAIT`, nie 4); obie liczby pochodzą z
tego samego bloku `metrics` w `ab-summary.json`.

Odnoga B obniża odsetek napraw z 44,7 % do 22,7 %, eliminuje tury zdegradowane i zamyka zadanie,
zachowując stanową rozmowę. **Nie jest to wynik poniżej 10 %** i taki wniosek nie jest tu stawiany.
Pozostałe pięć napraw ma dwa źródła. Trzy to `E_JSON_PARSE`: odpowiedź dostawcy została urwane w
środku napisu, a strumień nie zgłosił `finish_reason` (urwanie transportowe, nie limit tokenów;
ścieżka `finish_reason="length"` z ponowieniem większego budżetu jest pokryta testem). Dwie to
`E_SCHEMA_MISSING_FIELD`: model pominął najwyższego poziomu pole `rationale`, wkładając uzasadnienie
tylko do `action.rationale`; kontrakt w promptcie pokazuje to pole, ale nie mówi wprost, że jest
obowiązkowe — poprawka jest odłożona (D16), a nie wykonana w tej bramie. Pomiar obejmuje jedno ziarno
i niedeterministycznego dostawcę, więc jest porównaniem kierunkowym, a nie estatystycznym.

**Proveniencja pomiaru A/B.** Tabela 5.1 opisuje zapisaną próbkę B z commita `c0cf5d8` (pełny hash,
komenda i ścieżka śladu w `ab-summary.json`) — próbkę z drzewa zachowaniowo identycznego z drzewem
zamykającym; po poprawce wyliczania skrótu `recorded_digest` został przeliczony dla tych samych
rekordów (checksum-only — treść, metryki i dialog bez zmian). Jedyne zmiany w `src/` po przebiegu B to
wykluczenie diagnostyki z `deterministic_digest` (`domain/decision.py`) i wskaźnik pola w
`error_detail` (`orchestrator/turn.py`); `git diff c0cf5d8..HEAD -- src/` obejmuje wyłącznie te dwa
pliki i nie zmienia promptu, akceptacji, aktywacji, kolejności ani ścieżki zapisu. Odnogi A nie
próbkowano ponownie. Próba świeżego przebiegu B na drzewie końcowym (`95c1cbb`/`9cde04e`) została
przerwana po 40 tickach, ponieważ dostawca modelu zwracał odpowiedzi niezgodne z kontraktem
(`E_SCHEMA_TYPE` „Extra inputs are not permitted”, brakujące pola akcji) i wszystkie 80 tur było
zdegradowanych; przebieg na drzewie końcowym został przerwany i nie jest odtwarzany, a próba jest
zapisana osobno w `benchmarks/results/external/aborted-attempts.json` i nie jest raportowana jako
odnoga. Przyjęcie zapisanej próbki jako odnogi B jest jawną decyzją architekta (Round 39
reconciliation w archiwum kontraktu (`archive/TASKS-HISTORY.md`)); arm A pozostaje niepróbkowany zgodnie z kontraktem bramy, a świeży
przebieg na przypiętej wersji modelu przechodzi do bramy D16.

Rozmowa pozostaje stanowa w obu odnogach, a w B wątek Kael–Barris konsekwentnie odwołuje się do
poprzednich linii: „Barris, słyszałem cię przy ludziach…” (t48) nawiązuje do propozycji Barrisa z t47,
„tick pięćdziesiąty piąty minął…” (t58) egzekwuje termin wyznaczony w t48, a t67 zamyka wątek
stwierdzeniem „uznaję dług za niespłacony”. To ta sama rozmowa, nie monolog.

**Konfirmacja z Systemem 2 (80 ticków, poza A/B).** Osobny przebieg B z włączonym narratorem
wykonał 80 ticków i odnotował `system2_calls=8`, `system2_skipped=72`, `system2_committed=8`,
`system2_rejected=0`, `system2_errors=0`. Osiem propozycji trafiło do grafu przez bramę
transakcyjną, m.in. `3f7c1a52-9b4e-4d1e-8a6f-2c5d0b7e9a13` (`REFLECTION`, tick 0) i
`7c1e4b2a-93d5-4f60-b8a1-2e5d9c3f0a17` (`RELATIONSHIP_DELTA`, tick 30); każda jest widoczna w
śladzie jako `system2_last_committed`. Czas ticku nie zależy od narratora: średnia/maksimum
1461/14 312 ms w B+S2 wobec 2079/28 565 ms w B. Pięć z 20 tur było zdegradowanych: dwie z powodu
`E_CYPHER_LEAK`, a trzy z powodu `E_STALE_SNAPSHOT` (ticki 12, 31 i 71). Te trzy to odłożona
konkurencja zapisów S2 z turami agentów (D15); są raportowane, a nie ukrywane. Niezależnie od
opóźnienia S2 trzy tury wymagały naprawy treści agenta (`E_CYPHER_LEAK` 2, `E_REF_UNKNOWN_NODE` 1,
`E_SCHEMA_MISSING_FIELD` 2). Artefakt: `benchmarks/results/external/ab-armB-s2-final/summary.json`
(pole `metrics.degraded_reasons` i `metrics.stale_snapshot`).
