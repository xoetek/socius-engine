### 2.7. Współbieżność i spójność jako wymaganie

W środowisku wieloagentowym agenci działają w sposób ciągły, a ich decyzje w obrębie jednej tury mogą być przygotowywane równolegle. Ponieważ każda zatwierdzona akcja modyfikuje wspólny stan świata, architektura musi jednoznacznie rozstrzygać sytuacje, w których dwie operacje dotyczą tego samego fragmentu grafu. Problem ten nie ma charakteru wyłącznie teoretycznego: w symulacji dwóch agentów może jednocześnie próbować zająć to samo zadanie, podnieść ten sam przedmiot, zmienić lokalizację albo zaktualizować poziom zaufania na wspólnej krawędzi relacji. Bez zdefiniowanej semantyki współbieżności dochodzi do klasycznych anomalii: utraty aktualizacji (ang. *lost update*), podwójnego zapisu, niespójnego zapisu częściowego po awarii oraz rozbieżności między stanem bazy a środowiskiem zewnętrznym.

Analiza wymagań prowadzi do sformułowania czterech gwarancji, które muszą obowiązywać niezależnie od stopnia zrównoleglenia przetwarzania:

- **atomowość** — tura albo pozostawia kompletny, spójny zestaw zmian w bazie, albo nie wprowadza żadnej modyfikacji; częściowe zapisy są niedopuszczalne, ponieważ naruszają więzy integralności grafu;
- **izolacja** — równoległe operacje nie obserwują nawzajem swoich niezatwierdzonych zmian, a wykrycie konfliktu następuje przed zatwierdzeniem transakcji, nigdy po fakcie;
- **idempotencja** — ponowne dostarczenie tego samego zdarzenia wejściowego lub komendy wykonawczej nie powoduje drugiego zapisu ani powtórnego efektu w środowisku;
- **powtarzalność** — dla ustalonego stanu początkowego, kolejki zdarzeń i ziarna generatora liczb pseudolosowych kolejność operacji oraz ścieżka zapisu pozostają odtwarzalne, co jest warunkiem wiarygodnego audytu i testów regresyjnych.

Zestawienie scenariuszy konfliktów zidentyfikowanych na etapie analizy wraz z zagrożeniem oraz wymaganą gwarancją przedstawia tabela 2.3. Stanowią one podstawę decyzji projektowych z podrozdziału 3.5 i zestawu testów współbieżności opisanego w rozdziale 4.

Tabela 2.3. Scenariusze współbieżności i wymagane gwarancje

| Scenariusz | Ryzyko | Wymagana gwarancja |
|---|---|---|
| Dwóch agentów próbuje zająć ten sam zasób lub zadanie w jednej turze | podwójne przypisanie i rozjazd nagród lub własności | atomowe zajęcie z weryfikacją wersji; przegrany otrzymuje jawny kod konfliktu |
| Równoległa zmiana lokalizacji tego samego agenta | dwie aktywne krawędzie `LOCATED_IN` i niespójny stan świata | izolacja i atomowość; wygrywa pierwszy zatwierdzony zapis, obowiązuje niezmiennik jednej otwartej krawędzi |
| Równoległa aktualizacja zaufania w tej samej relacji | utrata jednej ze zmian (*lost update*) | aktualizacja przyrostowa wewnątrz transakcji zamiast bezwarunkowego nadpisania |
| Dwukrotne dostarczenie tego samego zdarzenia | zduplikowana tura i powtórzona akcja w środowisku | idempotencja po identyfikatorze zdarzenia i kluczu tury |
| Awaria procesu między zapisem w grafie a wysłaniem komendy | rozjazd stanu między bazą a środowiskiem wykonawczym | transakcyjna skrzynka nadawcza (*outbox*) i bezpieczne ponowienie wysyłki |
| Równoległe zapisy do różnych węzłów w odmiennej kolejności | zakleszczenie lub długotrwałe blokowanie transakcji | deterministyczny porządek blokad i ograniczony czas trwania transakcji |
| Ponowne uruchomienie po awarii w trakcie przetwarzania tury | częściowo zastosowane zmiany w grafie | odtwarzanie od ostatniej zatwierdzonej tury z wykorzystaniem dziennika decyzji |

Wniosek analityczny jest jednoznaczny: spójność nie może być przypadkowym efektem ubocznym implementacji, lecz elementem zaprojektowanym wprost w rdzeniu. Model językowy nie może rozstrzygać konfliktów, ponieważ działa niedeterministycznie i nie ma wglądu w bieżący stan transakcji. Wykrywanie i obsługa konfliktów muszą w całości należeć do warstwy deterministycznej.

### 2.8. Skala symulacji i budżet obliczeniowy

Wymagania wydajnościowe zależą bezpośrednio od przyjętej skali symulacji. Jako punkt odniesienia przyjęto świat liczący docelowo około 1000 agentów, z których każdy wykonuje przeciętnie od jednej do trzech akcji w przebiegu o długości 100 tur, przy średnim czasie wnioskowania pojedynczej decyzji równym około 1,5 sekundy. Naiwne wywołanie modelu językowego dla każdego agenta i każdej akcji prowadzi do czasu nieakceptowalnego w praktyce badawczej i produkcyjnej:

1000 agentów × 2 akcje × 100 przebiegów × 1,5 s = 300 000 s ≈ 83 godziny.

Prosta rachunkowość pokazuje, że architektura nie może zakładać wywoływania LLM w każdym kroku dla całej populacji. Z analizy wynikają trzy konsekwencje projektowe rozwinięte w rozdziale 3:

- **selektywna aktywacja poznawcza i limit aktywnych agentów na turę** — model jest uruchamiany wyłącznie dla agentów, dla których w danej turze pojawia się przesłanka decyzyjna (zdarzenie, rozmowa, presja potrzeb, zbliżający się termin zadania) i mieszczących się w budżecie poznawczym tury; pozostali agenci wykonują lekkie, deterministyczne czynności rutynowe o koszcie rzędu mikrosekund;
- **przetwarzanie wsadowe** — żądania wnioskowania dla aktywnych agentów są łączone w partie kierowane do serwera modelu, aby wykorzystać równoległe sloty przetwarzania i skrócić całkowity czas wykonania;
- **twarde budżety tury** — liczba wywołań modelu, objętość kontekstu oraz dopuszczalny czas wykonania tury są ograniczone z góry, a ich przekroczenie uruchamia kontrolowaną degradację zamiast blokowania lub przerwania symulacji.

Z powyższej analizy wynika wymaganie WN_06: system musi umożliwiać przeprowadzenie stu przebiegów dla populacji rzędu tysiąca agentów na jednym hoście przy zachowaniu integralności grafu. Nie oznacza to jednoczesnego „myślenia w czasie rzeczywistym” przez tysiąc modeli, lecz świadomie zaprojektowany kompromis, w którym wnioskowanie generatywne jest zasobem przydzielanym selektywnie.

Należy przy tym wyraźnie odróżniać dwa kryteria: opóźnienie pojedynczej odpowiedzi modelu (WN_01, mierzone jako TTFT p95) oraz przepustowość całej symulacji (WN_06, mierzoną czasem wykonania stu przebiegów). Spełnienie jednego z tych kryteriów nie gwarantuje spełnienia drugiego, dlatego w rozdziale 4 podlegają one osobnym pomiarom.

### 2.9. Podsumowanie rozdziału

W rozdziale doprecyzowano cel i granice pracy, zdefiniowano aktorów systemu (wraz z oddzieleniem rdzenia *headless* od adapterów oraz rozróżnieniem Systemu 1 i Systemu 2) i skatalogowano wymagania funkcjonalne (WF_01–WF_10) oraz niefunkcjonalne (WN_01–WN_07). Wykazano również, że spójność współbieżnych zapisów oraz wykonalność skali tysiąca agentów muszą wynikać z mechanizmów deterministycznych w rdzeniu orkiestracji, a nie z jakości samego modelu językowego.

Powiązanie poszczególnych wymagań z decyzjami architektonicznymi opisanymi w rozdziale 3 oraz metodami ich weryfikacji przedstawionymi w rozdziale 4 zebrano w tabeli 2.4.

Tabela 2.4. Macierz powiązań wymagań z projektem i weryfikacją

| Wymaganie | Decyzja projektowa (rozdział 3) | Weryfikacja (rozdział 4) |
|---|---|---|
| WF_01 | pojedyncza ścieżka zapisu, brama transakcyjna, brak generycznego API Cypher | testy integracyjne, próby wstrzyknięcia Cypher, testy wyścigów |
| WF_02 | konstruktor kontekstu z podgrafem ego-centrycznym i budżetem tokenów | testy kontraktowe promptu, pomiar kosztów kontekstu |
| WF_03 | normalizator koperty, walidacja JSON Schema i reguł domenowych, pętla naprawy | testy kontraktowe i jednostkowe, pomiar tur naprawianych i zdegradowanych |
| WF_04 | biblioteka parametryzowanych zapytań Cypher i migracje schematu | testy zapytań na bazie Neo4j, weryfikacja odczytów i zapisów |
| WF_05 | port `BaseEnvironmentAdapter`, publiczne API osadzania, REST/WebSocket i CLI | testy zgodności adapterów, testy API i trybu uczestnika |
| WF_06 | wersjonowane migracje DDL i deterministyczna inicjalizacja świata | testy idempotencji migracji i inicjalizacji |
| WF_08 | atrybut widoczności i filtrowanie w zapytaniu Cypher | testy izolacji wiedzy oraz kontrola reguł spójności |
| WF_09 | węzły zadań, deklaratywne warunki realizacji i automat stanów | testy przejść, ochrony własności i weryfikacji zamknięć |
| WF_10 | asynchroniczny narrator (System 2) z rotacją populacji i wspólną bramą zapisu | testy kadencji, limitów refleksji i braku blokowania tury |
| WN_01 | budżet kontekstu, dekodowanie gramatyczne, rozgrzewka dostawcy | próba opóźnień (ograniczenia lokalnego GPU i pomiary API) |
| WN_05 | rozdzielenie ról lokalnych i zdalnych przez konfigurację dostawcy | profile uruchomieniowe, testy atrap i wariant zdalny API |
| WN_06 | selektywna aktywacja, budżet poznawczy i przetwarzanie wsadowe | testy skali 50/200/1000 agentów × 100 przebiegów oraz testy wieloagentowe |
| WN_07 | deterministyczne ziarna, ślad decyzji z sumami kontrolnymi, dziennik audytu | testy odtwarzania przebiegu (*replay*) i powtarzalności |

Zebrane wymagania stanowią bezpośrednią specyfikację wejściową dla projektu architektury, modelu danych i mechanizmów współbieżności opisanych w rozdziale 3.
