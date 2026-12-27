## 2. Analiza systemu i określenie wymagań

Skuteczna implementacja architektury wieloagentowej opartej na jednym źródle prawdy wymaga jednoznacznego określenia ram projektu, aktorów oraz mierzalnych ograniczeń jakościowych. W niniejszym rozdziale zdefiniowano cel pracy, zidentyfikowano wymagania funkcjonalne i niefunkcjonalne, opisano przepływ danych i modele UML, a także przeanalizowano wymagania wynikające ze współbieżności oraz docelowej skali symulacji.

### 2.1. Przedmiot badań, cel główny oraz ramy projektowe

Celem pracy jest zaprojektowanie, implementacja oraz weryfikacja deterministycznej architektury orkiestracji autonomicznych agentów, wykorzystującej grafową bazę danych (ang. *Labeled Property Graph*, LPG) jako centralne, spójne źródło prawdy (ang. *Single Source of Truth*, SSoT) oraz wielkie modele językowe jako zewnętrzne komponenty wnioskowania.

Rdzeń systemu zaprojektowano jako bibliotekę i narzędzie wiersza poleceń typu *headless*, bez wbudowanego interfejsu graficznego; środowisko symulacyjne i ewentualna warstwa wizualizacji komunikują się z nim poprzez zdefiniowane porty i adaptery. Zakres prac inżynierskich obejmuje:

- **zaprojektowanie rygorystycznego potoku przetwarzania danych** — przekształcanie ustrukturyzowanych propozycji zwracanych przez LLM w zwalidowane encje i relacje zapisywane atomowo w bazie grafowej;
- **mechanizm wstrzykiwania kontekstu (GraphRAG)** — pobieranie przed każdym wnioskowaniem ego-centrycznego podgrafu wiedzy agenta z egzekwowaniem reguł widoczności oraz budżetu tokenów;
- **sterowanie formatem wyjścia bez dostrajania wag** — wykorzystanie gotowych modeli instrukcyjnych (w profilu lokalnym w kwantyzacji 4-bitowej) w połączeniu ze schematem JSON Schema, dekodowaniem ograniczonym gramatyką oraz deterministyczną walidacją i pętlą naprawy;
- **referencyjny adapter środowiska oraz narzędzia weryfikacyjne** — implementację powtarzalnego środowiska testowego, generatora światów o większej skali oraz tekstowej przeglądarki śladów przebiegu, zamiast dedykowanego graficznego środowiska testowego.

### 2.2. Identyfikacja interesariuszy i aktorów systemowych

Ze względu na oddzielenie logiki orkiestracji od konkretnego silnika gry lub symulacji zdefiniowano następujących aktorów i role systemowe:

- **Środowisko wykonawcze (Adapter środowiska):** system zewnętrzny symulujący świat fizyczny lub logiczny; przekazuje obserwacje o zdarzeniach do rdzenia oraz odbiera zatwierdzone komendy akcji do wykonania.
- **Baza grafowa (SSoT):** autorytatywny magazyn wiedzy (Neo4j w modelu LPG), przechowujący topologię świata, fakty, przekonania, zadania, relacje oraz dziennik audytu i wersje encji.
- **Moduł wnioskujący System 1 (LLM API):** zewnętrzny dostawca modelu językowego (lokalny serwer inferencji lub zdalne API) używany w ścieżce krytycznej tury do podejmowania bieżących decyzji agentów; nie jest częścią kodu rdzenia.
- **Narrator — System 2 (LLM API):** asynchroniczny aktor wnioskujący działający poza blokującą ścieżką pojedynczego agenta; na szerszym wycinku grafu formułuje refleksje, propozycje zmian relacji oraz zadania, które podlegają tej samej walidacji i bramie zapisu co decyzje Systemu 1.
- **Rdzeń orkiestracji:** deterministyczny kod pośredniczący (niebędący modelem LLM), który zarządza zegarem tur, aktywacją agentów, budową kontekstu, walidacją propozycji, rozwiązywaniem konfliktów oraz atomowym zapisem do grafu.
- **Inżynier danych / Administrator:** użytkownik techniczny uruchamiający migracje, inicjalizujący świat symulacji, konfigurujący profile dostawców, monitorujący wersje promptów i schematów oraz analizujący ślady i wyniki kontroli spójności.

### 2.3. Analiza wymagań funkcjonalnych

Wymagania funkcjonalne (WF) określają operacje, jakie system musi realizować w celu zapewnienia spójności pamięci długoterminowej i poprawnej współpracy ze środowiskiem zewnętrznym. Zestawiono je w tabeli 2.1 wraz z priorytetami według klasyfikacji MoSCoW.

Tabela 2.1. Specyfikacja wymagań funkcjonalnych

| Identyfikator | Moduł systemowy | Opis wymagania | Priorytet (MoSCoW) |
|---|---|---|---|
| WF_01 | Baza grafowa i rdzeń | System musi uniemożliwiać bezpośrednią modyfikację bazy przez LLM; każdy zapis musi przechodzić przez deterministyczną bramę transakcyjną i parametryzowane szablony zapytań. | Must Have |
| WF_02 | Orkiestracja | System musi pobierać wyekstrahowany kontekst grafowy dla agenta i wstrzykiwać go do okna wejściowego modelu w ramach zadanego budżetu tokenów (GraphRAG). | Must Have |
| WF_03 | Orkiestracja | System musi weryfikować poprawność składniową i semantyczną odpowiedzi modelu względem kontraktu danych (JSON Schema oraz reguł domenowych) i umożliwiać ograniczoną pętlę naprawy. | Must Have |
| WF_04 | Baza grafowa | System musi udostępniać dedykowaną bibliotekę parametryzowanych zapytań w języku Cypher do odczytu ego-centrycznego podgrafu wiedzy oraz aktualizacji stanu. | Must Have |
| WF_05 | Integracja i API | System musi udostępniać interfejs programistyczny (biblioteka Python, REST/WebSocket oraz adapter środowiska) przyjmujący obserwacje ze świata i zwracający zatwierdzone akcje. | Should Have |
| WF_06 | Baza grafowa | System musi umożliwiać deterministyczną inicjalizację i migrację schematu świata (agentów, lokacji, faktów, relacji i zadań) na podstawie konfiguracji startowej. | Must Have |
| WF_07 | Moduł wnioskujący | System miał wspierać nakładanie macierzy adaptacyjnych (LoRA) na wagi modelu w celu sterowania generacją. | Poza zakresem implementacji (kierunek przyszły) |
| WF_08 | Baza grafowa i orkiestracja | System musi ograniczać kontekst agenta wyłącznie do wiedzy, do której ma on prawo w danej turze, na podstawie topologii grafu, lokacji i poziomu widoczności. | Must Have |
| WF_09 | Baza grafowa i orkiestracja | System musi prowadzić cykl życia zadań agenta (przypisanie, rozpoczęcie, spełnienie warunków, zakończenie) i blokować nielegalne przejścia oraz tworzenie zadań poza wyznaczoną ścieżką. | Must Have |
| WF_10 | Moduł wnioskujący | System musi umożliwiać asynchroniczną refleksję narratora (System 2), której wynik jest traktowany jako propozycja zapisu podlegająca pełnej walidacji. | Could Have |

### 2.4. Analiza wymagań niefunkcjonalnych

Wymagania niefunkcjonalne (WN) wyznaczają ograniczenia wydajnościowe, pamięciowe, wdrożeniowe i niezawodnościowe architektury (tabela 2.2). W przypadku opóźnienia pojedynczej decyzji (WN_01) przyjęto próg docelowy dla profilu lokalnego, mierzony jako 95. percentyl czasu do pierwszego tokenu (TTFT), przy czym brak dostępu do lokalnego serwera GPU w środowisku pomiarowym został uczciwie uwzględniony w weryfikacji (podrozdział 4.7.4).

Tabela 2.2. Specyfikacja wymagań niefunkcjonalnych

| Identyfikator | Kategoria | Opis wymagania |
|---|---|---|
| WN_01 | Wydajność / Latencja | W profilu lokalnym wskaźnik Time-To-First-Token (TTFT p95) dla zapytań Systemu 1 nie powinien przekraczać 1500 ms przy ustalonym budżecie kontekstu i rozmiarze partii. |
| WN_02 | Użycie zasobów (VRAM) | System nie może wymagać obecności lokalnej karty GPU (musi działać z dostawcą API), a w wariancie lokalnym musi wspierać modele w kwantyzacji 4-bitowej mieszczące się w budżecie VRAM pojedynczego hosta. |
| WN_03 | Niezawodność odzyskiwania | Kontekst budowany z deterministycznych ścieżek grafowych musi ograniczać rozmycie i fałszywe dopasowania względem wyszukiwania wektorowego przy zachowaniu porównywalnego budżetu tokenów. |
| WN_04 | Kontrola okna kontekstowego | Konstruktor kontekstu musi przycinać wejście w ustalonej kolejności priorytetów do sztywnego limitu tokenów, przeciwdziałając efektowi *Lost in the Middle*. |
| WN_05 | Elastyczność wdrożenia | Ten sam rdzeń musi działać zarówno w trybie całkowicie lokalnym (bez dostępu do sieci zewnętrznej), jak i w trybie hybrydowym lub chmurowym przez zmianę konfiguracji, bez modyfikacji kodu. |
| WN_06 | Skalowalność | System musi umożliwiać przeprowadzenie stu przebiegów symulacji dla około 1000 agentów w akceptowalnym czasie na jednym hoście dzięki selektywnej aktywacji poznawczej i przetwarzaniu wsadowemu. |
| WN_07 | Powtarzalność i audytowalność | Przebieg tury musi być odtwarzalny na podstawie zapisanego ziarna i dziennika decyzji, a każda mutacja stanu musi być utrwalona w dzienniku audytowym z identyfikacją źródła. |

### 2.5. Architektura przepływu danych

Przetwarzanie informacji w pojedynczym kroku symulacji (turze) przebiega według ściśle rozdzielonych faz, które izolują model probabilistyczny od bezpośredniego dostępu do pamięci trwałej:

1. **Pozyskanie zdarzeń (Observe):** adapter środowiska dostarcza zdarzenia bieżącej tury (np. upływ czasu, komunikaty, zdarzenia losowe lub działania użytkownika), a kolejka zdarzeń porządkuje je i usuwa duplikaty.
2. **Selekcja i odczyt z grafu (Activate & Retrieve):** planista aktywacji wyznacza agentów wymagających wnioskowania w danej turze; dla każdego z nich wykonywana jest parametryzowana kwerenda odczytująca ego-centryczny podgraf wiedzy z uwzględnieniem reguł widoczności.
3. **Budowa kontekstu i wnioskowanie (Context & Infer):** konstruktor kontekstu serializuje podgraf do sekcji o ograniczonym budżecie tokenów i przekazuje go do zewnętrznego dostawcy modelu (w profilu lokalnym: model 4-bitowy z dekodowaniem ograniczonym gramatyką), otrzymując ustrukturyzowaną propozycję decyzji JSON.
4. **Walidacja i atomowy zapis (Validate & Commit):** walidator sprawdza strukturę, istnienie encji i reguły domenowe (z ograniczoną pętlą naprawy); zaakceptowana decyzja trafia do bramy transakcyjnej, która w jednej transakcji sprawdza wersje encji, zapisuje zmiany, dopisuje wpis audytowy i tworzy rekord w skrzynce nadawczej (*outbox*).
5. **Dyspozycja do środowiska (Dispatch):** wykonawca akcji tłumaczy zatwierdzone zmiany na komendy dla adaptera środowiska i oznacza wpisy w skrzynce nadawczej jako dostarczone.
6. **Gałąź asynchroniczna narratora (System 2):** równolegle, zgodnie z zadanym interwałem tur, System 2 analizuje szerszy wycinek grafu dla wybranego agenta i zwraca propozycję refleksji, korekty relacji lub zadania, zatwierdzaną przez tę samą bramę transakcyjną na granicy tury.

Tak zaprojektowany przepływ wyklucza stosowanie nieprzejrzystych rozwiązań typu *black-box* i wymusza jednoznaczny rozdział między propozycją modelu a zatwierdzonym stanem świata.

### 2.6. Modelowanie systemu (UML)

W celu sformalizowania granic systemu oraz zależności między komponentami opracowano modele zachowania systemu w notacji UML.

#### 2.6.1. Model przypadków użycia

Diagram przypadków użycia (rys. 2.1) przedstawia główne interakcje z perspektywy zidentyfikowanych aktorów:

- **Inicjalizacja profilu agenta i świata:** proces uruchamiany przez administratora lub skrypt startowy, zapisujący początkowe węzły agentów, lokacji, faktów, relacji oraz zadań do bazy SSoT.
- **Aktualizacja stanu na podstawie obserwacji:** przypadek inicjowany przez adapter środowiska, w którym odebrane zdarzenia przechodzą weryfikację i aktualizują pamięć zdarzeń w grafie (rozszerzony o walidację ścieżki zapisu).
- **Generowanie planu i wykonanie tury:** główny przypadek użycia angażujący orkiestrator, bazę grafową (odczyt GraphRAG jako `<<include>>`) oraz zewnętrzny moduł LLM w celu wyznaczenia zwalidowanych akcji i ich przekazania do środowiska.

[RYS: 2.1 | Rys. 2.1. Diagram przypadków użycia dla systemu orkiestracji autonomicznych agentów. Źródło: opracowanie własne.]

#### 2.6.2. Przebieg procesu decyzyjnego

Aby precyzyjnie przedstawić odpowiedzialność poszczególnych modułów w pojedynczej turze, rozpisano przebieg procesu w układzie ścieżek odpowiedzialności (ang. *swimlanes*) obejmujących: **Adapter środowiska**, **Rdzeń orkiestracji**, **Bazę grafową** oraz **Moduł LLM**:

1. Adapter środowiska inicjuje turę i przekazuje nowe obserwacje do kolejki zdarzeń w rdzeniu orkiestracji.
2. Rdzeń wysyła parametryzowane zapytanie `READ` do bazy grafowej i pobiera podgrafy aktywnych agentów wraz z numerami wersji encji.
3. Konstruktor kontekstu składa znormalizowany prompt w ramach budżetu tokenów i kieruje żądanie do modułu LLM, który zwraca propozycję w formacie JSON.
4. Węzeł decyzyjny walidacji w rdzeniu ocenia strukturę i semantykę propozycji:
   - w razie błędu proces wraca do ponownego wywołania modelu z krótką informacją diagnostyczną (pętla naprawy ograniczona limitem prób), a po jego wyczerpaniu przechodzi do bezpiecznej akcji oczekiwania (`WAIT`);
   - przy poprawnej decyzji następuje rozwidlenie wykonania: brama transakcyjna realizuje atomowy zapis `WRITE` w bazie grafowej (wraz z rekordem *outbox*), a po zatwierdzeniu transakcji wykonawca przekazuje komendy akcji do adaptera środowiska.
5. Cykl kończy się potwierdzeniem dostarczenia komend i przejściem kursora czasu do następnej tury.
