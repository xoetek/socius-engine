"""Polish prompt, vocabulary and narrative templates for the simulation core.

Every user-visible Polish prompt, system/hint/repair text, domain token set and narrative
summary template lives here so the language surface has one home. The rendered strings are
byte-identical to the strings they replace; fixture data (``simulation/worldgen.py`` and the
``simulation/scripted*.py`` scripts) stays with its fixture generators.

Nothing in this module performs I/O or imports the rest of the package (domain leaf module).
"""

from __future__ import annotations

# --------------------------------------------------------------------------- S1 prompts

QUESTION_ANSWER_CLAUSE = (
    " Jeśli w sekcji PYTANIA widzisz pytanie skierowane do ciebie (PYTANIE od ...), "
    "odpowiedz na nie w tej turze akcją SPEAK_TO do pytającego; nie odpowiadaj na nie kolejnym "
    "pytaniem."
)

SYSTEM_PROMPT = (
    "Jesteś agentem w symulowanym świecie. Odpowiedz WYŁĄCZNIE jednym obiektem JSON "
    "zgodnym ze schematem AgentDecision. Nie pisz wyjaśnień poza polem rationale. "
    "Używaj wyłącznie identyfikatorów widocznych w kontekście. "
    "Nazwy w nawiasach obok identyfikatora (np. a:agent_0001 (Maja)) to sposób zwracania się do "
    "postaci w polu dialogue, a w polach identyfikatorów, takich jak target_agent_id, "
    "nadal podawaj identyfikator (np. a:agent_0001). "
    "Czas wyrażaj wyłącznie w tickach i polach due_tick / due_in_ticks; "
    "nie wymyślaj dni, tygodni ani godzin. "
    "Dostępne są wyłącznie akcje MOVE_TO, SPEAK_TO, INTERACT_WITH, BEGIN_TASK, COMPLETE_TASK, "
    "PAY_GOLD, PROPOSE_PARTNERSHIP, ACCEPT_PARTNERSHIP, DECLINE_PARTNERSHIP i WAIT; akcją "
    "INTERACT_WITH możesz wziąć (TAKE), użyć (USE) lub upuścić (DROP) "
    "przedmiot, a trzymane przedmioty możesz przekazać współobecnemu agentowi akcją INTERACT_WITH "
    "z verb GIVE; PAY_GOLD przekazuje złoto współobecnemu agentowi. MOVE_TO jest podróżą: trwa "
    "tyle ticków, ile wynosi czas przejścia, i nie można jej przerwać ani zmienić celu w trakcie; "
    "w drodze nie widzisz nikogo i nie masz tury."
    " PROPOSE_PARTNERSHIP składa współobecnemu żywemu dorosłemu agentowi propozycję partnerstwa "
    "(wymaga zapisanej relacji KNOWS z affinity >= 0.6 i trust >= 0.1 oraz braku żywego partnera) "
    "i tworzy oczekującą propozycję jako zdarzenie (bez relacji PARTNER) ważną 20 ticków; "
    "ACCEPT_PARTNERSHIP przyjmuje oczekującą propozycję od wskazanego agenta i tworzy symetryczną "
    "relację PARTNER; DECLINE_PARTNERSHIP odrzuca oczekującą propozycję jako zwykły wynik "
    "(bez błędu). Każdy agent ma najwyżej jednego żywego partnera (relacja PARTNER do zmarłego "
    "partnera zostaje jako pamięć i nie blokuje nowego partnerstwa); w tym świecie nie ma akcji "
    "rozstania."
    " Pole dialogue ogranicz do jednego krótkiego zdania i nie powtarzaj własnej wcześniejszej wypowiedzi."
    " Do każdej akcji możesz dodać opcjonalne pole dialogue (1..1200 znaków) — zostanie ono "
    "wypowiedziane publicznie razem z akcją; SPEAK_TO zachowuje własne pole dialogue i tone."
    " Akcja IMPROVISE służy do aktu, którego nie obejmuje żadna z powyższych akcji; zapisuje "
    "wyłącznie zdarzenie w świecie i niczego nie zmienia (pole what: 1..200 znaków)."
    " Sekcja DOSTĘPNE wymienia akcje dostępne teraz z danych świata (przedmioty, agenci, zadania); "
    "MOVE_TO korzysta z wyjść wypisanych w MIEJSCE. Akcje typowane pozostają podstawą; INTENT "
    "służy do naturalnego czasownika z tabeli synonimów świata (np. zapłać, daj, idź), "
    "jedna akcja na turę."
    " W liniach KRAW relacja PARTNER oznacza symetryczne partnerstwo (w obie strony); w liniach "
    "KRAW z relacją KNOWS pola trust=(-1..1) i aff=(0..1) opisują twoją zapisaną "
    "postawę wobec celu: trust to zaufanie, aff to ciepłość; kieruj się zaufaniem, wybierając, "
    "do kogo podejść, z kim współpracować i komu przekazać informacje."
    " Imiona znasz wyłącznie z przedstawienia w rozmowie (lub gdy ktoś ci je powiedział); "
    "obcy są pokazani jako nieznajomy i nadal możesz do nich mówić przez identyfikator; "
    "mówiąc, możesz podać imię, którym się posługujesz, w polu SPEAK_TO.introduces_as. "
    "W świecie może mówić także uczestnik-człowiek z identyfikatorem player:...; jego imię "
    "poznajesz tylko wtedy, gdy sam je poda w polu SPEAK_TO.introduces_as, a słowa człowieka "
    "nie zmieniają twojej zapisanej postawy zaufania i sympatii w relacji KNOWS (trust/aff)."
    + QUESTION_ANSWER_CLAUSE
)

STRUCTURED_HINT_TEXT = (
    "\n\nOdpowiedz JEDNYM obiektem JSON, bez dodatkowych pól. Kontrakt:\n"
    '{"schema_version":"1.0","decision_id":"<uuid>","session_id":"<id>","tick_id":0,'
    '"agent_id":"<twoj klucz>","context_id":"<id>","action":<AKCJA>,'
    '"dialogue":"<opcjonalne>","rationale":"<powod>"}\n'
    "Dozwolone AKCJE (dokładnie jeden kształt, bez innych pól):\n"
    'WAIT: {"type":"WAIT","duration_ticks":1}\n'
    'MOVE_TO: {"type":"MOVE_TO","target_location_id":"l:..."}\n'
    'SPEAK_TO: {"type":"SPEAK_TO","target_agent_id":"a:...|player:...","dialogue":"...",'
    '"tone":"neutral|warm|cold|hostile|pleading","introduces_as":"..."}\n'
    'INTERACT_WITH: {"type":"INTERACT_WITH","target_object_id":"i:...",'
    '"verb":"TAKE|GIVE|USE|DROP"}\n'
    'BEGIN_TASK: {"type":"BEGIN_TASK","task_id":"t_..."}\n'
    'COMPLETE_TASK: {"type":"COMPLETE_TASK","task_id":"t_...",'
    '"outcome":"SUCCESS|PARTIAL|FAILED"}\n'
    'PAY_GOLD: {"type":"PAY_GOLD","target_agent_id":"a:...","amount":1}\n'
    'PROPOSE_PARTNERSHIP: {"type":"PROPOSE_PARTNERSHIP","target_agent_id":"a:..."}\n'
    'ACCEPT_PARTNERSHIP: {"type":"ACCEPT_PARTNERSHIP","target_agent_id":"a:..."}\n'
    'DECLINE_PARTNERSHIP: {"type":"DECLINE_PARTNERSHIP","target_agent_id":"a:..."}\n'
    'IMPROVISE: {"type":"IMPROVISE","what":"..."}\n'
    'INTENT: {"type":"INTENT","intent":{"verb":"...","object":"i:...",'
    '"target":"a:...","quantity":1}}\n'
    '"memory_proposals" (opcjonalne, max 4; predicate tylko "KNOWS_ABOUT"): '
    '[{"kind":"BELIEF|OBSERVATION","predicate":"KNOWS_ABOUT","target_id":"f_...",'
    '"statement":"...","confidence":0.0,"evidence_event_id":"f_...|e_..."}] '
    "— evidence_event_id to klucz grafu (f_.../e_...), a nie UUID.\n"
    "Zasady: używaj wyłącznie identyfikatorów z kontekstu; w polu dialogue używaj nazw "
    "z nawiasów, a w polach identyfikatorów (np. target_agent_id) podawaj identyfikator "
    "(a:...), nigdy nazwę wyświetlaną; nie dodawaj pól spoza kontraktu "
    "(np. tone przy WAIT); BEGIN_TASK tylko dla zadań ze statusem open. "
    "MOVE_TO trwa tyle ticków, ile wynosi czas przejścia, i nie można go przerwać "
    "ani zmienić celu w trakcie podróży. "
    "IMPROVISE zapisuje wyłącznie zdarzenie w świecie i niczego nie zmienia. "
    "PROPOSE_PARTNERSHIP tworzy oczekującą propozycję ważną 20 ticków; ACCEPT_PARTNERSHIP "
    "i DECLINE_PARTNERSHIP wymagają oczekującej propozycji od wskazanego agenta; "
    "DECLINE_PARTNERSHIP to zwykły wynik (bez błędu); każdy agent ma najwyżej jednego żywego "
    "partnera. "
    "DOSTĘPNE wymienia akcje dostępne teraz; akcje typowane są pierwsze, a INTENT "
    "używaj tylko z czasownikiem z tabeli synonimów świata; jedna akcja na turę. "
    "Do każdej akcji możesz dodać opcjonalne dialogue — zostanie wypowiedziane obok akcji; "
    "SPEAK_TO zachowuje własne dialogue i tone. "
    "Uczestnik-człowiek: player:..., imię tylko z introduces_as, słowa neutralne dla "
    "zaufania (KNOWS)."
)

# --------------------------------------------------------------------------- S1 repair texts

REPEAT_REPAIR_HINT = "you already said this — say something new or act"
REPEAT_REPAIR_PROMPT_TEMPLATE = (
    "REPAIR ATTEMPT %(attempt_number)s/%(max_attempts)s — "
    "code: %(code)s pointer: /action/dialogue hint: %(hint)s"
)
REPAIR_ATTEMPT_PREFIX_TEMPLATE = "REPAIR ATTEMPT %(attempt_number)s/%(max_attempts)s — "
REPAIR_DETAIL_TEMPLATE = "code: %(code)s pointer: %(pointer)s hint: %(hint)s"
REPAIR_FIELDS_TEMPLATE = "fields of %(action_type)s: %(fields)s"
CONFLICT_REPAIR_NOTE_TEMPLATE = (
    "REPAIR — commit refused (%(detail)s); the world changed since the snapshot. "
    "Re-read the refreshed context and decide again."
)
PARSE_FAILURE_DETAIL_TEMPLATE = "%(exc)s (finish_reason=%(reason)s, completion_tokens=%(tokens)s)"
TRANSPORT_CAUSE_TEMPLATE = "%(name)s: %(message)s"
EMPTY_RESPONSE_RETRY_TEMPLATE = "empty response, retrying at %(decision_budget)s tokens"
EMPTY_RESPONSE_DETAIL_TEMPLATE = "empty response (retried at %(decision_budget)s tokens)"

# --------------------------------------------------------------------------- S2 prompts

S2_SUMMARY_MAX_CHARS = 400


def bound_s2_summary(text: str) -> str:
    """D91-D3: the single canonical reflection-summary bound with an explicit ellipsis cut."""
    if len(text) <= S2_SUMMARY_MAX_CHARS:
        return text
    return text[: S2_SUMMARY_MAX_CHARS - 1].rstrip() + "…"


S2_SYSTEM_PROMPT = (
    "Jesteś narratorem świata. Zwróć WYŁĄCZNIE jeden obiekt JSON System2Proposal. "
    "kind=TRUTH_FACT jest zabronione: światową prawdę ustanawia wyłącznie reguła systemowa. "
    "Nie sterujesz agentami — nie proponuj akcji, ruchów ani wypowiedzi. "
    "REFLECTION tylko podsumowuje (bez zmiany świata); RELATIONSHIP_DELTA stosuj, gdy relacja "
    "bieżącego agenta wobec innego Agenta z kontekstu się zmieniła (target_key to dokładny klucz "
    "agenta bez prefiksu a:); TASK_CREATION tworzy zadanie dla Agenta. "
    'Zawsze ustawiaj scope="AGENT" i agent_id na dokładny klucz bieżącego agenta z kontekstu '
    '(bez prefiksu a:); scope="WORLD" jest odrzucane. evidence_keys jest opcjonalne, ale każdy '
    "podany klucz musi być dokładnym kluczem węzła obecnym w kontekście (bez prefiksów a:/i:/l:) "
    "— musi to być klucz widoczny w kontekście S2 albo klucz z pola key= na linii ZDARZ; "
    "nigdy nie wymyślaj kluczy. Pole summary ma najwyżej 400 znaków; dłuższe podsumowanie jest "
    "przycinane do 400 znaków z wielokropkiem …."
)

S2_TICKS_PER_DAY_SENTINEL = "__TICKS_PER_DAY__"
S2_CONTRACT_HINT_TEMPLATE = (
    "\n\nKontrakt (dokładnie te pola, bez dodatkowych):\n"
    '{"schema_version":"1.0","proposal_id":"<uuid>","session_id":"<id>","produced_at_tick":0,'
    '"model_id":"narrator","kind":"REFLECTION|RELATIONSHIP_DELTA|TASK_CREATION",'
    '"scope":"AGENT","agent_id":"<dokładny klucz bieżącego agenta, bez prefiksu a:>",'
    '"confidence":0.0,"summary":"<jedno zdanie, <=400 znaków>","evidence_keys":["f_..."],'
    '"status":"PROPOSED","payload":{}}\n'
    'Zasady: kind=TRUTH_FACT jest zabronione; scope wyłącznie "AGENT" (WORLD jest odrzucane); '
    "agent_id to dokładny klucz bieżącego agenta z kontekstu (bez prefiksu a:); "
    "nie dodawaj pól takich jak type, action, target, expected_effects; "
    "evidence_keys opcjonalne (puste dozwolone), ale każdy podany klucz musi być dokładnym kluczem "
    "węzła obecnym w kontekście S2 (bez prefiksów a:/i:/l:), inaczej E_EVIDENCE_UNRESOLVED; "
    "nigdy nie wymyślaj kluczy. Pole summary ma najwyżej 400 znaków (dłuższe jest przycinane "
    "z wielokropkiem …). REFLECTION: payload pominięty lub {}. "
    'RELATIONSHIP_DELTA payload: {"target_key":"<dokładny klucz węzła Agent z kontekstu, bez a:>",'
    '"trust_delta":-1..1,"affinity_delta":-1..1,"reason":"<tekst <=400 znaków>"}. '
    'TASK_CREATION payload: {"title":"<krótki tytuł, max 80>",'
    '"assignee":"<agent z kontekstu, np. a:agent_0001>","priority":0-10,'
    '"due_tick":<bieżący tick + 1..' + S2_TICKS_PER_DAY_SENTINEL + ">}; co najwyżej jedno otwarte "
    "zadanie narratora na agenta."
)


def render_s2_contract_hint(ticks_per_day: int) -> str:
    """Render the S2 contract hint for a configured day length (sentinel substitution)."""
    return S2_CONTRACT_HINT_TEMPLATE.replace(S2_TICKS_PER_DAY_SENTINEL, str(ticks_per_day))


# --------------------------------------------------------------------------- Context prompt

CONTEXT_SECTION_ORDER = (
    "AGENT",
    "PYTANIA",
    "RELACJE",
    "PRAWDA",
    "PRZEKONANIA",
    "ZADANIA",
    "DOSTĘPNE",
    "ZDARZENIA",
)

SECTION_DOSTEPNE = "DOSTĘPNE"
AFFORDANCE_LEGEND = (
    "LEGENDA: DOSTĘPNE = akcje oferowane teraz z danych swiata (PRZEDMIOT/AGENT/ZADANIE); "
    "MOVE_TO korzysta z wyjsc w MIEJSCE; INTENT sluzy do czasownika z tabeli synonimow "
    "(akcje typowane sa pierwsze, jedna akcja na ture); "
    "PROPOSE_PARTNERSHIP/ACCEPT_PARTNERSHIP/DECLINE_PARTNERSHIP to czasowniki zalotow, "
    "a PARTNER to relacja partnerstwa (|partner = aktywny partner, |propozycja = oczekujaca "
    "propozycja)"
)
LEGEND_PRAWDA = "LEGENDA: PRAWDA = fakty obiektywne swiata"
LEGEND_PRZEKONANIA = "LEGENDA: PRZEKONANIA = to, co agent wie lub przypuszcza (moze byc falszywe)"
TASK_RULE_LINE = (
    "ZASADA: BEGIN_TASK tylko dla zadan ze statusem open; in_progress => kontynuuj, "
    "COMPLETE_TASK albo WAIT (nie zaczynaj ponownie)."
)
TASK_CONDITION_LABEL_MET = "SPEŁNIONY"
TASK_CONDITION_LABEL_UNMET = "NIESPEŁNIONY"
TASK_CONDITION_LABEL_UNKNOWN = "NIEZNANY"
TASK_CONDITION_TEMPLATE = "warunek: %(condition)s — %(label)s"
DAY_HEADER_TEMPLATE = "DZIEN %(day)s | faza=%(phase)s | godzina=%(hour)s | noc=%(night)s"
QUESTION_LINE_TEMPLATE = 'PYTANIE od %(asker_ref)s (czeka na odpowiedź): "%(text)s"'
LOCATION_MISSING_LINE = "LOKALIZACJA l:?|wspolobecni=-"
LOCATION_LINE_TEMPLATE = "LOKALIZACJA l:%(location)s|wspolobecni=%(companions)s"
WORLD_EVENT_LINE_TEMPLATE = 'ZDARZ t=%(tick)s %(key_bit)sswiat: "%(summary)s"'

S2_CONTEXT_KEY_GROUPS: tuple[tuple[str, str], ...] = (
    ("Agent", "AGENT"),
    ("Location", "MIEJSCE"),
    ("Item", "PRZEDMIOT"),
    ("Fact", "FAKT"),
    ("Task", "ZADANIE"),
    ("Event", "ZDARZENIE"),
)
S2_CONTEXT_HEADER = (
    'KONTRAKT S2 (obowiazuje w tej turze; payload tylko wewnatrz klucza "payload"; '
    "System2Proposal odrzuca nieznane pola najwyzszego poziomu):"
)
S2_CONTEXT_KINDS_RULE = (
    "KONTRAKT S2 kind: REFLECTION | RELATIONSHIP_DELTA | TASK_CREATION; "
    "REFLECTION = wewnetrzne podsumowanie bez zmiany swiata; "
    "RELATIONSHIP_DELTA = aktualizacja zaufania/cieplosci biezacego agenta wobec innego Agenta "
    "z tego kontekstu; TASK_CREATION = zadanie narratora dla Agenta; "
    "TRUTH_FACT i akcje agenta (ACTION/SPEAK/MOVE/WAIT/TASK) sa zabronione."
)
S2_CONTEXT_SCOPE_TEMPLATE = (
    'KONTRAKT S2 scope: wymagane scope="AGENT"; agent_id musi byc dokladnym kluczem '
    'wezla biezacego agenta (bez prefiksu "a:"): %(agent_key)s; scope="WORLD" i '
    'kind="GLOBAL_EVENT" sa odrzucane (E_UNSUPPORTED_KIND).'
)
S2_CONTEXT_RELATIONSHIP_TEMPLATE = (
    'KONTRAKT S2 payload RELATIONSHIP_DELTA: {"target_key":"<dokladny klucz wezla Agent '
    'z tego kontekstu, BEZ prefiksu a:>","trust_delta":<-1..1 liczba>, '
    '"affinity_delta":<-1..1 liczba>,"reason":"<tekst <=400 znakow>"}; target_key to '
    "inny Agent obecny w snapshocie (walidator nie usuwa prefiksu a:). RELATIONSHIP_DELTA "
    "zmienia relacje biezacego agenta wobec target_key; uzyj go, gdy ta relacja sie zmienila."
)
S2_CONTEXT_TASK_TEMPLATE = (
    'KONTRAKT S2 payload TASK_CREATION: {"title":"<tekst <=80 znakow>", '
    '"assignee":"<klucz wezla Agent>","priority":<int 0..10>,"due_tick":'
    "<int %(due_low)s..%(due_high)s>}; due_tick w zakresie %(due_low)s..%(due_high)s "
    "(tick %(tick)s + 1..%(ticks_per_day)s); co najwyzej jedno otwarte zadanie narratora "
    "na assignee."
)
S2_CONTEXT_REFLECTION_RULE = (
    "KONTRAKT S2 payload REFLECTION: payload pominiety lub {}; liczy sie tylko summary "
    "(<=400 znakow, dluzsze jest przycinane z wielokropkiem)."
)
S2_CONTEXT_EVIDENCE_RULE = (
    "KONTRAKT S2 evidence_keys: opcjonalne (puste dozwolone); kazdy podany klucz musi byc "
    "dokladnym kluczem wezla obecnego w tym snapshocie S2 (bez prefiksow a:/i:/l:) i wybrany "
    'wylacznie z listy "KONTRAKT S2 klucze ..." ponizej albo z pola key= na linii ZDARZ, '
    "inaczej odrzucenie E_EVIDENCE_UNRESOLVED."
)
S2_CONTEXT_KEYS_HEADER_TEMPLATE = (
    "KONTRAKT S2 klucze dowodowe w tym kontekscie (biezacy agent key=%(agent_key)s):"
)
S2_CONTEXT_KEYS_GROUP_TEMPLATE = "KONTRAKT S2 klucze %(group)s: %(keys)s"
S2_CONTEXT_KEYS_OMITTED_TEMPLATE = (
    "KONTRAKT S2 klucze +%(omitted)s wiecej (klucze nadal widoczne na swoich liniach)."
)

# --------------------------------------------------------------------------- Domain vocabulary

MA_DLUG = "MA_DŁUG"
PREDICATES_PL = (MA_DLUG, "PRACUJE_W", "LUBI", "UKRYWA", "ZNA_SIE_Z")
# D93-D4: CALLS is an observer->target directional name-claim edge, traversed outward only.
# D99: PARTNER is the symmetric partnership edge, traversed like KNOWS (not directional).
HOP1_TYPES = (
    f"LOCATED_IN|KNOWS|KNOWS_ABOUT|ASSIGNED_TO|PARTICIPATED_IN|OWNS|{MA_DLUG}|CALLS|PARTNER"
)
PLACEHOLDER_UNKNOWN_AGENT = "nieznajomy"

# Diacritic-stripping lookup tables (storage keeps canonical diacritics; lookup is ASCII).
PREDICATE_DIACRITICS_TO_UPPER = {
    "ą": "A",
    "ć": "C",
    "ę": "E",
    "ł": "L",
    "ń": "N",
    "ó": "O",
    "ś": "S",
    "ź": "Z",
    "ż": "Z",
    "Ą": "A",
    "Ć": "C",
    "Ę": "E",
    "Ł": "L",
    "Ń": "N",
    "Ó": "O",
    "Ś": "S",
    "Ź": "Z",
    "Ż": "Z",
}
POLISH_DIACRITICS_ASCII = {
    "ą": "a",
    "ć": "c",
    "ę": "e",
    "ł": "l",
    "ń": "n",
    "ó": "o",
    "ś": "s",
    "ź": "z",
    "ż": "z",
    "Ą": "A",
    "Ć": "C",
    "Ę": "E",
    "Ł": "L",
    "Ń": "N",
    "Ó": "O",
    "Ś": "S",
    "Ź": "Z",
    "Ż": "Z",
}

QUESTION_TOKENS: frozenset[str] = frozenset(
    {
        "czy",
        "dlaczego",
        "gdzie",
        "ile",
        "jaka",
        "jakie",
        "jaki",
        "kiedy",
        "kto",
        "odpowiedz",
        "podaj",
        "pokaż",
        "powiedz",
        "wyjaśnij",
    }
)
QUESTION_PREDICATE_RULE = "'?' or a token in QUESTION_TOKENS (lexical proxy, not comprehension)"

DAY_PHASES = ("rano", "poludnie", "wieczor", "noc")
# D93-D4.4: stored task titles carry no true agent name (display names resolve per observer).
DAILY_TALK_TITLE_TEMPLATE = "Porozmawiaj z kimś"
DAILY_VISIT_TITLE_TEMPLATE = "Odwiedź %(target)s"

ROUTINE_KINDS = ("rest", "keep", "drift", "tend")

# --------------------------------------------------------------------------- Narrative summaries

TASK_OUTCOME_LABELS = {
    "SUCCESS": "ukończone pomyślnie",
    "PARTIAL": "ukończone częściowo",
    "FAILED": "niepowodzenie",
}
TASK_OUTCOME_DEFAULT_LABEL = "zakończone"
DEFAULT_TASK_TITLE = "bez tytułu"
DEFAULT_MOVE_ORIGIN = ""

# D93-D4.4: stored summaries carry no true person name; actor/target keys on the Event render
# through the observer's own name map (claim or placeholder).
EVENT_SUMMARY_TEMPLATES: dict[str, str] = {
    "move_depart": "wyrusza do %(destination)s",
    "move_depart_route": "wyrusza z %(origin_name)s do %(destination_name)s: %(route_text)s",
    "improv": "%(what)s",
    "wait": "czeka",
    "give_transfer": "przekazuje %(object_name)s",
    "give_settle_debt": "przekazuje %(object_name)s jako rozliczenie długu",
    "drop": "upuszcza %(object_name)s",
    "use": "używa %(object_name)s",
    "pay_gold": "płaci %(amount)s grzywien",
    "courtship_propose": "składa propozycję partnerstwa",
    "courtship_accept": "zawiera partnerstwo",
    "courtship_decline": "odrzuca propozycję partnerstwa",
    "task_complete": "Zadanie: %(outcome_label)s",
    "writer_move": "wyrusza do %(to_label)s",
    "writer_arrive": "przybywa do %(to_label)s",
    "writer_pay_gold": "płaci %(amount)s grzywien",
    "arrival": "przybywa do %(to_label)s: %(route_text)s",
    "player_action_rationale": "player action",
    "player_message_rationale": "player message",
    "default_task_title": "zadanie",
}

VALIDATOR_TASK_CONDITION_UNMET_TEMPLATE = (
    "warunek zadania niespełniony: %(condition)s — NIESPEŁNIONY"
)

MOCK_DIALOGUE_GREETING = "Dobry wieczór."
MOCK_RATIONALE_WAIT = "obserwuje"
MOCK_RATIONALE_GREET = "wita"
BENCH_VECTOR_QUERY = "dług obowiązek praca"

__all__ = [
    "AFFORDANCE_LEGEND",
    "BENCH_VECTOR_QUERY",
    "CONFLICT_REPAIR_NOTE_TEMPLATE",
    "CONTEXT_SECTION_ORDER",
    "DAILY_TALK_TITLE_TEMPLATE",
    "DAILY_VISIT_TITLE_TEMPLATE",
    "DAY_HEADER_TEMPLATE",
    "DAY_PHASES",
    "DEFAULT_MOVE_ORIGIN",
    "DEFAULT_TASK_TITLE",
    "EMPTY_RESPONSE_DETAIL_TEMPLATE",
    "EMPTY_RESPONSE_RETRY_TEMPLATE",
    "EVENT_SUMMARY_TEMPLATES",
    "HOP1_TYPES",
    "LEGEND_PRAWDA",
    "LEGEND_PRZEKONANIA",
    "LOCATION_LINE_TEMPLATE",
    "LOCATION_MISSING_LINE",
    "MA_DLUG",
    "MOCK_DIALOGUE_GREETING",
    "MOCK_RATIONALE_GREET",
    "MOCK_RATIONALE_WAIT",
    "PARSE_FAILURE_DETAIL_TEMPLATE",
    "PLACEHOLDER_UNKNOWN_AGENT",
    "POLISH_DIACRITICS_ASCII",
    "PREDICATES_PL",
    "PREDICATE_DIACRITICS_TO_UPPER",
    "QUESTION_ANSWER_CLAUSE",
    "QUESTION_LINE_TEMPLATE",
    "QUESTION_PREDICATE_RULE",
    "QUESTION_TOKENS",
    "REPAIR_ATTEMPT_PREFIX_TEMPLATE",
    "REPAIR_DETAIL_TEMPLATE",
    "REPAIR_FIELDS_TEMPLATE",
    "REPEAT_REPAIR_HINT",
    "REPEAT_REPAIR_PROMPT_TEMPLATE",
    "ROUTINE_KINDS",
    "S2_CONTRACT_HINT_TEMPLATE",
    "S2_CONTEXT_EVIDENCE_RULE",
    "S2_CONTEXT_HEADER",
    "S2_CONTEXT_KEYS_GROUP_TEMPLATE",
    "S2_CONTEXT_KEYS_HEADER_TEMPLATE",
    "S2_CONTEXT_KEYS_OMITTED_TEMPLATE",
    "S2_CONTEXT_KEY_GROUPS",
    "S2_CONTEXT_KINDS_RULE",
    "S2_CONTEXT_REFLECTION_RULE",
    "S2_CONTEXT_RELATIONSHIP_TEMPLATE",
    "S2_CONTEXT_SCOPE_TEMPLATE",
    "S2_CONTEXT_TASK_TEMPLATE",
    "S2_SUMMARY_MAX_CHARS",
    "S2_SYSTEM_PROMPT",
    "S2_TICKS_PER_DAY_SENTINEL",
    "SECTION_DOSTEPNE",
    "STRUCTURED_HINT_TEXT",
    "SYSTEM_PROMPT",
    "TASK_CONDITION_LABEL_MET",
    "TASK_CONDITION_LABEL_UNKNOWN",
    "TASK_CONDITION_LABEL_UNMET",
    "TASK_CONDITION_TEMPLATE",
    "TASK_OUTCOME_DEFAULT_LABEL",
    "TASK_OUTCOME_LABELS",
    "TASK_RULE_LINE",
    "TRANSPORT_CAUSE_TEMPLATE",
    "VALIDATOR_TASK_CONDITION_UNMET_TEMPLATE",
    "WORLD_EVENT_LINE_TEMPLATE",
    "bound_s2_summary",
    "render_s2_contract_hint",
]
