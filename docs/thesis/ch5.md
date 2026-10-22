## 5. Podsumowanie i wnioski

### 5.1. Zrealizowany zakres

W pracy zaprojektowano i zaimplementowano architekturę orkiestracji autonomicznych agentów opartą na grafowej bazie danych pełniącej rolę jednego źródła prawdy. System został zrealizowany jako deterministyczny rdzeń typu headless, udostępniający bibliotekę, interfejs wiersza poleceń oraz interfejs programistyczny REST i WebSocket. Rdzeń obejmuje warstwę trwałości z modelem widoczności wiedzy, mechanizm GraphRAG wycinający ego-centryczny podgraf, potok walidacji i bramę transakcyjną, hybrydową warstwę wnioskowania z podziałem na System 1 i System 2 oraz mechanizmy współbieżności i odtwarzania po awarii. Warstwa modeli jest przy tym wymienna: rdzeń nie zawiera silnika inferencji, lecz jest klientem zewnętrznego dostawcy API, dzięki czemu ten sam kod działa w trybie w pełni lokalnym, hybrydowym i w pełni chmurowym.

Zakres zrealizowany różni się w dwóch punktach od pierwotnych założeń szkicu. Po pierwsze, zrezygnowano z wbudowanego wizualnego środowiska testowego na rzecz referencyjnego adaptera środowiska i przeglądarki śladów; interfejs graficzny jest warstwą zewnętrzną, którą integrator może dostarczyć niezależnie. Po drugie, zrezygnowano z trenowania adapterów LoRA; model bazowy w kwantyzacji 4-bitowej z dekodowaniem ograniczonym gramatyką okazał się wystarczający dla celów weryfikacji architektury, a dostrajanie pozostawiono jako kierunek dalszych prac. Obie zmiany wynikają z analizy z rozdziału 2 i zostały uzasadnione w rozdziale 3.

### 5.2. Odpowiedzi na pytania badawcze

Odpowiedź na pierwsze pytanie badawcze dotyczy precyzji odzyskiwania wiedzy. Architektura zapewnia deterministyczne wycinanie podgrafu oraz filtrowanie widoczności na poziomie zapytania, dzięki czemu kontekst zawiera wyłącznie elementy osiągalne z rdzenia agenta i dozwolone przez model widoczności. Porównanie z baseline'em wektorowym i pełnym kontekstem zostało zaplanowane w podrozdziale 4.7.6; tabela 4.5 zawiera miejsce na wyniki. [Do uzupełnienia: potwierdzenie lub odrzucenie hipotezy o niższym odsetku fałszywych dopasowań wraz z przedziałem ufności.]

Odpowiedź na drugie pytanie badawcze dotyczy odporności na zatrucie wiedzy. Rozdzielenie prawdy świata i przekonań oraz brama transakcyjna tworzą mechanizm, w którym twierdzenie modelu może stać się wyłącznie przekonaniem, a nie faktem świata. Testy wstrzyknięcia błędnej wiedzy z podrozdziału 4.7.7 sprawdzają, czy przygotowane odpowiedzi są odrzucane, a graf pozostaje niezmieniony. [Do uzupełnienia: liczba zaakceptowanych wstrzyknięć i liczba naruszeń niezmienników z tabeli 4.6.]

Odpowiedź na trzecie pytanie badawcze dotyczy skali. Selektywna aktywacja i przetwarzanie wsadowe zostały zaprojektowane tak, aby liczba wywołań modelu rosła wolniej niż liczba agentów, ponieważ większość zachowań jest realizowana deterministycznie. Pomiary dla 50, 200 i 1000 agentów zostały zaplanowane w podrozdziale 4.7.5. [Do uzupełnienia: czasy stu przebiegów i odsetek tur zdegradowanych z tabeli 4.4 oraz ocena, czy cel wydajnościowy został osiągnięty.]

Odpowiedź na czwarte pytanie badawcze dotyczy opóźnienia pojedynczej decyzji. Model lokalny w kwantyzacji 4-bitowej z dekodowaniem ograniczonym gramatyką jest uruchamiany z parametrami deterministycznymi i rozgrzewany przed pomiarem, co ogranicza wariancję. [Do uzupełnienia: percentyle TTFT z tabeli 4.3 i ocena spełnienia progu WN_01 dla partii interaktywnej.]

### 5.3. Wkład pracy

Głównym wkładem pracy jest przeniesienie odpowiedzialności za spójność stanu z modelu językowego na deterministyczną warstwę orkiestracji. W praktyce oznacza to pięć elementów. Pierwszym jest model danych rozdzielający prawdę świata, przekonania i twierdzenia modelu, wraz z mechanizmem promowania twierdzenia do faktu wyłącznie na podstawie dowodów. Drugim jest GraphRAG z filtrowaniem widoczności, w którym o zawartości kontekstu decyduje topologia i uprawnienia, a nie podobieństwo wektorowe. Trzecim jest model współbieżności oparty na barierze tury, dzierżawach, wersjonowaniu optymistycznym i skrzynce nadawczej, który pozwala bezpiecznie przetwarzać równoległe tury. Czwartym jest mechanizm selektywnej aktywacji i przetwarzania wsadowego, który czyni symulację tysiąca agentów wykonalną na jednym hoście bez rezygnacji z wnioskowania modelu tam, gdzie jest ono potrzebne. Piątym jest elastyczność wdrożenia: ten sam kontrakt pozwala uruchomić modele lokalnie, hybrydowo albo przez API, a wybór należy do integratora i nie wymaga zmian w rdzeniu.

Wkładem porządkującym jest również sposób traktowania warstw: środowisko, interfejs użytkownika i dostawca modelu są wymienne, a rdzeń pozostaje niezmieniony. Dzięki temu praca nie jest opisem jednej aplikacji, lecz propozycją architektury, którą można osadzić w różnych systemach docelowych.

Należy wyraźnie odróżnić rozszerzalność od kierunków dalszych prac. Rozszerzalność nie jest postulatem na przyszłość, lecz właściwością dostarczonego rozwiązania: adapter środowiska, interfejs wnioskowania, model danych i warstwa interfejsu są wydzielone za portami, a ich wymiana nie wymaga modyfikacji rdzenia. Kierunki opisane w podrozdziale 5.5 dotyczą konkretnych implementacji tych punktów rozszerzeń, a nie samej możliwości rozbudowy systemu.

### 5.4. Ograniczenia

Najważniejszym ograniczeniem jest charakter weryfikacji: pomiary są wykonywane na jednym hoście i w jednej konfiguracji sprzętowej, a świat symulacyjny jest uproszczony. Wyniki liczbowe należy zatem traktować jako referencyjne dla opisanej konfiguracji, a nie jako uniwersalne wartości progowe. Drugim ograniczeniem jest rezygnacja z dostrajania modelu, co oznacza, że jakość decyzji zależy od modelu bazowego i użytego promptu. Trzecim jest ograniczony zestaw scenariuszy współbieżności: mimo powtarzania prób nie wyczerpują one wszystkich możliwych przeplotów.

Ograniczeniem jest również zakres weryfikacji integracji: pomiary obejmują wyłącznie adapter referencyjny i dwa modele lokalne, mimo że architektura dopuszcza inne adaptery i innych dostawców modeli. Sama wymienność jest zaprojektowana i przetestowana na poziomie kontraktów, ale nie została zweryfikowana w rzeczywistym silniku gry. Podobnie tryb API nie został objęty pomiarami porównawczymi: jego opóźnienie, koszt i determinizm zależą od dostawcy, więc wymagałyby odrębnego eksperymentu.

Ograniczeniem jest również brak oceny z udziałem ludzi. Kryteria takie jak zasadność decyzji czy jakość dialogu są oceniane przez reguły i przez model sędziego, co wprowadza ryzyko obciążenia. W pracy raportowane są zarówno metryki automatyczne, jak i założenia przyjęte przy ocenie, aby umożliwić czytelnikowi oszacowanie tego ryzyka.

### 5.5. Kierunki dalszych prac

Wymienione poniżej kierunki nie oznaczają konieczności przebudowy architektury. Każdy z nich wykorzystuje punkt rozszerzeń opisany w rozdziale 3, a różnica dotyczy zakresu implementacji, nie samej struktury systemu.

Pierwszym kierunkiem jest dostrajanie modelu. Adaptery LoRA mogłyby poprawić jakość decyzji i skrócić prompt, a dane treningowe mogłyby pochodzić z zatwierdzonych śladów symulacji. Drugim kierunkiem jest rozproszenie obliczeń: wiele hostów z niezależnymi partiami agentów i wspólną bazą wymagałoby jednak zaawansowanego protokołu uzgadniania stanu, co wykracza poza zakres pracy. Trzecim kierunkiem jest wzbogacenie środowiska: rzeczywisty silnik gry, więcej typów akcji i bardziej złożone interakcje społeczne pozwoliłyby ocenić architekturę w warunkach bliższych praktyce.

Czwartym kierunkiem jest rozwój warstwy narratora: generowanie zdarzeń globalnych, streszczeń i kronik wymaga dalszych badań nad tym, jak walidować treści narracyjne, które nie są faktami świata. Piątym kierunkiem jest interfejs użytkownika: opcjonalna przeglądarka śladów mogłaby stać się pełnym narzędziem diagnostycznym dla integratorów.

### 5.6. Zakończenie

Praca pokazuje, że spójna pamięć długoterminowa agentów nie jest problemem modelu językowego, lecz problemem inżynierii danych. Model może formułować propozycje, ale o stanie świata powinien decydować deterministyczny mechanizm, który potrafi zweryfikować, zapisać i odtworzyć każdą zmianę. Przyjęta architektura realizuje tę zasadę w sposób możliwy do wdrożenia lokalnie lub w modelu hybrydowym, tani w utrzymaniu i odporny na typowe błędy modeli generatywnych: halucynacje, mylenie przekonań z faktami oraz utratę spójności przy równoległych zapisach.

Jednocześnie praca pokazuje granice takiego podejścia: deterministyczny rdzeń nie zastępuje jakości modelu, a mechanizmy walidacji nie eliminują błędów semantycznych, lecz ograniczają ich skutki. Dalszy rozwój powinien zatem obejmować zarówno doskonalenie modeli, jak i rozwijanie architektury w kierunku większej skali i bogatszych środowisk.
