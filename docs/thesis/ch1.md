## 1. Wprowadzenie teoretyczne

### 1.1. Wyzwania utrzymania integralności danych w architekturach wieloagentowych

Rozwój wielkich modeli językowych (ang. *Large Language Models*, LLM) zmienił sposób projektowania systemów sztucznej inteligencji, w tym złożonych środowisk wieloagentowych (ang. *Multi-Agent Systems*, MAS). Klasyczne metody sterowania postaciami autonomicznymi opierały się na algorytmach deterministycznych oraz skończonych maszynach stanów, które gwarantują przewidywalność, lecz z trudem oddają elastyczność zachowań społecznych i komunikację w języku naturalnym.

Zastąpienie sztywnej logiki decyzyjnej modelami generatywnymi umożliwia budowę agentów zdolnych do interpretowania obserwacji, wnioskowania kontekstowego oraz planowania działań. Przeniesienie takiego podejścia do systemów wieloagentowych napotyka jednak barierę inżynieryjną w warstwie danych. Podstawowym problemem jest utrzymanie spójnego, weryfikowalnego stanu świata i wiedzy poszczególnych agentów w trakcie wieloetapowej symulacji. Zapewnienie, że zdarzenia proponowane przez model probabilistyczny pozostają zgodne ze scentralizowaną bazą faktów i rygorystycznymi więzami integralności, stanowi jedno z głównych wyzwań orkiestracji systemów opartych na LLM.

### 1.2. Pamięć i stan w systemach generatywnych

Zaprojektowanie warstwy orkiestracji wymaga precyzyjnego rozpoznania ograniczeń współczesnych modeli głębokiego uczenia. Choć wielkie modele językowe dobrze radzą sobie z przetwarzaniem tekstu i wnioskowaniem na podstawie dostarczonego opisu, nie mają wbudowanego mechanizmu trwałego utrzymywania stanu między kolejnymi wywołaniami.

#### 1.2.1. Bezstanowość modeli językowych

Architektura Transformer, stanowiąca podstawę współczesnych modeli generatywnych (takich jak GPT-4, LLaMA czy Qwen), opiera się na mechanizmie uwagi własnej (ang. *Self-Attention*), modelującym zależności między tokenami w pojedynczej sekwencji wejściowej. Z punktu widzenia inżynierii oprogramowania model działa całkowicie bezstanowo (ang. *stateless*).

Każde zapytanie o wnioskowanie jest traktowane jako niezależne zdarzenie. W odróżnieniu od architektur rekurencyjnych (np. RNN lub LSTM), które utrzymywały ukryty wektor stanu aktualizowany w kolejnych krokach czasowych, transformery nie przechowują wewnętrznie historii wcześniejszych interakcji. Pozbawia to model natywnej pamięci epizodycznej.

Cała odpowiedzialność za utrzymywanie ciągłości wiedzy agenta spoczywa więc na warstwie orkiestracji po stronie aplikacji. Aby zachować spójność zachowania i dialogu, każda kolejna iteracja zapytania musi dostarczać odpowiedni wycinek historii i bieżącego stanu świata w buforze wejściowym, co zobrazowano na rysunku 1.1.

[RYS: 1.1 | Rys. 1.1. Schemat komunikacji z bezstanowym modelem LLM obrazujący problem narastania okna kontekstowego w kolejnych iteracjach. Źródło: opracowanie własne.]

W miarę trwania symulacji przesyłanie rosnącego bufora pamięci w każdym kroku staje się wąskim gardłem zarówno obliczeniowym, jak i pamięciowym.

#### 1.2.2. Ograniczenia kontekstu i zjawisko zapominania

Przekazywanie pełnej historii zdarzeń w każdym zapytaniu napotyka sztywny limit okna kontekstowego (ang. *context window*), wyrażony maksymalną liczbą tokenów akceptowaną przez model (wynikającą z rozmiaru macierzy uwagi oraz kodowania pozycyjnego, np. *Rotary Position Embedding*, RoPE).

Problemem nie jest jednak sam limit długości, lecz degradacja jakości wnioskowania wraz ze wzrostem objętości danych wejściowych. Badania nad przetwarzaniem długich sekwencji opisują efekt „zagubienia w środku” (ang. *Lost in the Middle*): modele najskuteczniej wykorzystują informacje umieszczone na początku oraz na końcu promptu, natomiast istotne fakty ukryte w środkowej części rozbudowanego kontekstu bywają pomijane lub błędnie łączone.

Ponadto utrzymywanie dużego okna kontekstowego zwiększa zapotrzebowanie na pamięć VRAM (rozrost pamięci podręcznej klucz–wartość, ang. *KV Cache*) oraz wydłuża czas do wygenerowania pierwszego tokenu (ang. *Time-To-First-Token*, TTFT). W środowiskach wieloagentowych, gdzie ważna jest przewidywalna latencja i ograniczone zużycie zasobów na jednym hoście, dołączanie całej historii agenta do każdego wywołania jest nieefektywne kosztowo i nietrwałe jakościowo.

#### 1.2.3. Halucynacje a spójność faktograficzna

Bezstanowość oraz przeciążenie okna kontekstowego sprzyjają zjawisku konfabulacji, powszechnie określanemu jako halucynacja (ang. *AI hallucination*). Polega ono na generowaniu przez model sekwencji prawdopodobnych statystycznie, lecz niezgodnych z faktami przekazanymi w kontekście albo z regułami symulowanego świata.

W zamkniętych środowiskach wieloagentowych halucynacja nie jest jedynie błędem językowym — staje się błędem integralności stanu. Jeżeli model wygeneruje stwierdzenie, że agent spotkał postać X w sytuacji, gdy według bazy wiedzy postać X przebywa w innej lokacji lub nie żyje, a zapis ten trafi bez kontroli do pamięci długoterminowej, dochodzi do zatrucia bazy wiedzy (ang. *knowledge poisoning* / *graph corruption*). Ponieważ zapisane wspomnienia wracają jako kontekst w kolejnych turach, pojedyncza sprzeczność logiczna propaguje kaskadowo na dalszy przebieg symulacji.

Ograniczanie tego zjawiska wymaga uziemienia modelu (ang. *grounding*) w zewnętrznej strukturze ontologicznej: odpowiedź modelu musi mieć ściśle określony schemat (np. obiekt JSON) i podlegać deterministycznej walidacji względem reguł świata, zanim jakakolwiek zmiana zostanie utrwalona w pamięci systemu.

#### 1.2.4. Agent autonomiczny jako problem inżynierski

W architekturach systemów inteligentnych agent autonomiczny jest definiowany jako wyodrębniony podmiot programowy działający w środowisku poprzez cykl percepcji, planowania i wykonywania akcji. Takie ujęcie wykracza poza traktowanie modelu językowego wyłącznie jako interfejsu konwersacyjnego.

Budowa spójnego agenta wymaga wyraźnego rozdzielenia trzech warstw: trwałej pamięci definiującej tożsamość, fakty i relacje; pętli obserwacji i wnioskowania przekształcającej bieżące bodźce w propozycje działań; oraz warstwy wykonawczej łączącej decyzje ze środowiskiem. Z perspektywy inżynierii oprogramowania jest to problem orkiestracji: wymuszenia na niedeterministycznym modelu współpracy z deterministyczną warstwą odczytu, walidacji i zapisu stanu.

### 1.3. Architektury odzyskiwania wiedzy (RAG)

Rozwiązaniem problemu bezstanowości oraz ograniczeń okna kontekstowego opisanych w podrozdziale 1.2.2 jest wzorzec RAG (ang. *Retrieval-Augmented Generation*). W tym podejściu model nie opiera się wyłącznie na wiedzy parametrycznej utrwalonej w wagach podczas treningu, lecz przed każdym wnioskowaniem otrzymuje wyselekcjonowane dane nieparametryczne pobrane z zewnętrznego źródła (iniekcja kontekstu, ang. *context injection*). Ogólny przepływ danych w architekturze RAG przedstawia rysunek 1.2.

[RYS: 1.2 | Rys. 1.2. Schemat przepływu danych i wstrzykiwania kontekstu w klasycznej architekturze Retrieval-Augmented Generation (RAG). Źródło: opracowanie własne.]

Skuteczność i wiarygodność tego wzorca zależą bezpośrednio od przyjętego modelu reprezentacji wiedzy w bazie danych.

#### 1.3.1. Zastosowanie i ograniczenia baz wektorowych

Najpopularniejszą realizacją wzorca RAG jest wyszukiwanie w przestrzeni wektorowej (ang. *Vector RAG*). Nieustrukturyzowane fragmenty tekstowe (ang. *chunks*) przekształca się na wielowymiarowe wektory liczb rzeczywistych przy użyciu modeli osadzeń (ang. *embedding models*), a następnie wyszukuje przybliżonych najbliższych sąsiadów (ang. *Approximate Nearest Neighbors*, ANN) na podstawie miary podobieństwa, takiej jak podobieństwo cosinusowe lub odległość euklidesowa.

Podejście wektorowe sprawdza się w przeszukiwaniu dokumentacji i tekstów ciągłych o rozmytej strukturze. Jest jednak podatne na wysoki odsetek fałszywych dopasowań (ang. *false positives*) tam, gdzie liczą się ścisłe zależności między encjami. Rozbicie wiedzy na niezależne fragmenty tekstowe zaciera relacje przyczynowo-skutkowe i hierarchię powiązań (np. kto komu ufa, do jakiego zadania należy warunek albo gdzie aktualnie przebywa postać). W efekcie samo wyszukiwanie po podobieństwie semantycznym nie wystarcza do utrzymywania spójnego stanu w symulacji wieloagentowej.

#### 1.3.2. Ograniczenia schematów relacyjnych

Alternatywą są klasyczne relacyjne bazy danych (RDBMS) z językiem SQL, zapewniające silną integralność referencyjną i transakcyjność. Przy modelowaniu bogatej sieci powiązań między agentami, zdarzeniami, zadaniami i faktami schemat relacyjny prowadzi jednak do rozproszenia danych między licznymi tabelami znormalizowanymi i tabelami pośredniczącymi dla relacji wiele-do-wielu.

Odtwarzanie wielokrokowego sąsiedztwa wiedzy wymaga kaskadowych operacji `JOIN`, które stają się trudne w utrzymaniu, mało przejrzyste przy zmianach ontologii i kosztowne przy rosnącej głębokości zapytań. Z perspektywy konstrukcji kontekstu dla modelu językowego reprezentacja tabelaryczna jest mniej naturalna niż bezpośredni opis encji i łączących je relacji.

#### 1.3.3. Model grafów wiedzy, GraphRAG i prawo wiedzy

Naturalną strukturą do przechowywania powiązanych faktów o świecie symulacji jest etykietowany graf właściwości (ang. *Labeled Property Graph*, LPG), stosowany m.in. w bazach Neo4j i Memgraph. W modelu LPG zarówno węzły (np. agent, lokacja, zadanie, fakt), jak i krawędzie kierunkowe (relacje z własnymi atrybutami, takimi jak zaufanie, pewność czy przedział obowiązywania w turach) są pełnoprawnymi obiektami strukturalnymi. Eliminuje to sztuczne tabele pośredniczące i ułatwia ewolucję schematu bez kosztownych migracji złączeń. Różnicę między odzyskiwaniem informacji w przestrzeni wektorowej a przejściem grafu właściwości ilustruje rysunek 1.3.

[RYS: 1.3 | Rys. 1.3. Porównanie sposobu odzyskiwania wiedzy: semantyczne przybliżenie w przestrzeni wektorowej (Vector RAG) kontra strukturalne mapowanie relacji (GraphRAG na bazie LPG). Źródło: opracowanie własne.]

Architektura GraphRAG wykorzystuje tę reprezentację do deterministycznego wycinania podgrafu ego-centrycznego (np. o głębokości dwóch skoków od węzła agenta) za pomocą parametryzowanych zapytań grafowych (np. Cypher). Co równie istotne, topologia grafu pozwala egzekwować **widoczność wiedzy** („prawo wiedzy”): agent nie powinien widzieć wszystkich faktów podobnych semantycznie w całym świecie, lecz wyłącznie informacje jawne oraz takie, do których ma prawo poprzez własną lokację, obserwację lub krawędź przekonania. Ograniczenie widoczności na poziomie zapytania do grafu zapobiega niezamierzonemu przeciekowi wiedzy między postaciami (tzw. metagamingowi modelu) i zmniejsza rozmiar kontekstu przekazywanego do LLM. Graf pełni wówczas rolę jednego źródła prawdy (ang. *Single Source of Truth*, SSoT) o strukturze logicznej świata.

#### 1.3.4. Spójność stanu w systemach wieloagentowych

Wprowadzenie wspólnego grafu wiedzy rozwiązuje problem rozproszonej pamięci, ale ujawnia typowe zagrożenia systemów współbieżnych. Gdy wielu agentów podejmuje decyzje równolegle na podstawie odczytanego podgrafu, mogą wystąpić desynchronizacja migawek, wyścigi o te same zasoby (np. jednoczesne przejęcie zadania lub zmiana lokalizacji), utrata aktualizacji przy równoległej modyfikacji relacji czy utrwalenie niezweryfikowanych domysłów jako faktów świata.

Z tego względu pamięć długoterminowa w systemie wieloagentowym wymaga nie tylko bazy grafowej, lecz także rozdzielenia obiektywnej prawdy świata od subiektywnych przekonań agentów oraz warstwy transakcyjnej, która wykrywa konflikty przed zatwierdzeniem zmian. Rozwinięcie tego wymagania przedstawiono w podrozdziale 2.7, a mechanizmy realizujące je w kodzie — w podrozdziale 3.5.

### 1.4. Sterowanie procesem generacji

Wielkie modele językowe są systemami autoregresyjnymi zoptymalizowanymi do tworzenia płynnego tekstu. Wykorzystanie ich jako komponentów decyzyjnych wymaga przejścia od otwartej odpowiedzi tekstowej do ścisłego, powtarzalnego formatu danych.

#### 1.4.1. Wymuszanie struktur danych

Poleganie wyłącznie na instrukcjach w prompcie (ang. *zero-shot* lub *few-shot prompting*) w celu uzyskania poprawnego obiektu JSON wiąże się z wysokim ryzykiem błędów składniowych: dopisywania znaczników Markdown, komentarzy wprowadzających lub pomijania pól wymaganych.

Skuteczniejszym rozwiązaniem na etapie wnioskowania jest dekodowanie ograniczone gramatyką (ang. *constrained decoding* / *grammar-guided generation*). Przed wygenerowaniem każdego tokenu silnik inferencji nakłada maskę logitów wynikającą ze zdefiniowanej gramatyki bezkontekstowej (np. GBNF) lub schematu JSON Schema, wykluczając tokeny naruszające składnię. Rozwiązanie to, dostępne m.in. w serwerach `llama.cpp` oraz `vLLM`, gwarantuje poprawność składniową odpowiedzi. Nie zapewnia jednak poprawności semantycznej — model nadal może wskazać nieistniejący identyfikator albo akcję niemożliwą w danym stanie świata — dlatego warstwa walidacji domenowej pozostaje niezbędna.

#### 1.4.2. Dostrajanie wag a podejście beztreningowe w niniejszej pracy

W literaturze rozważa się przenoszenie reguł formatowania i zachowania z promptu do wag modelu poprzez nadzorowane dostrajanie (ang. *Supervised Fine-Tuning*, SFT), minimalizujące funkcję straty entropii krzyżowej na parach wejście–odpowiedź. Ponieważ pełne dostrajanie modeli wielomiliardowych wymaga dużych zasobów VRAM na gradienty i stany optymalizatora, szeroko stosuje się techniki efektywne parametrowo (PEFT), w tym metodę LoRA (ang. *Low-Rank Adaptation*). Zamiast aktualizować zamrożoną macierz wag W ∈ ℝᵈˣᵏ, LoRA wprowadza dwie mniejsze macierze niskiego rzędu A ∈ ℝʳˣᵏ i B ∈ ℝᵈˣʳ (r ≪ min(d, k)), modyfikując wyjście warstwy zgodnie z zależnością h = Wx + BAx (rys. 1.4). W wariancie skwantyzowanym do 4 bitów (QLoRA) ogranicza to koszt pamięciowy adaptacji.

[RYS: 1.4 | Rys. 1.4. Architektura metody Low-Rank Adaptation (LoRA), ilustrująca redukcję trenowanych parametrów poprzez zastosowanie macierzy niskiego rzędu. Źródło: opracowanie własne na podstawie [1].]

W niniejszej pracy świadomie zrezygnowano jednak z trenowania wag i adapterów LoRA w zakresie implementacji. Połączenie gotowego modelu instrukcyjnego w kwantyzacji 4-bitowej z dekodowaniem ograniczonym gramatyką, jawnym kontraktem danych i deterministyczną pętlą walidacji wystarcza do zweryfikowania głównej tezy architektonicznej — utrzymywania spójności pamięci w grafie SSoT bez obciążania harmonogramu potokiem treningowym. Ewentualne dostrajanie adapterów na zatwierdzonych śladach symulacji pozostawiono jako kierunek dalszych prac (podrozdział 5.5).

### 1.5. Analiza istniejących rozwiązań

Przed zaprojektowaniem własnej architektury przeanalizowano dwa reprezentatywne podejścia do budowy agentów opartych na LLM: komercyjną platformę chmurową **Inworld AI** oraz akademicki projekt **Generative Agents** (J.S. Park i in., Uniwersytet Stanforda). Porównano sposób reprezentacji pamięci, mechanizmy odzyskiwania kontekstu, strukturyzację wyjścia, opóźnienia oraz kontrolę nad źródłem prawdy (tabela 1.1).

Tabela 1.1. Porównanie istniejących rozwiązań

| Cecha | Inworld AI | Generative Agents (Stanford) |
|---|---|---|
| Rodzaj rozwiązania | Komercyjna platforma chmurowa (SaaS) do integracji z silnikami gier i symulatorów | Akademicki projekt badawczy w formie eksperymentalnego symulatora 2D |
| Środowisko działania | Infrastruktura chmurowa (API), integracja przez dedykowane SDK (np. Unity, Unreal) | Lokalne skrypty w języku Python korzystające ze zdalnego API (OpenAI) oraz prosta wizualizacja webowa |
| Reprezentacja wiedzy | Predefiniowane profile postaci z pamięcią rozproszoną na poziomie instancji agentów | Strumień pamięci (*Memory Stream*) przechowujący surowe obserwacje w postaci tekstu |
| Mechanizm odzyskiwania pamięci | Zamknięty (*black-box*), oparty prawdopodobnie na hybrydowym wyszukiwaniu wektorowym | Wektorowy RAG z funkcją oceny łączącą trafność semantyczną, wagę i czas |
| Utrzymanie bazy faktów (stanu) | Podatne na desynchronizację relacji między agentami (brak wspólnego grafu świata) | Mechanizm refleksji syntezujący nowe wspomnienia przez LLM na podstawie starszych wpisów |
| Strukturyzacja wyjścia | Ustrukturyzowane obiekty zawierające dialog, stany emocjonalne i wyzwalacze | Generowanie tekstu parsowanego za pomocą inżynierii promptów |
| Opóźnienia (latencja) | Umiarkowane do wysokich, zależne od sieci i obciążenia chmury | Bardzo wysokie, wykluczające interakcję w czasie rzeczywistym przy dużych modelach |
| Możliwość rozszerzenia | Ograniczona do funkcji udostępnionych przez zamknięte API | Pełny dostęp do kodu źródłowego, lecz architektura niezoptymalizowana pod kątem spójności i skali |

Analiza pokazuje, że Inworld AI dostarcza wygodne SDK i ustrukturyzowane odpowiedzi, ale ma charakter zamkniętej „czarnej skrzynki” zależnej od chmury i nie zapewnia wspólnego, jawnie weryfikowanego źródła prawdy dla złożonej sieci agentów. Z kolei *Generative Agents* demonstruje wyłanianie się zachowań społecznych dzięki strumieniowi pamięci i refleksji, jednak opiera się na wyszukiwaniu wektorowym bez twardych więzów integralności oraz na bardzo kosztownym wywoływaniu dużych modeli dla każdego kroku. Oba podejścia nie rozdzielają wprost subiektywnych przekonań postaci od obiektywnego stanu świata i nie wprowadzają mechanizmu transakcyjnego chroniącego pamięć przed kaskadową konfabulacją.

### 1.6. Wnioski z przeprowadzonej analizy

Z przeprowadzonego przeglądu wynikają cztery założenia kierujące dalszym projektem systemu:

1. **Jedno źródło prawdy i rozdział warstw:** warstwa modeli musi zostać oddzielona od warstwy stanu, a jedynym miejscem zdolnym do modyfikacji grafu powinien być deterministyczny rdzeń orkiestracji.
2. **Prawda, przekonanie i widoczność:** system musi odróżniać fakty świata od przekonań agentów oraz ograniczać kontekst za pomocą przejść grafowych z kontrolą widoczności, zamiast polegać na samym podobieństwie wektorowym.
3. **Kontrakt danych i walidacja zamiast trenowania wag:** poprawność formatu należy wymuszać przez schemat danych i dekodowanie ograniczone gramatyką, a poprawność logiczną — przez deterministyczną walidację z pętlą naprawy.
4. **Niezależność od dostawcy inferencji:** rdzeń powinien komunikować się z modelami przez jednolity kontrakt API, pozwalając na wdrożenie lokalne lub zdalne bez zmian w logice aplikacji.

Wnioski te stanowią bezpośrednią podstawę wymagań funkcjonalnych, niefunkcjonalnych oraz analizy współbieżności i skali przedstawionych w rozdziale 2.
