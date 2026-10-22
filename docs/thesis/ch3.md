## 3. Projekt systemu

### 3.1. Architektura systemu i zasady projektowe

Projektowana architektura jest podzielona na cztery warstwy o wyraźnie rozdzielonych odpowiedzialnościach: warstwę interfejsu i środowiska, deterministyczny rdzeń orkiestracji, warstwę wnioskowania oraz warstwę trwałego składowania. Podział ten wynika wprost z analizy z rozdziału 2: model językowy jest zawodny i niedeterministyczny, dlatego nie może uczestniczyć w zarządzaniu stanem, a środowisko zewnętrzne nie może mieć bezpośredniego dostępu do bazy. Jedyne połączenie między probabilistyczną a deterministyczną częścią systemu prowadzi przez kontrakt danych i walidację.

Tabela 3.4. Warstwy architektury i kierunek przepływu

| Warstwa | Zawartość | Przepływ |
|---|---|---|
| 1. Interfejs i środowisko | adapter środowiska, transport REST/WebSocket | obserwacje wchodzą, komendy wychodzą |
| 2. Rdzeń deterministyczny | silnik tury, planista aktywacji, koordynator partii, retriever GraphRAG, konstruktor kontekstu, walidatory, brama transakcyjna, wykonawca akcji | czyta z grafu, wnioskuje przez port inferencji, zatwierdza jeden zapis |
| 3. Wnioskowanie hybrydowe | System 1 (decyzje, ścieżka krytyczna), System 2 (narrator, asynchronicznie) | wyłącznie propozycje JSON, bez zapisu |
| 4. Trwałość | graf LPG jako SSoT: prawda, przekonania, zadania, zdarzenia | jedyny cel zapisu, wyłącznie przez warstwę 2 |

Projekt opiera się na pięciu zasadach, które są konsekwentnie egzekwowane w kodzie i w testach:

- **jeden zapisujący** — wyłącznie brama transakcyjna rdzenia wykonuje operacje mutujące w grafie; model językowy formułuje wyłącznie propozycję, która nie ma dostępu do sterownika bazy;
- **determinizm w miejscach krytycznych** — kolejność agentów, kolejność zapisów, ziarna losowania i temperatura modelu są ustalone, dzięki czemu przebieg można odtworzyć;
- **jawna prawda i przekonanie** — fakty świata i przekonania agentów są rozróżnione na poziomie modelu danych, a nie tylko konwencji;
- **ograniczone zasoby** — kontekst, liczba wywołań modelu, rozmiar partii, czas tury i liczba prób są ograniczone z góry;
- **I/O na brzegu** — środowisko, interfejs użytkownika i transport są adapterami; rdzeń nie zna silnika gry ani formatu klienta.

Konsekwencją jest architektura typu headless: system jest biblioteką i narzędziem wiersza poleceń, a nie aplikacją z wbudowanym interfejsem graficznym. System nie zawiera również silnika inferencji: nie ładuje wag, nie zarządza pamięcią GPU i nie zna formatu GGUF. Warstwa modeli jest klientem zewnętrznego dostawcy zgodnego z interfejsem OpenAI — lokalnego (llama.cpp, vLLM, Ollama) albo chmurowego. Dostawca jest elementem środowiska wdrożenia, a nie częścią dostarczanego rdzenia. Integrator dostarcza adapter środowiska, który tłumaczy obserwacje i komendy między światem a rdzeniem. Rozszerzalność jest przy tym właściwością bieżącej architektury, a nie etapem prac: podmiana adaptera, dostawcy modelu czy warstwy interfejsu nie wymaga zmian w rdzeniu, ponieważ każdy z tych elementów jest osadzony za własnym portem. Tabela 3.1 zestawia komponenty systemu wraz z ich odpowiedzialnością i wymaganiami, które realizują.

Tabela 3.1. Komponenty systemu i ich odpowiedzialność
| Komponent | Odpowiedzialność | Wymagania |
|---|---|---|
| Silnik tury (TickEngine) | realizacja automatu tury, limity czasu, ziarna, zatwierdzanie tury | WF_01, WN_01, WN_07 |
| Kolejka zdarzeń | przyjmowanie obserwacji, deduplikacja, kolejność, klucze idempotencji | WF_05, WN_07 |
| Planista aktywacji | klasyfikacja agentów do stanów ACTIVE, ROUTINE, ASLEEP i budżet poznawczy | WN_06 |
| Koordynator partii | składanie partii decyzji, mapowanie wyników, obsługa częściowych awarii | WN_01, WN_06 |
| Repozytorium grafu | parametryzowane odczyty i zapisy, brak generycznego API zapytań | WF_01, WF_04 |
| Retriever GraphRAG | wycinanie ego-centrycznego podgrafu z filtrem widoczności i budżetem | WF_02, WF_04, WF_08 |
| Konstruktor kontekstu | renderowanie sekcji PRAWDA, PRZEKONANIE, ZADANIA, ZDARZENIA | WF_02, WN_04 |
| Klient inferencji | wywołania HTTP do modelu lokalnego lub zdalnego, partia, limity, ziarna | WF_02, WN_01, WN_02 |
| Walidator gramatyczny | parsowanie JSON i zgodność ze schematem | WF_03 |
| Walidator semantyczny | istnienie identyfikatorów, fizyczna możliwość akcji, własność zadania, dozwolone predykaty | WF_01, WF_03 |
| Brama transakcyjna | pojedyncza transakcja, wersjonowanie optymistyczne, dziennik audytowy, skrzynka nadawcza | WF_01, WN_07 |
| Egzekutor akcji | zamiana zatwierdzonej decyzji na komendę dla środowiska | WF_05 |
| Syntezator pamięci i zadań | asynchroniczna refleksja narratora i propozycje zadań | WF_10 |
| Kontroler spójności | zestaw reguł wykrywających naruszenia niezmienników | WF_01, WN_03, WN_07 |
| Adapter środowiska | jedyny punkt styku ze światem zewnętrznym | WF_05 |

### 3.2. Stos technologiczny i uzasadnienie wyboru

Rdzeń został zaprojektowany w języku Python w wersji 3.11 lub nowszej. Wybór wynika z trzech przesłanek: dostępności dojrzałych bibliotek do obsługi HTTP i walidacji danych, istnienia oficjalnego sterownika bazy grafowej oraz łatwości integracji z narzędziami uczenia maszynowego. Python jest również językiem, w którym rozwijane są silniki inferencji i biblioteki do obsługi formatu GGUF, co ułatwia integrację z lokalnymi dostawcami modeli.

Warstwa interfejsu wykorzystuje framework FastAPI oraz bibliotekę Pydantic w wersji 2. FastAPI zapewnia asynchroniczną obsługę żądań i automatyczne generowanie dokumentacji OpenAPI, a Pydantic pozwala zdefiniować kontrakty danych w jednym miejscu i wykorzystać je zarówno do walidacji wejścia, jak i do generowania schematu JSON przekazywanego modelowi.

Jako bazę danych wybrano Neo4j w wersji 5 w trybie Community, uruchamianą w kontenerze Docker. Wybór jest podyktowany dojrzałością języka Cypher, wsparciem dla modelu Labeled Property Graph, transakcyjnością ACID oraz dostępnością ograniczeń i indeksów. Alternatywą braną pod uwagę był Memgraph, oferujący wyższą przepustowość zapisów i zgodność z Cypherem, jednak mniejsza dojrzałość ekosystemu oraz różnice w dialekcie DDL przesądziły o wyborze Neo4j jako celu podstawowego. Warstwa dostępu do bazy została zaprojektowana tak, aby różnice dialektu były izolowane w jednym module, co umożliwia późniejszą podmianę silnika.

Tabela 3.2. Porównanie rozważanych modeli przechowywania wiedzy
| Kryterium | Neo4j (LPG) | Memgraph (LPG) | RDBMS | Baza wektorowa |
|---|---|---|---|---|
| Reprezentacja relacji | krawędź jako obiekt pierwszej klasy z własnościami | jak w Neo4j | tabele pośredniczące i klucze obce | brak jawnej relacji |
| Zapytania o podgraf | natywne przejścia Cypher | natywne przejścia Cypher | kaskadowe złączenia | podobieństwo wektorowe |
| Integralność | ograniczenia, transakcje ACID | ograniczenia, transakcje ACID | pełna, dojrzała | brak więzów referencyjnych |
| Determinizm odpowiedzi | wysoki, zależny od zapytania | wysoki | wysoki | niski, zależny od progu podobieństwa |
| Dojrzałość ekosystemu | wysoka | średnia | bardzo wysoka | wysoka, ale inny paradygmat |
| Role w pracy | baza podstawowa | alternatywa | odrzucona | tylko baseline badawczy |

Warstwa wnioskowania została zaprojektowana jako niezależna od dostawcy modelu. Wybór między modelem lokalnym a API należy do integratora i jest wyłącznie kwestią konfiguracji: oba warianty korzystają z tego samego kontraktu, a różnią się konsekwencjami w zakresie opóźnienia, determinizmu, prywatności i kosztu. W środowisku pomiarowym dostawcą jest serwer llama.cpp udostępniający interfejs zgodny z OpenAI, co pozwala uruchamiać modele w formacie GGUF w kwantyzacji 4-bitowej zarówno na procesorze, jak i na karcie graficznej. Alternatywnym dostawcą może być vLLM, oferujący ciągłe przetwarzanie wsadowe i ponowne wykorzystanie pamięci podręcznej prefiksu. Obaj dostawcy są ukryci za wspólnym interfejsem, dzięki czemu rdzeń nie zależy od konkretnego rozwiązania.

Tabela 3.3. Porównanie dostawców inferencji
| Kryterium | llama.cpp | vLLM | Dostawca zdalny |
|---|---|---|---|
| Format wag | GGUF, kwantyzacja 4-bitowa | Safetensors, kwantyzacja serwera | zależny od dostawcy |
| Sterowanie gramatyką | gramatyka GBNF, schemat JSON | guided_json, structured outputs | schemat JSON, jeśli udostępniony |
| Przetwarzanie wsadowe | wiele slotów, ograniczone | ciągłe wsadowanie | zależne od API |
| Determinizm | wysoki przy ustalonych slotach i ziarnie | wysoki, z zastrzeżeniem jąder GPU | ograniczony |
| Lokalność | pełna | pełna | brak |
| Rola w pracy | profil podstawowy | profil przepustowościowy | wariant wdrożenia |

### 3.3. Model danych i ontologia grafu

Model danych opiera się na grafie właściwości. Węzły reprezentują byty świata (agentów, lokacje, fakty, zadania, zdarzenia), a krawędzie — relacje o własnościach. Kluczową decyzją projektową jest rozdzielenie trzech kategorii wiedzy: prawdy świata, przekonań agenta oraz twierdzeń pochodzących z modelu. Dzięki temu informacja wygenerowana przez model nie staje się automatycznie faktem, a agent może mieć przekonanie sprzeczne z rzeczywistością, co jest naturalne w symulacji i pozwala wykrywać zatrucie pamięci.

Tabela 3.4. Etykiety węzłów i ich znaczenie
| Etykieta | Reprezentuje | Najważniejsze własności |
|---|---|---|
| Agent | postać symulacji | identyfikator, nazwa, profil, nastrój, energia, stan poznawczy, wersja |
| Location | miejsce w świecie | identyfikator, nazwa, typ, współrzędne |
| Fact | pojedyncze twierdzenie | podmiot, predykat, obiekt, prawdziwość, ważność, źródło, pewność |
| Task | zadanie agenta | identyfikator, treść, status, priorytet, termin, wersja |
| Event | zdarzenie w świecie | identyfikator, tura, typ, opis, lokalizacja |
| Contradiction | wykryta sprzeczność wymagająca rozstrzygnięcia | identyfikator, typ, dowody, status |

Tabela 3.5. Najważniejsze typy relacji
| Relacja | Znaczenie | Własności |
|---|---|---|
| LOCATED_IN | agent przebywa w lokacji | od tury, wersja |
| KNOWS | relacja międzyludzka | zaufanie, sympatia, od tury, ostatnia interakcja |
| KNOWS_ABOUT | przekonanie agenta o fakcie lub bycie | pewność, źródło, tura poznania |
| PERCEIVED | bezpośrednia obserwacja | tura, kontekst |
| ASSIGNED_TO | przypisanie zadania | status, priorytet |
| PARTICIPATED_IN | udział w zdarzeniu | rola, tura |
| OCCURRED_AT | lokalizacja zdarzenia | — |
| REQUIRES | warunek wykonania zadania | rodzaj warunku |

Widoczność wiedzy jest realizowana przez własność określającą zakres dostępu oraz przez krawędzie przekonań. Agent widzi wyłącznie fakty publiczne oraz te, do których prowadzi ścieżka przekonania lub obserwacji. Wartości widoczności przedstawia tabela 3.6. Filtrowanie odbywa się w zapytaniu Cypher, a nie w promptcie, co oznacza, że dane niedozwolone w ogóle nie opuszczają bazy.

Tabela 3.6. Poziomy widoczności wiedzy
| Wartość | Znaczenie | Przykład |
|---|---|---|
| PUBLIC | informacja jawna dla wszystkich | lokalizacja targu, ceny towarów |
| OWNER | informacja przypisana do konkretnego agenta | prywatne zobowiązania |
| GROUP | informacja wspólna dla grupy | plan gildii |
| LOCATION | informacja dostępna w danym miejscu | plotki krążące w karczmie |
| SECRET | informacja niedostępna w kontekście agenta | tożsamość ukrytego antagonisty |

Model przewiduje również wersjonowanie i znaczniki czasu. Każdy modyfikowalny węzeł i każda relacja mają numer wersji podnoszony przy zapisie, co jest podstawą weryfikacji optymistycznej. Fakty są append-only: nowa informacja nie nadpisuje starej, lecz unieważnia ją czasowo, dzięki czemu historia pozostaje odtwarzalna. Ograniczenia i indeksy są zdefiniowane w migracjach: zapewniają unikalność identyfikatorów, istnienie wymaganych własności oraz wydajne wyszukiwanie agentów wymagających aktywacji, zadań wymagających realizacji i zdarzeń z określonego przedziału tur.

Tabela 3.5. Ontologia grafu: typy węzłów i krawędzie

| Typ węzła | Rola | Najważniejsze właściwości |
|---|---|---|
| `Agent` | uczestnik symulacji | `status`, `cognitive_state`, `next_think_tick`, `mood`, `energy` |
| `Location` | miejsce | `kind`, `region`, `discovered` |
| `Fact` | asercja o świecie lub przekonanie | `truth` (`objective`/`claim`), `status`, `valid_from_tick`, `visibility`, `confidence` |
| `Task` | jednostka pracy | `status`, `priority`, `assignee_key`, `due_tick` |
| `Event` | niezmienny log | `kind`, `tick`, `summary`, `dispatch_state` |
| `Item` | przedmiot | `kind`, `value`, `portable` |

| Krawędź | Znaczenie |
|---|---|
| `LOCATED_IN` | agent w lokacji (dokładnie jedna otwarta) |
| `KNOWS` / `KNOWS_ABOUT` | relacja międzyludzka / przekonanie agenta o fakcie |
| `PERCEIVED` | bezpośrednia obserwacja (proveniencja wiedzy) |
| `ASSIGNED_TO` | przypisanie zadania |
| `PARTICIPATED_IN` / `OCCURRED_AT` / `PRODUCED` | udział w zdarzeniu, miejsce zdarzenia, pochodzenie faktu |
| `` `MA_DŁUG` `` | projekcja aktywnego faktu długu |

### 3.4. Deterministyczny orkiestrator i cykl tury

Tura jest podstawową jednostką czasu symulacji i jednocześnie jednostką spójności. Jej przebieg jest zdefiniowany jako automat o następujących stanach: obserwacja, aktywacja, odczyt, wnioskowanie, walidacja, zatwierdzenie i dyspozycja. Nowością względem klasycznego potoku RAG jest wydzielenie etapu aktywacji, który decyduje, którzy agenci w ogóle wymagają wnioskowania, oraz etapu partii, który grupuje decyzje w jedno wywołanie dostawcy.

Tabela 3.6. Automat stanów tury

| Stan | Wejście | Przejście |
|---|---|---|
| `OBSERVE` | zdarzenia z kolejki | `ACTIVATE` |
| `ACTIVATE` | sygnały aktywacji (zdarzenie, termin zadania, nastrój, bliskość, cisza) | `RETRIEVE` dla agentów ACTIVE |
| `RETRIEVE` | wycinek ego grafu i budżet tokenów | `BATCH` |
| `BATCH` | żądania posortowane po `agent_id`, partie po 16 | `INFER` |
| `INFER` | kontekst + schemat JSON | `VALIDATE` |
| `VALIDATE` | wynik walidacji składniowej i semantycznej | `INFER` (naprawa, maks. 2) albo `COMMIT` |
| `COMMIT` | jedna transakcja na turę z bramą wersji i dzierżawy | `DISPATCH` |
| `DISPATCH` | komendy przez outbox | `OBSERVE` następnej tury |
| `FAILED` | błąd nieodwracalny | zatrzymanie po progu powtórzeń |

Planista aktywacji klasyfikuje każdego agenta do jednego z trzech stanów. Stan ACTIVE oznacza, że w turze występuje przesłanka decyzyjna i agent wymaga wnioskowania. Stan ROUTINE oznacza, że agent realizuje znany plan i wystarcza deterministyczna maszyna stanów. Stan ASLEEP oznacza brak zadania i brak bodźca; taka tura jest zwijana do oczekiwania. Klasyfikacja jest funkcją czystą stanu świata, zdarzeń i ziarna, dzięki czemu ten sam przebieg daje ten sam zbiór agentów aktywnych.

Budżet tury jest ustalany przed rozpoczęciem wnioskowania i obejmuje liczbę wywołań, liczbę tokenów oraz czas ścienny. Przekroczenie budżetu wywołuje kontrolowaną degradację: najpierw deferowanie najniżej ocenionych agentów, następnie obniżenie ich stanu do ROUTINE, a w ostateczności akcję oczekiwania z oznaczeniem tury jako zdegradowanej. Żaden z tych kroków nie modyfikuje grafu w sposób częściowy.

Tabela 3.7. Budżety tury w profilu symulacji wioski
| Parametr | Wartość | Cel |
|---|---|---|
| Maksymalna liczba wywołań modelu | 160 na turę | ograniczenie kosztu i czasu |
| Budżet tokenów wejścia i wyjścia | 320 000 na turę | kontrola pamięci i przepustowości |
| Czas ścienny tury | 30 s | przewidywalność przebiegu |
| Termin partii | 8 s | ograniczenie ogona opóźnień |
| Maksymalna liczba prób naprawy | 2 | kompromis między jakością a latencją |
| Domyślny rozmiar partii | 16 | wykorzystanie równoległych slotów |

### 3.5. Współbieżność, izolacja i rozwiązywanie konfliktów

Spójność jest realizowana przez cztery mechanizmy działające jednocześnie. Pierwszym jest bariera tury: tylko jedna tura jest w danej chwili dopuszczona do zatwierdzenia, a wszystkie jej akcje muszą osiągnąć stan końcowy przed przesunięciem kursora czasu. Drugim jest kolejka na agenta o długości jeden, która serializuje tury tego samego agenta, nie blokując równoległych wywołań modelu dla różnych agentów. Trzecim jest dzierżawa zapisu: agent przejmuje krótkoterminową dzierżawę z terminem ważności, co chroni przed podwójnym przetwarzaniem w środowisku wieloprocesowym. Czwartym jest wersjonowanie optymistyczne: odczyt zwraca numer wersji, a zapis jest warunkowany jego zgodnością. Wersja globalna jest sprawdzana dokładnie dla pierwszej tury w danej turze symulacji; kolejne tury tego samego kroku dzielą ten sam zrzut, więc wystarcza warunek niezmniejszania się wersji, a poprawność zapewnia wersjonowanie poszczególnych węzłów. W implementacji warunek ten jest realizowany jako inkrementacja wersji i weryfikacja wartości oczekiwanej w tej samej transakcji, co eliminuje wyścig między odczytem a zapisem.

Konflikt jest wykrywany przed zatwierdzeniem i rozstrzygany według jawnej polityki zależnej od rodzaju zmiany, co przedstawia tabela 3.8. Polityki są deterministyczne i niezależne od modelu językowego, dzięki czemu wynik konfliktu jest przewidywalny i testowalny.

Tabela 3.8. Polityki rozwiązywania konfliktów
| Rodzaj konfliktu | Polityka | Wynik przegranego |
|---|---|---|
| Zmiana lokalizacji tego samego agenta | wygrywa zapis zatwierdzony jako pierwszy w turze; obowiązuje niezmiennik jednej otwartej krawędzi | błąd konfliktu wersji |
| Równoległa zmiana zaufania | scalanie przyrostowe wewnątrz transakcji | ponowna próba lub błąd wersji |
| Zajęcie tego samego zadania | wygrywa pierwsze poprawne zajęcie | błąd zajętego zadania |
| Podwójne zakończenie zadania | operacja idempotentna, drugie zakończenie bez zmian | brak błędu, wpis audytowy |
| Równoległe unieważnienie faktu | oba twierdzenia pozostają w historii, wygrywa nowszy okres ważności | zachowanie historii |
| Powtórzone zdarzenie | deduplikacja po identyfikatorze i kluczu tury | odrzucenie duplikatu |
| Awaria między zatwierdzeniem a wysyłką | powtórzenie wysyłki ze skrzynki nadawczej | co najmniej jedno doręczenie z deduplikacją |

Zapis odbywa się w jednej transakcji, która obejmuje sprawdzenie wersji i dzierżawy, operacje mutujące, wpis audytowy oraz rekord skrzynki nadawczej. Dzięki temu zatwierdzona tura zawsze ma odpowiadający jej rekord wysyłki, a awaria w dowolnym momencie prowadzi do stanu, który można bezpiecznie odtworzyć. Porządek blokad jest ustalany deterministycznie na podstawie identyfikatorów encji, co eliminuje zakleszczenia.

Wyścig dwóch agentów opisano jako ciąg kroków zamiast diagramu sekwencji. Kupiec i najemnik
odczytują ten sam wycinek przy tej samej wersji grafu (`graph_version = 17`) i obaj proponują
zajęcie tego samego przedmiotu. Commit pierwszego z nich przechodzi, ponieważ warunek wersji
węzła (`WHERE version = $expected`) jest spełniony; transakcja podnosi wersję węzła i globalną
wersję grafu do 18 oraz zapisuje rekord outbox w tej samej transakcji. Commit drugiego agenta nie
odnajduje już oczekiwanej wersji, więc kończy się konfliktem `E_ITEM_TAKEN` i **nie** przerywa
tury: agent odczytuje wycinek ponownie (wersja 18, przedmiot ma już właściciela), otrzymuje
strukturalną wskazówkę naprawy i podejmuje inną decyzję. Tura zostaje zamknięta dopiero, gdy oba
przypadki są w stanie końcowym, a rekord audytu odnotowuje konflikt, politykę i numer próby.

### 3.6. Kontrakty danych i potok walidacji

Kontraktem wymiany między rdzeniem a modelem jest ustrukturyzowany obiekt decyzji. Zawiera on wersję schematu, identyfikator decyzji i tury, identyfikator agenta, identyfikator kontekstu, akcję, uzasadnienie, propozycje pamięci oraz opcjonalną aktualizację zadania. Akcja jest typem dyskryminowanym i może oznaczać ruch, wypowiedź, interakcję, rozpoczęcie zadania, zakończenie zadania albo oczekiwanie. Schemat jest generowany z modeli Pydantic, a jego skrót jest porównywany z gramatyką przekazywaną dostawcy, co zapobiega rozjazdowi między dokumentacją a rzeczywistym kontraktem.

```
{
  "schema_version": "1.0",
  "tick": 41,
  "agent_key": "agent_kael",
  "action": {"type": "SPEAK_TO", "target_key": "agent_barris",
             "text": "Rozliczmy się z długu jeszcze dziś."},
  "task": {"key": "task_debt", "status": "IN_PROGRESS"},
  "memory_proposals": [
    {"kind": "BELIEF", "predicate": "MA_DLUG", "object_key": "agent_barris",
     "confidence": 0.72}
  ]
}
```

Walidacja przebiega w czterech krokach. Pierwszy krok to parsowanie i zgodność ze schematem. Drugi to walidacja semantyczna: sprawdzane jest istnienie wskazanych identyfikatorów w odczytanym podgrafie, fizyczna możliwość akcji, przynależność zadania do agenta oraz to, czy predykat należy do dozwolonego zbioru. Trzeci krok to walidacja polityki: model nie może zgłosić zapytania w języku Cypher, nie może modyfikować cudzego zadania i nie może ustanowić prawdy świata. Czwarty krok to decyzja o zapisie: propozycja pamięci trafia do grafu jako przekonanie, a nie jako fakt świata.

W przypadku błędu uruchamiana jest pętla naprawy. Model otrzymuje zwięzły raport z numerem błędu i informacją, które pole wymaga poprawy, po czym generuje decyzję ponownie. Liczba prób jest ograniczona do dwóch, po czym następuje deterministyczna akcja oczekiwania i oznaczenie tury jako zdegradowanej. Taki mechanizm jest korzystniejszy niż akceptacja błędnej decyzji, ponieważ chroni graf przed niespójnością.

### 3.7. GraphRAG i warstwa klienta inferencji

Warstwa wnioskowania jest dwupoziomowa. Poziom pierwszy, nazwany Systemem 1, obsługuje bieżące decyzje agentów w krytycznej ścieżce tury. Wykorzystuje model w kwantyzacji 4-bitowej, ograniczony gramatyką, i otrzymuje kontekst o budżecie około 1200 tokenów. Poziom drugi, nazwany Systemem 2, pełni rolę narratora: działa asynchronicznie, analizuje szerszy wycinek grafu, syntezuje refleksje, proponuje zadania i może wprowadzać zdarzenia globalne. System 2 nigdy nie blokuje tury i nie zapisuje bezpośrednio — jego propozycje przechodzą tę samą walidację i bramę transakcyjną.

Kontekst dla Systemu 1 jest budowany deterministycznie z podgrafu ego-centrycznego o głębokości dwóch skoków. Renderowanie dzieli dane na sekcje: tożsamość i stan agenta, relacje z innymi, fakty prawdziwe, przekonania, aktywne zadania oraz ostatnie zdarzenia. Sekcje prawdy i przekonań są jawnie rozróżnione, a każdy element ma znacznik pochodzenia. Kolejność elementów jest ustalona, a przy przekroczeniu budżetu stosowana jest deterministyczna kolejność obcinania: najpierw zdarzenia odległe, następnie fakty drugiego skoku, na końcu relacje.

Ograniczenie generacji odbywa się na poziomie dekodowania i zależy od możliwości dostawcy. Jeżeli dostawca obsługuje dekodowanie ograniczone gramatyką, otrzymuje gramatykę wyprowadzoną ze schematu JSON, co gwarantuje poprawność składniową odpowiedzi niezależnie od jakości modelu. W przeciwnym razie składnia jest wymuszana wyłącznie przez walidację i pętlę naprawy, a odsetek poprawnych struktur jest raportowany dla danego dostawcy. Gramatyka nie gwarantuje poprawności semantycznej, dlatego walidacja opisana w podrozdziale 3.6 pozostaje konieczna niezależnie od trybu.

Tabela 3.9. Budżety kontekstu i generacji
| Element | System 1 | System 2 |
|---|---|---|
| Maksymalny kontekst | 1200 tokenów | 3200 tokenów |
| Maksymalna odpowiedź | 420 tokenów | 900 tokenów |
| Temperatura | 0,0 | 0,0 dla refleksji |
| Kadencja | każda tura dla agentów ACTIVE | koniec dnia symulacji lub 50 nowych faktów |
| Wpływ na turę | krytyczny | brak, wynik stosowany na granicy tury |
| Model | 7B w kwantyzacji 4-bitowej | 8B lub 14B w kwantyzacji 4-bitowej |
| Endpoint | `LLM_BASE_URL` (`:8080`) | `LLM_SYSTEM2_BASE_URL` (`:8081`, osobny proces) |

### 3.8. Warianty wdrożenia i profile uruchomieniowe

System można wdrożyć na jednym hoście — lokalnie lub na serwerze brzegowym — albo w modelu hybrydowym, w którym część lub wszystkie wywołania modeli realizuje dostawca API. Minimalny zestaw systemu obejmuje bazę grafową oraz adres dostawcy modeli; w profilu referencyjnym dostawcą jest lokalny serwer inferencji uruchamiany w osobnym kontenerze, który jest elementem środowiska pomiarowego, a nie częścią rdzenia. Role Systemu 1 i Systemu 2 mają **osobne endpointy** (domyślnie `:8080` i `:8081`), ponieważ jeden proces serwera inferencji obsługuje jeden model; konfiguracja, plik compose i dokumentacja używają tych samych dwóch adresów. Interfejs API i opcjonalna przeglądarka śladów są uruchamiane tylko wtedy, gdy są potrzebne. Konfiguracja w pełni lokalna spełnia wymóg trybu offline z WN_05 i jest używana jako profil referencyjny w pomiarach, ponieważ eliminuje wpływ sieci zewnętrznej.

Profil referencyjny, nazwany thesis-local, korzysta wyłącznie z modeli lokalnych i ma zablokowany ruch wychodzący. Profil integrator-hybrid dopuszcza zdalny model narratora przy lokalnym modelu decyzyjnym, a profil integrator-cloud oba modele zdalne. Wszystkie trzy profile są poprawnymi wdrożeniami tego samego rdzenia; profil lokalny jest punktem odniesienia w pomiarach, a warianty z API nie są w nich używane, ponieważ wprowadzają zależność od sieci, dostawcy i wersji modelu. Tabela 3.10 zestawia parametry profili.

Tabela 3.10. Profile uruchomieniowe
| Profil | System 1 | System 2 | Ruch wychodzący | Zastosowanie |
|---|---|---|---|---|
| thesis-local | lokalny, 4-bit | lokalny, 4-bit | zablokowany | pomiary, weryfikacja, tryb offline |
| integrator-hybrid | lokalny, 4-bit | zdalny | dozwolony | wdrożenia z silnym narratorem przez API |
| integrator-cloud | zdalny | zdalny | dozwolony | wdrożenia w pełni oparte na API |
| test | atrapa modelu | atrapa modelu | zablokowany | testy ciągłej integracji |

### 3.9. Podsumowanie decyzji projektowych

Projekt realizuje wymagania z rozdziału 2 przez zestaw powiązanych decyzji. Tabela 3.11 zbiera je w formie skróconej, wskazując alternatywę braną pod uwagę i uzasadnienie wyboru. Zestawienie pełni rolę dokumentacji decyzji architektonicznych i ułatwia ocenę, dlaczego poszczególne elementy zostały rozwiązane właśnie w ten sposób.

Tabela 3.11. Zestawienie decyzji projektowych
| Decyzja | Alternatywa | Uzasadnienie | Wymaganie |
|---|---|---|---|
| rdzeń bez interfejsu graficznego | aplikacja monolityczna | rozdział odpowiedzialności i testowalność | WF_05 |
| deterministyczny orkiestrator | orkiestrator oparty na modelu | brak zaufania do walidacji generowanej przez model | WF_01 |
| graf właściwości jako źródło prawdy | baza relacyjna lub wektorowa | relacje jako obiekty pierwszej klasy, brak złączeń | WF_02, WF_04 |
| prawda i przekonanie jako odrębne kategorie | jeden typ faktu | ograniczanie skutków halucynacji | WF_01, WF_08 |
| filtrowanie widoczności w zapytaniu | filtrowanie w promptcie | dane niedozwolone nie opuszczają bazy | WF_08 |
| dekodowanie ograniczone gramatyką | wyłącznie inżynieria promptów | gwarancja składni niezależna od modelu | WF_03 |
| podział na System 1 i System 2 | jeden model do wszystkich zadań | rozdzielenie latencji od głębokiego wnioskowania | WN_01, WF_10 |
| selektywna aktywacja i partie | wywołanie modelu dla każdego agenta | wykonalność skali tysiąca agentów | WN_06 |
| wersjonowanie optymistyczne i dzierżawy | blokady pesymistyczne | brak długich transakcji wokół wywołania modelu | WF_01, WN_07 |
| brak dostrajania w wersji pierwszej | trening adapterów LoRA | zakres pracy i brak potrzeby dla osiągnięcia celu | — |
| lokalny lub API | wyłącznie jeden dostawca | elastyczność wdrożenia przy jednym kontrakcie danych | WN_05 |

Projekt jest spójny z analizą: każda decyzja odpowiada zidentyfikowanemu wymaganiu lub ograniczeniu, a mechanizmy współbieżności i widoczności zostały zaprojektowane jako elementy architektury, a nie jako opcjonalne usprawnienia. Rozdział 4 opisuje realizację tych decyzji w kodzie oraz sposób ich weryfikacji.
