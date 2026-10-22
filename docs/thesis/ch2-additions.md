### 2.7. Współbieżność i spójność jako wymaganie

W środowisku wieloagentowym agenci działają w sposób ciągły, a ich decyzje są podejmowane równolegle. Ponieważ każda decyzja może zmienić wspólny stan świata, architektura musi rozstrzygnąć, co się dzieje, gdy dwie tury odnoszą się do tego samego fragmentu grafu. Problem nie jest teoretyczny: w symulacji wioski dwa agenty mogą w tej samej turze próbować zmienić lokalizację, przypisać sobie to samo zadanie albo zaktualizować zaufanie w tej samej relacji. Bez zdefiniowanej semantyki współbieżności powstają klasyczne anomalie: utrata aktualizacji, podwójny zapis, częściowy zapis po awarii oraz niespójne rozwidlenie stanu między bazą a środowiskiem.

Analiza wymagań prowadzi do wyróżnienia czterech gwarancji, które muszą być spełnione niezależnie od liczby równolegle przetwarzanych tur:

- **atomowość** — tura albo zostawia kompletny, spójny zestaw zmian, albo nie zostawia żadnej; częściowy zapis jest niedopuszczalny, ponieważ łamie więzy integralności grafu;
- **izolacja** — równoległe tury nie obserwują nawzajem swoich niezakończonych zmian, a konflikt jest wykrywany przed zatwierdzeniem, nie po nim;
- **idempotencja** — powtórne dostarczenie tego samego zdarzenia lub tej samej komendy nie tworzy drugiego zapisu ani drugiej akcji w środowisku;
- **powtarzalność** — dla ustalonego ziarna i ustalonej kolejności tur przebieg symulacji jest odtwarzalny, co jest warunkiem wiarygodnej weryfikacji i audytu.

Tabela 2.3 zestawia scenariusze konfliktów zidentyfikowane podczas analizy, ryzyko z nimi związane oraz gwarancję, która musi być zapewniona. Scenariusze te są podstawą testów współbieżności opisanych w rozdziale 4 i decyzji projektowych z podrozdziału 3.5.

Tabela 2.3. Scenariusze współbieżności i wymagane gwarancje
| Scenariusz | Ryzyko | Wymagana gwarancja |
|---|---|---|
| Dwaj agenci zmieniają lokalizację tego samego agenta w jednej turze | dwie otwarte krawędzie LOCATED_IN, niespójny stan świata | izolacja i atomowość; dokładnie jeden zapis zatwierdzony |
| Dwaj agenci przypisują sobie to samo zadanie | podwójne wykonanie zadania i rozjazd nagród | atomowe zajęcie zadania; przegrany otrzymuje jawny błąd |
| Równoległa aktualizacja zaufania w tej samej relacji | utrata jednej ze zmian (lost update) | aktualizacja przyrostowa wewnątrz transakcji, nie nadpisanie |
| To samo zdarzenie dostarczone dwukrotnie | podwójna tura i podwójna akcja w środowisku | idempotencja po identyfikatorze zdarzenia i kluczu tury |
| Awaria procesu między zapisem a wysłaniem akcji | baza i środowisko w różnych stanach | transakcyjna skrzynka nadawcza i powtórzenie wysyłki |
| Równoległe tury zapisujące różne węzły w różnej kolejności | zakleszczenie lub długi czas blokad | deterministyczny porządek blokad i ograniczony czas transakcji |
| Ponowne uruchomienie po awarii w trakcie tury | częściowo zastosowana tura | odtworzenie od ostatniej zatwierdzonej tury |

Wniosek analityczny jest jednoznaczny: spójność nie może być „efektem ubocznym” implementacji, lecz jawnie zaprojektowanym mechanizmem. W szczególności model językowy nie może uczestniczyć w rozstrzyganiu konfliktów, ponieważ jest niedeterministyczny i nie ma wglądu w stan transakcji. Rozstrzygnięcia muszą należeć do warstwy deterministycznej, a konflikt musi być wykrywalny i raportowalny.

### 2.8. Skala symulacji i budżet obliczeniowy

Wymagania wydajnościowe zależą od przyjętej skali. Dla symulacji wioski przyjęto docelowo około 1000 agentów, z których każdy wykonuje w jednym przebiegu od jednej do trzech akcji, przy czym pojedyncza decyzja oparta na modelu językowym zajmuje około 1,5 sekundy. Naiwne oszacowanie czasu stu przebiegów jest jednoznacznie negatywne:

1000 agentów × 2 akcje × 100 przebiegów × 1,5 s = 300 000 s ≈ 83 godziny.

Wynik ten pokazuje, że architektura nie może zakładać wywołania modelu dla każdej akcji każdego agenta w każdej turze. Analiza prowadzi do trzech wniosków projektowych, które w rozdziale 3 zostaną przełożone na mechanizmy:

- **selektywna aktywacja poznawcza** — model jest wywoływany wyłącznie dla agentów, dla których w danej turze występuje przesłanka decyzyjna (rozpoczęcie rozmowy, konflikt zadania, zdarzenie globalne, przekroczenie progu nastroju lub relacji). Pozostali agenci wykonują deterministyczne czynności rutynowe, których koszt jest rzędu mikrosekund;
- **przetwarzanie wsadowe** — decyzje wielu agentów są grupowane w jedną partię kierowaną do silnika inferencji, co pozwala wykorzystać równoległe sloty serwera modelu i skrócić czas ścienny przebiegu;
- **budżet na turę** — liczba wywołań modelu, liczba tokenów oraz czas ścienny tury są ograniczone z góry, a przekroczenie budżetu prowadzi do kontrolowanej degradacji, nie do zatrzymania symulacji.

Z analizy wynika zatem dodatkowe wymaganie niefunkcjonalne: system musi umożliwiać przeprowadzenie stu przebiegów dla około 1000 agentów w akceptowalnym czasie na jednym hoście, przy zachowaniu spójności grafu. Wymaganie to nie oznacza jednak „myślenia w czasie rzeczywistym” przez tysiąc agentów — jest to świadomie zawężony cel wydajnościowy, w którym większość zachowań jest deterministyczna, a wnioskowanie modelu jest zasobem używanym oszczędnie.

Jednocześnie należy rozdzielić dwa różne kryteria: opóźnienie pojedynczej decyzji (WN_01, mierzone jako percentyl p95 czasu do pierwszego tokenu) oraz przepustowość całego przebiegu (WN_06, mierzona czasem ściennym stu tur). Spełnienie pierwszego nie gwarantuje drugiego i odwrotnie, dlatego oba są weryfikowane osobnymi eksperymentami.

### 2.9. Podsumowanie rozdziału

Rozdział doprecyzował cel pracy i ramy projektowe, zidentyfikował aktorów systemu oraz sformułował wymagania funkcjonalne i niefunkcjonalne. Wymagania funkcjonalne obejmują deterministyczny zapis do grafu (WF_01), wstrzykiwanie kontekstu (WF_02), walidację schematu (WF_03), odpytywanie grafu (WF_04), interfejs integracyjny (WF_05), inicjalizację profilu (WF_06), a także — w wyniku przeprowadzonej analizy — widoczność wiedzy (WF_08), cykl życia zadań (WF_09) i asynchroniczną refleksję narratora (WF_10). Wymagania niefunkcjonalne uzupełniono o skalowalność (WN_06) i powtarzalność (WN_07).

Przeprowadzona analiza współbieżności wykazała, że spójność musi być realizowana przez deterministyczny mechanizm transakcyjny, a nie przez model językowy. Analiza skali wykazała z kolei, że architektura musi rozdzielać tanie zachowania rutynowe od kosztownego wnioskowania. Tabela 2.4 wiąże poszczególne wymagania z decyzjami projektowymi i sposobem weryfikacji, co porządkuje dalszą część pracy.

Tabela 2.4. Macierz powiązań wymagań z projektem i weryfikacją
| Wymaganie | Decyzja projektowa (rozdział 3) | Weryfikacja (rozdział 4) |
|---|---|---|
| WF_01 | pojedyncza ścieżka zapisu, brama transakcyjna, brak generycznego API zapytań | testy integracyjne, próba wstrzyknięcia kodu Cypher, testy wyścigów |
| WF_02 | konstruktor kontekstu z podgrafem ego-centrycznym | testy złotych promptów, pomiar tokenów |
| WF_03 | walidacja JSON Schema i pętla naprawy | testy kontraktowe, pomiar odsetka poprawnych struktur |
| WF_04 | biblioteka parametryzowanych zapytań Cypher | testy zapytań, analiza planów wykonania |
| WF_05 | interfejs REST i WebSocket | testy kontraktowe API, test wznowienia strumienia |
| WF_06 | migracje i inicjalizacja świata | test idempotencji inicjalizacji |
| WF_08 | model widoczności i filtrowanie zapytań | testy wycieku wiedzy na losowych podgrafach |
| WF_09 | węzły zadań i automat stanów | testy przejść i zajęcia zadania |
| WF_10 | asynchroniczny worker narratora | test kadencji i braku blokowania tury |
| WN_01 | budżet kontekstu, dekodowanie gramatyczne, rozgrzewka modelu | pomiar rozkładu TTFT |
| WN_06 | selektywna aktywacja i przetwarzanie wsadowe | pomiar czasu stu przebiegów dla 50, 200 i 1000 agentów |
| WN_07 | ziarna deterministyczne, ślad decyzji, dziennik audytowy | test odtworzenia przebiegu i zgodności sum kontrolnych |

Wymagania zebrane w tym rozdziale wyznaczają kierunek projektu. Rozdział 3 przedstawia architekturę, która je realizuje, wraz z uzasadnieniem wyboru technologii, modelem danych i mechanizmami współbieżności.
