## 3. Projekt systemu

### 3.1. Architektura systemu i zasady projektowe

Projektowana architektura składa się z czterech warstw o ściśle rozdzielonych odpowiedzialnościach: warstwy interfejsu i środowiska, deterministycznego rdzenia orkiestracji, warstwy wnioskowania oraz warstwy trwałości. Podział ten wynika bezpośrednio z analizy z rozdziału 2: model językowy jest zawodny i niedeterministyczny, dlatego nie może uczestniczyć w zarządzaniu stanem bazy, a środowisko zewnętrzne nie ma bezpośredniego dostępu do zapytań grafowych. Jedynym łącznikiem między probabilistyczną częścią systemu a jego pamięcią trwałą są jawny kontrakt danych oraz wieloetapowa walidacja.

Tabela 3.1. Warstwy architektury i kierunek przepływu danych

| Warstwa | Zawartość | Kierunek przepływu |
|---|---|---|
| 1. Interfejs i środowisko | adapter środowiska (`BaseEnvironmentAdapter`), API osadzania (`socius_engine.api`), transport REST/WebSocket, CLI | obserwacje i żądania wchodzą, zatwierdzone komendy i raporty wychodzą |
| 2. Rdzeń deterministyczny | silnik tury, planista aktywacji, zegar dobowy, koordynator partii, retriever GraphRAG, konstruktor kontekstu, walidatory, brama transakcyjna, wykonawca akcji | odczytuje podgraf z bazy, deleguje wnioskowanie przez port HTTP, zatwierdza atomowy zapis |
| 3. Wnioskowanie hybrydowe | System 1 (decyzje agentów na ścieżce krytycznej) oraz System 2 (narrator działający asynchronicznie) | generuje wyłącznie propozycje JSON, bez prawa zapisu |
| 4. Trwałość | baza grafowa LPG jako SSoT: węzły prawdy, przekonań, relacji, zadań, tras, zdarzeń oraz dziennik audytu | jedyny magazyn stanu, modyfikowany wyłącznie przez bramę warstwy 2 |

Architektura opiera się na pięciu zasadach projektowych, egzekwowanych zarówno przez strukturę zależności w kodzie, jak i testy automatyczne:

- **jeden zapisujący** — wyłącznie brama transakcyjna rdzenia wykonuje operacje mutujące w grafie; model językowy zwraca jedynie propozycję decyzji i nie ma dostępu do sterownika bazy ani do języka Cypher;
- **determinizm w miejscach krytycznych** — przy ustalonym stanie świata, zdarzeniach wejściowych i ziarnie losowania deterministyczne są: klasyfikacja aktywacji, kolejność przetwarzania agentów, skład partii, budowa kontekstu oraz rozstrzyganie konfliktów zapisu; treść decyzji pozostaje próbkowana przez model, a wierne bajtowo odtworzenie przebiegu zapewnia dziennik decyzji w trybie *replay*;
- **jawne rozdzielenie prawdy, przekonań i twierdzeń** — obiektywne fakty o świecie, subiektywne przekonania agentów oraz niezweryfikowane twierdzenia modelu są rozróżniane na poziomie etykiet i krawędzi grafu;
- **ograniczone zasoby** — rozmiar kontekstu, liczba aktywnych agentów w turze, rozmiar partii, czas trwania tury oraz liczba prób naprawy są ograniczone z góry;
- **I/O na brzegu systemu** — środowisko symulacyjne, klient sieciowy i warstwa wizualizacji są wymiennymi adapterami; rdzeń pozostaje biblioteką typu *headless*, niezależną od konkretnego silnika gry czy interfejsu graficznego.

Rdzeń nie zawiera wbudowanego silnika inferencji: nie ładuje wag modelu, nie zarządza pamięcią GPU i nie przetwarza bezpośrednio plików GGUF. Zewnętrzny dostawca (lokalny serwer `llama.cpp`, `vLLM`, `Ollama` albo usługa chmurowa zgodna z API OpenAI) stanowi element środowiska uruchomieniowego. Podmiana adaptera środowiska, dostawcy modelu lub sposobu osadzenia odbywa się poprzez konfigurację i zdefiniowane porty, bez modyfikacji logiki rdzenia. Zestawienie komponentów systemu przedstawiono w tabeli 3.2.

Tabela 3.2. Komponenty systemu i ich odpowiedzialność

| Komponent | Odpowiedzialność | Wymagania |
|---|---|---|
| Silnik tury (`TickEngine`) | realizacja automatu tury, kontrola budżetu czasu, zegar dobowy, zatwierdzanie tury | WF_01, WN_01, WN_07 |
| Kolejka zdarzeń | przyjmowanie obserwacji i wejść zewnętrznych, deduplikacja po kluczach idempotencji | WF_05, WN_07 |
| Planista aktywacji | klasyfikacja agentów (`ACTIVE`, `ROUTINE`, `ASLEEP`), limit budżetu poznawczego, wyznaczanie akcji rutynowych | WN_06 |
| Koordynator partii | grupowanie żądań w partie, mapowanie wyników po identyfikatorze, obsługa awarii częściowych | WN_01, WN_06 |
| Repozytorium grafu | parametryzowane odczyty i zapisy z rolami dostępu `socius_ro` / `socius_rw`, brak publicznego API zapytań | WF_01, WF_04 |
| Retriever GraphRAG | wycinanie ego-centrycznego podgrafu z filtrowaniem widoczności i budżetem elementów | WF_02, WF_04, WF_08 |
| Konstruktor kontekstu | deterministyczne renderowanie sekcji kontekstu (prawda, przekonania, zadania, pytania, dostępne akcje, zdarzenia) | WF_02, WN_04 |
| Klient inferencji | komunikacja HTTP ze zgodnym z OpenAI dostawcą lokalnym lub zdalnym, negocjacja formatu, limity czasu | WF_02, WN_01, WN_05 |
| Walidator składni i normalizator | parsowanie JSON, bezpieczne ujednolicanie koperty decyzji oraz weryfikacja względem JSON Schema | WF_03 |
| Walidator semantyczny i polityki | sprawdzanie istnienia encji w migawce, wykonalności akcji, własności zadań, tras i ochrony przed wyciekiem Cyphera | WF_01, WF_03, WF_09 |
| Brama transakcyjna | atomowa transakcja z wersjonowaniem optymistycznym, dzierżawami zapisu, dziennikiem audytu i skrzynką nadawczą | WF_01, WN_07 |
| Wykonawca akcji | tłumaczenie zatwierdzonych zmian stanu na komendy dla adaptera środowiska | WF_05 |
| Syntezator Systemu 2 | asynchroniczna refleksja narratora, rotacja po populacji, propozycje zmian relacji i zadań | WF_10 |
| Kontroler spójności | zestaw reguł audytujących integralność grafu po przebiegu lub w testach | WF_01, WN_03, WN_07 |
| API osadzania i adaptery | publiczne API sterowania sesją (`DriverLock`, tryb uczestnika), zestaw zgodności adapterów i adaptery referencyjne | WF_05 |

### 3.2. Stos technologiczny i uzasadnienie wyboru

Rdzeń systemu zaimplementowano w języku Python (wersja 3.11+) ze względu na dojrzały ekosystem bibliotek walidacji danych, asynchronicznej obsługi sieci, oficjalny sterownik bazy grafowej oraz łatwą integrację z narzędziami uczenia maszynowego. Warstwa API i kontraktów wykorzystuje framework FastAPI oraz bibliotekę Pydantic w wersji 2, co pozwala zdefiniować modele danych w jednym miejscu i generować z nich zarówno dokumentację OpenAPI, jak i schematy JSON przekazywane do warstwy inferencji.

Jako bazę danych wybrano Neo4j 5 Community uruchamianą w kontenerze Docker. O wyborze zadecydowały dojrzałość języka Cypher, natywny model LPG, transakcyjność ACID oraz obsługa indeksów i ograniczeń unikalności. Alternatywnie rozważano silnik Memgraph (o porównywalnym modelu i wysokiej przepustowości), ale mniejsza dojrzałość ekosystemu narzędziowego oraz drobne różnice dialektu DDL przesądziły o przyjęciu Neo4j jako celu podstawowego przy zachowaniu izolacji zapytań w warstwie repozytorium. Klasyczne bazy RDBMS odrzucono z powodu kosztów złączeń wielokrokowych, natomiast bazy wektorowe pozostawiono wyłącznie jako wariant odniesienia w badaniach porównawczych (tabela 3.3).

Tabela 3.3. Porównanie rozważanych modeli przechowywania wiedzy

| Kryterium | Neo4j (LPG) | Memgraph (LPG) | RDBMS (SQL) | Baza wektorowa |
|---|---|---|---|---|
| Reprezentacja relacji | krawędź kierunkowa jako obiekt pierwszej klasy z własnościami | jak w Neo4j | tabele pośredniczące i klucze obce | brak jawnej relacji strukturalnej |
| Zapytania o podgraf | natywne przejścia ścieżek w języku Cypher | natywne przejścia w Cypher | kaskadowe złączenia `JOIN` | przybliżone podobieństwo wektorowe |
| Integralność | ograniczenia schematu i transakcje ACID | ograniczenia i transakcje ACID | pełna, dojrzała | brak więzów referencyjnych |
| Determinizm odpowiedzi | wysoki, wyznaczony jednoznacznie zapytaniem | wysoki | wysoki | niski, zależny od progu podobieństwa |
| Dojrzałość ekosystemu | wysoka | średnia | bardzo wysoka | wysoka, lecz inny paradygmat |
| Rola w pracy | baza podstawowa | rozważana alternatywa | odrzucona | wyłącznie wariant odniesienia |

Warstwa wnioskowania pozostaje niezależna od dostawcy modelu (tabela 3.4). Wybór między lokalnym serwerem `llama.cpp` (format GGUF, kwantyzacja 4-bitowa, sterowanie gramatyką GBNF), wydajniejszym serwerem wsadowym `vLLM` a zewnętrznym dostawcą API jest parametrem konfiguracji wdrożenia. W wariantach z dostawcą zdalnym, który nie obsługuje trybu `json_schema`, klient automatycznie negocjuje tryb `json_object` z opisem kontraktu w prompcie, raportując ten fakt w metadanych przebiegu.

Tabela 3.4. Porównanie dostawców inferencji

| Kryterium | `llama.cpp` | `vLLM` | Dostawca zdalny (API) |
|---|---|---|---|
| Format wag | GGUF, kwantyzacja 4-bitowa | Safetensors, kwantyzacja serwerowa | zależny od operatora API |
| Sterowanie strukturą | gramatyka GBNF, JSON Schema | `guided_json`, tryb strukturalny | JSON Schema lub `json_object` |
| Przetwarzanie wsadowe | wiele równoległych slotów | ciągłe wsadowanie (*continuous batching*) | kolejkowane wywołania po stronie API |
| Powtarzalność wyjścia | wysoka przy stałym ziarnie i slotach | wysoka (zależna od jąder GPU) | ograniczona po stronie dostawcy |
| Praca bez sieci (offline) | pełna | pełna | brak |
| Rola w pracy | lokalny profil referencyjny | opcjonalny profil przepustowościowy | wariant wdrożeniowy i badawczy |

### 3.3. Model danych i ontologia grafu

Model danych oparto na etykietowanym grafie właściwości, w którym wszystkie encje dziedziczą po wspólnej nadetykiecie `:Entity` z unikalnym kluczem biznesowym `key` i identyfikatorem `id`. Najważniejszą decyzją projektową jest rozróżnienie **prawdy świata** (`truth='objective'`), **twierdzeń pochodzących z modelu** (`truth='claim'`) oraz **przekonań agenta** (krawędzie `KNOWS_ABOUT`). Propozycja wygenerowana przez model językowy nie staje się automatycznie obiektywnym faktem o świecie — może zostać zapisana najwyżej jako subiektywne przekonanie agenta albo wymagać weryfikacji przez reguły deterministyczne. Najważniejsze etykiety węzłów i typy relacji zestawiono w tabelach 3.5 oraz 3.6.

Tabela 3.5. Etykiety węzłów i ich znaczenie

| Etykieta | Reprezentuje | Najważniejsze własności |
|---|---|---|
| `Agent` | postać symulacji | klucz, nazwa, cechy charakteru, nastrój, energia, potrzeby (`social`, `purpose`), stan poznawczy, dane tranzytu, wersja |
| `Location` | miejsce w świecie | klucz, nazwa, rodzaj lokacji, współrzędne opcjonalne po stronie adaptera |
| `Item` | przedmiot ze świata gry/symulacji | klucz, nazwa, rodzaj, właściciel lub lokalizacja, wersja |
| `Fact` | pojedyncze twierdzenie o świecie | podmiot, predykat, obiekt, kategoria prawdy (`objective` / `claim` / `refuted`), ważność czasowa, źródło, widoczność |
| `Task` | zadanie przypisane lub dostępne w świecie | klucz, tytuł, status, priorytet, termin, warunki ukończenia, twórca, wersja |
| `Event` | zdarzenie historyczne lub bodziec | klucz, numer tury, rodzaj, opis, widoczność, lokalizacja |
| `Contradiction` | wykryta sprzeczność do rozstrzygnięcia | klucz, rodzaj, dowody, status |

Tabela 3.6. Najważniejsze typy relacji

| Relacja | Znaczenie | Własności |
|---|---|---|
| `LOCATED_IN` | przebywanie agenta lub przedmiotu w lokacji (z historią czasową) | `valid_from_tick`, `valid_to_tick`, `version` |
| `CONNECTS` | krawędź grafu dróg między lokacjami | `travel_ticks` (czas przejścia w turach) |
| `KNOWS` | relacja międzyludzka | zaufanie (`trust`), sympatia (`affinity`), ostatnia przyczyna zmiany, wersja |
| `KNOWS_ABOUT` | subiektywne przekonanie agenta o fakcie lub bycie | pewność, źródło, tura poznania |
| `PERCEIVED` | bezpośrednia obserwacja zdarzenia lub faktu | tura obserwacji, kontekst |
| `PARTICIPATED_IN` | udział lub bycie świadkiem zdarzenia | rola (`actor`, `target`, `witness`), tura |
| `ASSIGNED_TO` / `OWNS` | przypisanie zadania do agenta / własność przedmiotu | status, priorytet / czas nabycia |
| `REQUIRES` / `DEPENDS_ON` | warunki logiczne i zależności pomiędzy zadaniami a faktami | rodzaj warunku |

Widoczność wiedzy jest egzekwowana bezpośrednio w zapytaniu Cypher na podstawie własności `visibility` (tabela 3.7) oraz krawędzi obserwacji i przekonań. Agent ma dostęp wyłącznie do informacji jawnych (`PUBLIC`), przypisanych do niego (`OWNER`), współdzielonych w grupie (`GROUP`), dostępnych w lokacji jego aktualnego pobytu (`LOCATION`) oraz do zdarzeń, w których uczestniczył lub był ich świadkiem. Informacje z poziomem `SECRET` i prywatne dialogi innych postaci (`PRIVATE`) nie opuszczają warstwy bazy danych podczas budowania kontekstu.

Tabela 3.7. Poziomy widoczności wiedzy

| Poziom | Znaczenie | Przykład |
|---|---|---|
| `PUBLIC` | informacja jawna dla wszystkich agentów | topografia lokacji, ceny towarów, zdarzenia publiczne |
| `OWNER` | informacja dostępna wyłącznie dla właściciela | prywatne zobowiązania, własne refleksje |
| `GROUP` | informacja wspólna dla członków danej grupy | plan działania grupy |
| `LOCATION` | informacja dostępna wyłącznie dla obecnych w danej lokacji | rozmowa w karczmie, lokalne zdarzenie |
| `SECRET` | informacja ukryta przed kontekstem agenta | ukryta tożsamość lub spisek |
| `PRIVATE` | dialog kierowany wyłącznie między nadawcą a odbiorcą (bez świadków) | prywatna wiadomość uczestnika |

Każdy modyfikowalny węzeł i relacja przechowują numer wersji zwiększany przy zapisie, co stanowi podstawę kontroli optymistycznej. Fakty i przemieszczenia (`LOCATED_IN`) zachowują historię w układzie dopisywania bez nadpisywania przeszłości (poprzedni wpis otrzymuje znacznik `valid_to_tick`), dzięki czemu można odtworzyć stan wiedzy i położenia postaci w dowolnej turze.

### 3.4. Deterministyczny orkiestrator

Rdzeń orkiestracji steruje postępem symulacji poprzez skończony automat stanów pojedynczej tury (tabela 3.8). Każda tura jest wykonywana według ustalonej sekwencji etapów, a przejście kursora czasu następuje dopiero po osiągnięciu stanu końcowego przez wszystkie zakwalifikowane operacje.

Tabela 3.8. Automat stanów tury

| Stan | Wejście i działanie | Przejście |
|---|---|---|
| `OBSERVE` | przyjęcie zdarzeń z kolejki, zdarzeń zewnętrznych, domknięcie przylotów w podróży i aktualizacja potrzeb oraz zegara dobowego | `ACTIVATE` |
| `ACTIVATE` | punktacja sygnałów aktywacji (zdarzenie, bodziec mowy, termin zadania, zmiana nastroju, presja potrzeb, brak decyzji) oraz selekcja do budżetu poznawczego | `RETRIEVE` dla `ACTIVE`, `routine` dla odroczonych |
| `RETRIEVE` | pobranie ego-centrycznych podgrafów z filtrem widoczności oraz numerów wersji | `BATCH` |
| `BATCH` | deterministyczne sortowanie po `agent_id` i grupowanie żądań w partie (domyślnie do 16 żądań w partii) | `INFER` |
| `INFER` | wywołanie modelu Systemu 1 dla partii oraz opcjonalna faza Systemu 2 zgodnie z kadencją | `VALIDATE` |
| `VALIDATE` | normalizacja koperty, walidacja schematu, semantyki, polityki i warunków zadań | `INFER` (pętla naprawy) albo `COMMIT` |
| `COMMIT` | pojedyncza transakcja tury w bramie transakcyjnej (wersje, dzierżawy, audyt, *outbox*) | `DISPATCH` |
| `DISPATCH` | przekazanie komend przez *outbox* do adaptera środowiska i oznaczenie doręczenia | `OBSERVE` kolejnej tury |
| `FAILED` | nieodwracalny błąd po wyczerpaniu limitu powtórzeń lub budżetu | zatrzymanie z kodem błędu |

Planista aktywacji klasyfikuje agentów do trzech stanów poznawczych: `ACTIVE` (wymaga wnioskowania LLM), `ROUTINE` (realizuje deterministyczne zachowania rutynowe z zamkniętego zbioru: odpoczynek, utrzymanie bieżących zadań, przemieszczenie lub opieka nad otoczeniem) oraz `ASLEEP` (agent nieaktywny lub w trakcie wieloturowej podróży). Aby utrzymać koszt w ryzach dla większych populacji, zastosowano twardy budżet poznawczy (`cognitive_budget`, domyślnie **8** agentów aktywnych na turę w profilu wieloagentowym) z mechanizmem kolejkowania zapobiegającym zagłodzeniu postaci. Klasyfikacja jest czystą funkcją stanu świata, zdarzeń i ziarna.

Symulacja operuje dodatkowo na wspólnym zegarze dobowym (domyślnie `ticks_per_day = 20`, podzielonym na cztery równe fazy dnia), który synchronizuje planistę zadań dziennych, rytm zdarzeń tła oraz kadencję Systemu 2. Przekroczenie limitów tury (tabela 3.9) uruchamia kontrolowaną degradację: odroczenie najniżej punktowanych agentów do trybu rutynowego lub zapisanie bezpiecznej akcji oczekiwania (`WAIT`) z odnotowaniem przyczyny degradacji w raporcie tury.

Tabela 3.9. Budżety tury w profilu symulacji

| Parametr | Wartość domyślna | Cel |
|---|---|---|
| Limit aktywnych agentów poznawczych (`cognitive_budget`) | 8 na turę | ograniczenie liczby wywołań LLM i stabilizacja kosztów przy rosnącej populacji |
| Maksymalny rozmiar partii | 16 żądań | wykorzystanie równoległych slotów inferencji |
| Maksymalna liczba wywołań modelu | 160 na turę (górny bezpiecznik) | ochrona przed niekontrolowanym wzrostem kosztów |
| Budżet tokenów wejścia i wyjścia | 320 000 na turę | kontrola pamięci oraz przepustowości |
| Limit czasu wykonania tury | 30 s (konfigurowalny w profilu interaktywnym) | przewidywalność czasu kroku |
| Maksymalna liczba prób naprawy | 2 (1 w profilu interaktywnym) | kompromis między odzyskiwaniem błędów a latencją |

### 3.5. Współbieżność, izolacja i rozwiązywanie konfliktów

Spójność stanu przy równoległym przetwarzaniu zapewnia pięć uzupełniających się mechanizmów:

1. **Jednopisarz sesji (`DriverLock`):** w jednym czasie wyłącznie jeden proces kierowcy symulacji może otwierać zapisujące tury dla danej sesji, co chroni przed rozwidleniem historii przy podłączeniu wielu klientów odczytujących lub interfejsów frontendowych.
2. **Bariera tury:** tylko jedna tura ma prawo zatwierdzenia w danej chwili, a przesunięcie licznika czasu następuje po zamknięciu wszystkich jej zapisów.
3. **Kolejka na agenta i dzierżawy zapisu:** dla każdego agenta w turze dopuszczone jest najwyżej jedno aktywne przetwarzanie zabezpieczone krótkoterminową dzierżawą z identyfikatorem właściciela (innym dla tury Systemu 1, zadań Systemu 2, planisty dobowego i przylotów).
4. **Wersjonowanie optymistyczne (`increment-then-verify`):** odczyt pobiera bieżące numery wersji encji, a zapis w transakcji najpierw podnosi wersję i weryfikuje jej zgodność z oczekiwaną wartością, co eliminuje wyścig między odczytem a zapisem. Globalna wersja świata jest sprawdzana dokładnie dla pierwszego zapisu w turze, a dla kolejnych zapisów tej samej tury obowiązuje warunek niemalejącej wersji przy pełnej weryfikacji na poziomie pojedynczych węzłów.
5. **Transakcyjna skrzynka nadawcza (*outbox*):** zmiana grafu, wpis audytowy i rekord komendy wychodzącej są zapisywane w jednej transakcji bazy danych, dzięki czemu awaria między zatwierdzeniem a wysłaniem nie pozostawia rozbieżnego stanu.

Konflikty wykrywane przed zatwierdzeniem są rozstrzygane deterministycznie według polityk zestawionych w tabeli 3.10. W przypadku konfliktów klasy `REGENERATE` (np. zajęty przedmiot lub nieaktualna migawka) tura może zostać jednorazowo ponowiona wewnątrz kroku na świeżym zrzucie podgrafu z ustrukturyzowaną wskazówką błędu.

Tabela 3.10. Polityki rozwiązywania konfliktów

| Rodzaj konfliktu | Polityka rozstrzygnięcia | Wynik dla strony przegranej |
|---|---|---|
| Zmiana lokalizacji tego samego agenta | wygrywa pierwszy zatwierdzony zapis w turze; obowiązuje niezmiennik jednej otwartej krawędzi `LOCATED_IN` | błąd konfliktu wersji |
| Równoległa zmiana zaufania na krawędzi `KNOWS` | scalanie przyrostowe wewnątrz transakcji z ograniczeniem zakresu | ponowna próba lub błąd wersji |
| Zajęcie tego samego zadania lub przedmiotu | wygrywa pierwszy poprawny zapis zatwierdzony dla wersji węzła | jawna odmowa (`E_TASK_TAKEN` / `E_ITEM_TAKEN`) i próba naprawy |
| Podwójne zakończenie zadania | operacja idempotentna; drugie wywołanie nie zmienia stanu | brak błędu, wpis audytowy |
| Równoległe unieważnienie faktu | obie wersje pozostają w historii z przedziałami ważności | zachowanie pełnego śladu zmian |
| Powtórzone zdarzenie lub żądanie klienta | deduplikacja po identyfikatorze zdarzenia i `idempotency_key` | odrzucenie duplikatu z jawnym statusem |
| Awaria między zatwierdzeniem a wysyłką | powtórzenie wysyłki ze skrzynki nadawczej (*outbox*) | gwarancja co najmniej jednego doręczenia z deduplikacją |

Typowy wyścig dwóch agentów (np. kupca i najemnika odczytujących ten sam wycinek przy `graph_version = 17` i zgłaszających próbę zajęcia tego samego przedmiotu) kończy się zatwierdzeniem pierwszego zapisu i podniesieniem wersji węzła oraz grafu do `18`. Zapis drugiego agenta nie spełnia warunku `WHERE version = $expected`, zwraca konflikt `E_ITEM_TAKEN` i nie przerywa całej tury: przegrywający agent pobiera aktualną migawkę (w której przedmiot ma już właściciela) i może podjąć inną decyzję, a dziennik audytu rejestruje konflikt, politykę oraz numer próby.

### 3.6. Kontrakty danych i potok walidacji

Wymiana danych między rdzeniem a modelem opiera się na ścisłym kontrakcie decyzji (`AgentDecision`), generowanym z modeli Pydantic. Zawiera on wersję schematu, identyfikator tury i agenta, krótkie uzasadnienie wyboru (`rationale`), wariant akcji ze zbioru dyskryminowanego, opcjonalne propozycje pamięci oraz aktualizację zadania. Zbiór dostępnych akcji obejmuje m.in. ruch po grafie (`MOVE_TO`), wypowiedź (`SPEAK_TO`), interakcję z przedmiotem (`INTERACT_WITH` z czasownikami `TAKE`, `GIVE`, `OPEN`, `READ`, `USE`, `DROP`, `DESTROY`), przekazanie złota (`PAY_GOLD`), improwizację zdarzeniową (`IMPROVISE`), ustrukturyzowaną intencję mapowaną deterministycznie na akcję (`INTENT`), rozpoczęcie/zakończenie zadania (`BEGIN_TASK`, `COMPLETE_TASK`) oraz oczekiwanie (`WAIT`).

```json
{
  "schema_version": "1.0",
  "tick": 41,
  "agent_key": "agent_kael",
  "rationale": "Muszę uregulować zaległe zobowiązanie wobec Barrisa.",
  "action": {
    "type": "SPEAK_TO",
    "target_key": "agent_barris",
    "text": "Rozliczmy się z długu jeszcze dziś."
  },
  "memory_proposals": [
    {
      "kind": "BELIEF",
      "predicate": "KNOWS_ABOUT",
      "object_key": "agent_barris",
      "confidence": 0.72
    }
  ]
}
```

Przetwarzanie odpowiedzi przebiega w czterech krokach z poprzedzającą je **normalizacją koperty decyzji** (bezpiecznym przeniesieniem obecnych już w odpowiedzi pól takich jak `rationale`, ujednoliceniem znanych aliasów akcji i odrzuceniem nadmiarowych kluczy bez dopisywania wymyślonych treści):

1. **Walidacja składniowa i schematu:** parsowanie JSON oraz sprawdzenie zgodności typów i pól wymaganych z JSON Schema.
2. **Walidacja semantyczna:** weryfikacja istnienia wszystkich przywołanych identyfikatorów w autoryzowanej migawce agenta, wykonalności fizycznej (np. obecność celu w lokacji, osiągalność trasy `CONNECTS`, posiadanie przedmiotu), własności zadania oraz spełnienia deklaratywnych warunków ukończenia zadania.
3. **Walidacja polityki bezpieczeństwa:** blokada prób przemycenia zapytań Cypher, zakaz modyfikacji cudzych zadań, weryfikacja braku zablokowania płatności przez jawny brak zaufania oraz zakaz bezpośredniego ustanawiania prawdy świata (`TRUTH_FACT`) przez model.
4. **Kwalifikacja zapisu pamięci:** poprawne propozycje `BELIEF` trafiają do grafu wyłącznie jako subiektywne przekonania (`KNOWS_ABOUT`); niepoprawne pojedyncze propozycje przekonań (poza fatalnym `TRUTH_FACT`) są odrzucane z zachowaniem śladu diagnostycznego, bez konieczności degradacji całej tury.

W razie wykrycia błędu strukturalnego lub semantycznego uruchamiana jest ograniczona pętla naprawy: model otrzymuje zwięzły komunikat z kodem błędu (np. `E_REF_UNKNOWN_NODE`, `E_TASK_REQUIREMENT_UNMET`, `E_DISTRUST`) i wskazaniem pola wymagającego poprawy. Po wyczerpaniu limitu prób rdzeń podejmuje bezpieczną akcję oczekiwania (`WAIT`) i oznacza turę jako zdegradowaną z podaniem konkretnej przyczyny.

### 3.7. GraphRAG i warstwa klienta inferencji

Warstwa wnioskowania rozdziela zadania szybkie od refleksji długoterminowej w układzie dwupoziomowym (tabela 3.11):

- **System 1** działa w ścieżce krytycznej tury, wykorzystując w profilu lokalnym model 4-bitowy z dekodowaniem ograniczonym gramatyką przy domyślnym limicie kontekstu **1200 tokenów**.
- **System 2 (Narrator)** działa asynchronicznie zgodnie z kadencją (co określoną liczbę tur lub po przekroczeniu progu nowych faktów), z deterministyczną rotacją po całej populacji zlokalizowanych agentów, dzięki czemu refleksja nie skupia się wyłącznie na pierwszej postaci. Podsumowania refleksji mają jednolity limit długości (400 znaków z jawnym obcięciem), a propozycje narratora (refleksje, zmiany relacji `RELATIONSHIP_DELTA` lub nowe zadania) przechodzą tę samą walidację i bramę zapisu co decyzje Systemu 1.

Kontekst dla Systemu 1 jest budowany deterministycznie z podgrafu ego-centrycznego o głębokości do dwóch skoków. Dane są renderowane w ustalonej kolejności sekcji: tożsamość i stan wewnętrzny (`AGENT`, w tym cechy, nastrój, energia i potrzeby), zegar dobowy (`DZIEN`), wyjścia z lokacji wraz z czasem przejścia, relacje (`RELACJE`), fakty jawne (`PRAWDA`), przekonania (`PRZEKONANIA`), aktywne zadania z oceną warunków (`ZADANIA`), nierozstrzygnięte pytania skierowane do agenta (`PYTANIA`), lista dozwolonych afordancji w bieżącym stanie (`DOSTĘPNE`) oraz ostatnie obserwacje (`ZDARZENIA`). Przy przekroczeniu budżetu tokenów konstruktor przycina kontekst w ustalonej kolejności priorytetów (najpierw odległe zdarzenia i fakty drugiego skoku, zachowując rdzeń tożsamości, bieżące zadania oraz dostępne akcje).

Tabela 3.11. Budżety kontekstu i generacji w podziale na System 1 i System 2

| Parametr | System 1 (decyzje tury) | System 2 (narrator) |
|---|---|---|
| Maksymalny kontekst | 1200 tokenów | 3200 tokenów |
| Maksymalna długość odpowiedzi | 420 tokenów (z możliwością podniesienia przy uczeniu po `length`) | 900 tokenów |
| Temperatura | 0,0 (w badaniach powtarzalności) | 0,0 dla refleksji |
| Kadencja wywołań | w każdej turze dla agentów w stanie `ACTIVE` | okresowo na granicy tury (rotacja po agentach) |
| Wpływ na blokowanie tury | krytyczny w ramach budżetu tury | nieblokujący (lub kontrolowany na granicy tury) |
| Zalecany profil lokalny | model klasy ~7B w kwantyzacji 4-bitowej | model klasy 8B–14B w kwantyzacji 4-bitowej |
| Punkt końcowy (*endpoint*) | `LLM_BASE_URL` (domyślnie `:8080`) | `LLM_SYSTEM2_BASE_URL` (domyślnie `:8081`) |

### 3.8. Warianty wdrożenia i profile uruchomieniowe

System można wdrożyć w całości lokalnie (na jednym hoście lub serwerze brzegowym bez dostępu do sieci zewnętrznej) albo w wariancie hybrydowym i chmurowym. Minimalny zestaw uruchomieniowy obejmuje bazę Neo4j oraz co najmniej jeden punkt końcowy zgodny z OpenAI API. Aby rozdzielić uprawnienia na poziomie bazy danych, mechanizm inicjalizacji tworzy osobne role aplikacyjne o najniższych potrzebnych uprawnieniach: konto wyłącznie do odczytu (`socius_ro`) dla ścieżek odczytujących oraz konto zapisujące (`socius_rw`) dla bramy transakcyjnej, podczas gdy konto administracyjne (`neo4j`) jest zarezerwowane dla migracji i zadań utrzymaniowych.

Profile uruchomieniowe zestawione w tabeli 3.12 pozwalają przełączać lokalność i tryb pracy bez jakichkolwiek zmian w kodzie rdzenia.

Tabela 3.12. Profile uruchomieniowe systemu

| Profil | System 1 | System 2 | Ruch sieciowy wychodzący | Zastosowanie |
|---|---|---|---|---|
| `thesis-local` | lokalny, 4-bit | lokalny, 4-bit | zablokowany | pomiary lokalne, praca całkowicie offline |
| `integrator-hybrid` | lokalny, 4-bit | zdalny (API) | dozwolony | wdrożenia z lokalnymi decyzjami i silniejszym narratorem API |
| `integrator-cloud` | zdalny (API) | zdalny (API) | dozwolony | wdrożenia oparte w całości na usługach API |
| `test` | atrapa deterministyczna | atrapa deterministyczna | zablokowany | szybkie testy automatyczne i ciągła integracja |

### 3.9. Podsumowanie decyzji projektowych

Zaprojektowana architektura wiąże wszystkie wymagania z rozdziału 2 ze spójnym zestawem decyzji projektowych (tabela 3.13). Każda decyzja ogranicza powierzchnię błędów modelu probabilistycznego i wzmacnia kontrolę stanu po stronie deterministycznego rdzenia.

Tabela 3.13. Zestawienie głównych decyzji architektonicznych

| Decyzja | Rozważana alternatywa | Uzasadnienie wyboru | Powiązane wymaganie |
|---|---|---|---|
| Rdzeń typu *headless* (biblioteka, CLI, API) | aplikacja monolityczna z wbudowanym GUI | wyraźny rozdział odpowiedzialności, łatwe osadzanie i testowalność | WF_05 |
| Deterministyczny orkiestrator | orkiestrator sterowany promptem przez LLM | wyeliminowanie halucynacji na ścieżce walidacji i powtarzalność | WF_01, WN_07 |
| Graf właściwości (LPG) jako SSoT | baza relacyjna SQL lub wektorowa | relacje z własnościami jako obiekty pierwszej klasy, brak złączeń | WF_02, WF_04 |
| Rozdzielenie prawdy, przekonań i twierdzeń | wspólna tabela lub kolekcja faktów | izolacja błędnych treści wygenerowanych przez model | WF_01, WF_08 |
| Filtrowanie widoczności w zapytaniu Cypher | filtrowanie po stronie promptu | dane niedozwolone nigdy nie opuszczają warstwy trwałości | WF_08 |
| Dekodowanie gramatyczne + walidacja wieloetapowa | wyłącznie inżynieria promptów | gwarancja składni przy zachowaniu ścisłej kontroli semantyki | WF_03 |
| Podział na System 1 i System 2 | jeden model do wszystkich zadań | oddzielenie szybkich decyzji tury od okresowej refleksji | WN_01, WF_10 |
| Selektywna aktywacja, budżet poznawczy i partie | wywoływanie modelu dla każdego agenta co turę | wykonalność skali setek i tysiąca agentów na jednym hoście | WN_06 |
| Wersjonowanie optymistyczne, dzierżawy, *outbox*, `DriverLock` | długie blokady pesymistyczne | brak blokad wokół zapytań sieciowych LLM i odporność na awarie | WF_01, WN_07 |
| Rezygnacja z dostrajania LoRA w pierwszej wersji | własny potok SFT/QLoRA | cel badawczy spełniony przez kontrakt danych i walidację | — |
| Konfigurowalny dostawca lokalny lub API | sztywne powiązanie z jednym silnikiem | elastyczność wdrożenia przy niezmiennym kontrakcie | WN_05 |

Rozdział 4 przedstawia realizację powyższej architektury w języku Python oraz wyniki weryfikacji deterministycznej i eksperymentów przeprowadzonych z udziałem rzeczywistego modelu językowego.
