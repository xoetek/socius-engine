## 5. Podsumowanie i wnioski

### 5.1. Zrealizowany zakres

W pracy zaprojektowano, zaimplementowano oraz zweryfikowano deterministyczną architekturę orkiestracji autonomicznych agentów opartą na grafowej bazie danych pełniącej rolę jednego źródła prawdy (`Single Source of Truth`, SSoT). Rozwiązanie dostarczono jako wielowarstwowy rdzeń typu *headless* w języku Python (`socius_engine`), udostępniający bibliotekę osadzania (`socius_engine.api`), interfejs wiersza poleceń (`socius`), zestaw testów zgodności dla integratorów (`socius_engine.testing`) oraz referencyjne adaptery środowiskowe.

Rdzeń obejmuje wersjonowaną warstwę trwałości w Neo4j 5 z egzekwowaniem poziomów widoczności wiedzy, mechanizm GraphRAG budujący deterministyczny kontekst w ramach limitu tokenów, wieloetapową walidację propozycji JSON z pętlą naprawy, atomową bramę transakcyjną z wersjonowaniem optymistycznym i skrzynką nadawczą, dwupoziomową warstwę wnioskowania (System 1 oraz asynchroniczny System 2 z rotacją po populacji), selektywną aktywację poznawczą, zegar dobowy, przemieszczanie po grafie tras oraz obsługę trybu uczestnika.

Zrealizowany zakres różni się w dwóch świadomie podjętych punktach od pierwotnego szkicu koncepcji: zamiast wbudowanego interfejsu graficznego dostarczono architekturę portów z adapterem referencyjnym i tekstową przeglądarką śladów, a zamiast trenowania adapterów LoRA zastosowano gotowy model instrukcyjny sterowany schematem i walidacją. Obie decyzje utrzymują punkt ciężkości pracy na spójności danych i zostały uzasadnione w rozdziałach 2 oraz 3.

### 5.2. Odpowiedzi na pytania badawcze

W oparciu o wyniki przedstawione w podrozdziale 4.7 można sformułować następujące odpowiedzi na postawione pytania badawcze:

- **RQ1 (efektywność kontekstu i kontrola wiedzy):** mechanizm GraphRAG z filtrowaniem widoczności w zapytaniu Cypher gwarantuje, że nieuprawnione fakty i prywatne wypowiedzi nie trafiają do bufora wejściowego modelu, co potwierdziły testy izolacji i brak naruszeń reguł `C01–C14`. W macierzy 30 przebiegów (`Tabela 4.5`, aktualne źródło `benchmarks/results/summary.csv`) średni koszt kontekstu dla rozbudowanego promptu `graphrag` wyniósł **1299,3** tokena przy 50 turach oraz **1452,3** tokena przy 200 turach — więcej niż uproszczony wariant wektorowy (1038,9 / 1024,4 tokena), lecz wyraźnie poniżej pełnego kontekstu (1983,6 / 2193,8 tokena) i ze znacznie wolniejszym narastaniem objętości w czasie. Z powodu braku sędziego LLM oraz zastępczego embeddera haszującego w wariancie wektorowym hipoteza o niższym odsetku fałszywych dopasowań nie została jednak rozstrzygnięta ilościowo.
- **RQ2 (odporność na zatrucie pamięci i spójność współbieżna):** rozdzielenie prawdy świata, subiektywnych przekonań (`KNOWS_ABOUT`) i niezweryfikowanych twierdzeń modelu oraz skierowanie wszystkich mutacji przez bramę transakcyjną skutecznie powstrzymują nieuprawnione zapisy. W pełnym zestawie testów (120 prób wyścigów współbieżnych z tabeli 4.6, 215 testów integracyjnych przeciwko Neo4j 5.26 oraz kontrola `C01–C14`) zanotowano **0** naruszeń niezmienników i **0** utrat aktualizacji. W próbach z rzeczywistym modelem API wszystkie niepoprawne propozycje (ok. 3,6–4,0 % tur zakończonych degradacją, m.in. błędy typów lub niespełnione warunki zadań) zostały zablokowane przed zapisem do grafu.
- **RQ3 (wykonalność skali):** selektywna aktywacja poznawcza, budżet aktywnych agentów oraz przetwarzanie wsadowe sprawiają, że koszt orkiestracji nie rośnie proporcjonalnie do wielkości populacji. W teście skali (`Tabela 4.4`) 100 przebiegów dla 1000 agentów z deterministyczną atrapą wnioskowania zakończyło się w **252,73 s** przy udziale **9,82 %** aktywnych agentów na turę i **0** degradacjach, a wyłączenie aktywacji w badaniach ablacyjnych niemal podwajało liczbę tur i czas wykonania (16,75 s → 29,94 s). W próbach 20-agentowych na rzeczywistym modelu API z limitem `cognitive_budget = 8` utrzymano niski odsetek degradacji (3,58–3,98 %) i wysoką aktywność celową (>93 % akcji innych niż `WAIT`).
- **RQ4 (latencja pojedynczej decyzji i zachowanie w profilu rzeczywistym):** dla profilu lokalnego (**WN_01**, **WN_02**) wymagania pozostają **niezweryfikowane** z powodu braku lokalnego serwera GPU w środowisku pomiarowym (`Tabela 4.3`). W dodatkowych próbach na modelu zdalnym przez API (`Tabela 4.7`) mediana TTFT wynosiła 2,1–3,2 s (p95 ok. 4,1–5,9 s), co potwierdza, że spełnienie progu poniżej 1,5 s wymaga lokalnego wykonania bez narzutu sieciowego.

### 5.3. Wkład pracy

Głównym wkładem pracy jest przeniesienie ciężaru odpowiedzialności za spójność pamięci długoterminowej z zawodnego modelu językowego na deterministyczną warstwę inżynierii danych. Przejawia się to w pięciu elementach:

1. **Model wiedzy oparty na rozróżnieniu prawdy, przekonań i twierdzeń**, wsparty egzekwowaniem widoczności (`PUBLIC`, `OWNER`, `GROUP`, `LOCATION`, `SECRET`, `PRIVATE`) w zapytaniach do grafu LPG.
2. **Kontrakt danych z normalizacją koperty i wieloetapową walidacją**, zatrzymujący błędne identyfikatory, nielegalne przejścia zadań oraz próby wstrzyknięć przed modyfikacją bazy.
3. **Model współbieżności dla grafu wieloagentowego** łączący barierę tury, blokadę jednopisarza sesji (`DriverLock`), dzierżawy, wersjonowanie optymistyczne *increment-then-verify* oraz transakcyjną skrzynkę nadawczą (*outbox*).
4. **Mechanizm selektywnej aktywacji, budżetu poznawczego i czynności rutynowych**, pozwalający skalować symulację na jednym hoście bez wywoływania LLM dla pasywnej części populacji.
5. **Architektura portów i adapterów o udokumentowanym API osadzania**, w której wymienność środowiska wykonawczego, dostawcy inferencji i warstwy prezentacji jest własnością bieżącego kodu, a nie obietnicą przyszłej rozbudowy.

### 5.4. Ograniczenia

Interpretując uzyskane rezultaty, należy uwzględnić cztery główne ograniczenia: brak pomiarów sprzętowych TTFT i VRAM na lokalnym GPU (WN_01/WN_02 niezweryfikowane), zastąpienie neuronowych osadzeń w wariancie wektorowym deterministycznym haszowaniem oraz brak oceny sędziego LLM dla trafności merytorycznej, uproszczony charakter światów testowych i brak ewaluacji z udziałem graczy, a także uwidocznione w badaniach API ograniczenia modelu bazowego bez dostrajania (m.in. pomijanie bardziej złożonych kanałów akcji takich jak `INTENT`).

### 5.5. Kierunki dalszych prac

Wskazane kierunki rozwoju wykorzystują istniejące punkty rozszerzeń systemu i nie wymagają przebudowy rdzenia:

- **lokalne pomiary GPU oraz porównanie silników inferencji:** pełna weryfikacja progów WN_01 i WN_02 na serwerach `llama.cpp` i `vLLM` z kwantyzacją 4-bitową oraz gramatyką GBNF;
- **nadzorowane dostrajanie adapterów LoRA (PEFT):** wykorzystanie zatwierdzonych śladów symulacji jako zbioru treningowego w celu dalszego obniżenia odsetka napraw i lepszego użycia złożonych akcji (np. `INTENT` oraz zmian relacji Systemu 2);
- **ocena jakościowa z udziałem ludzi i sędziego LLM:** zbadanie spójności fabularnej i trafności pamięci z użyciem pełnych modeli osadzeń wektorowych;
- **integracja z rzeczywistym silnikiem gry oraz rozproszenie obliczeń:** podłączenie zewnętrznych silników za pośrednictwem `BaseEnvironmentAdapter` oraz zbadanie partycjonowania większych światów na wiele węzłów obliczeniowych.

### 5.6. Zakończenie

Przeprowadzone prace pokazują, że spójna pamięć długoterminowa autonomicznych agentów jest przede wszystkim zagadnieniem inżynierii oprogramowania i zarządzania danymi, a dopiero w drugiej kolejności problemem doboru modelu językowego. Model generatywny może proponować działania i interpretować kontekst, jednak o trwałości, widoczności i spójności stanu świata musi rozstrzygać deterministyczny rdzeń zdolny do walidacji, atomowego zapisu oraz pełnego odtworzenia każdej zmiany. Zaprezentowana architektura realizuje ten cel w sposób modułowy, weryfikowalny i niezależny od dostawcy modeli.
