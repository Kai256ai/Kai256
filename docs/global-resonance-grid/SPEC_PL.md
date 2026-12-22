# KAI256 Global Resonance Grid — pełna specyfikacja v0.2.0

## 1. Definicja i cel

Global Resonance Grid (GRG) jest modularną warstwą koordynacyjną dla wielu projekcji. Zestawia wyniki różnych silników i modeli w jednym kontekście, zachowując ich pochodzenie, wersję, status epistemiczny, ograniczenia, braki, ostrzeżenia i rozbieżności.

**Zestawiamy. Nie uśredniamy. Pokazujemy wzorce.** GRG nie rozstrzyga, która projekcja jest „prawdą”. Nie tworzy wspólnego score, średniej, rankingu wiarygodności ani głosowania większościowego. Zgodność nie jest dowodem prawdy; rozbieżność nie jest automatycznie błędem.

## 2. Miejsce w architekturze KAI256

GRG znajduje się nad niezależnymi silnikami analitycznymi jako warstwa relacji i koordynacji. Nie przejmuje ich danych źródłowych ani logiki domenowej.

```text
ŹRÓDŁA / DANE PUBLICZNE / DANE DOZWOLONE / DANE ZA ZGODĄ
                         │
       Global Pattern Observatory (osobny obszar; brak konektora w v0.2)
                         │
        ┌────────────────┼────────────────────┐
        │                │                    │
       PIF        Continuity & Integrity     MPPE
   przepływy i      pochodzenie, historia   porównanie
   zdarzenia        i ciągłość              projekcji
        │                │                    │
        └────────────────┼────────────────────┘
                         │
                    AI Glasses
             perspektywy / konflikty / luki
                         │
                         ▼
              GLOBAL RESONANCE GRID
       relacje • wzorce • rozbieżności • unknowns
                         │
              ┌──────────┴──────────┐
              │                     │
        Free Will / Agency      PIGI / prezentacja
        osobna bramka decyzji   mapa i interfejs
              │
       SchedulerPort / Mathematical DJ / Allocator
       planowanie zasobów — tylko po jawnej autoryzacji
```

Diagram pokazuje **docelowe role logiczne**, a nie deklarację, że wszystkie połączenia istnieją. Status integracji dla v0.2.0 znajduje się w sekcji 11.

### Odpowiedzialności silników

- **PIF**: własny graf zdarzeń, przepływów, deklaracji, wykonania i konsekwencji. GRG nie tworzy drugiego grafu PIF.
- **Continuity & Integrity**: pochodzenie, chronologia, replikacja, zmiany, cykle życia i kontekst deklaracji.
- **MPPE**: porównywanie projekcji i relacji według własnego kontraktu.
- **AI Glasses / MSMPP**: wieloperspektywiczna percepcja, nakładki, konflikty i jawne niepewności.
- **GRG**: relacje pomiędzy wynikami tych silników; zachowanie różnic i statusów.
- **Free Will / Agency**: osobna bramka polityki decyzji. GRG nie podejmuje decyzji za moduł.
- **Mathematical DJ / Allocator**: planowanie czasu i zasobów przez osobny port planisty. GRG nie jest schedulerem.
- **PIGI**: warstwa prezentacji raportu, nie silnik ustalania prawdy.
- **Global Pattern Observatory**: odrębny obszar pozyskiwania/obserwacji źródeł; GRG v0.2.0 nie jest crawlerem ani obserwatorium.

## 3. Niezmienniki epistemiczne

- `AGREEMENT != TRUTH` — zgodność projekcji nie dowodzi prawdy.
- `DISAGREEMENT != ERROR` — różnica nie jest automatycznie błędem.
- `UNKNOWN != FALSE` — niewiedza nie jest zaprzeczeniem.
- `MISSING != ABSENT` — brak rekordu nie dowodzi nieobecności zdarzenia.
- `SHARED EVIDENCE != INDEPENDENT CORROBORATION` — wspólny identyfikator może oznaczać kopię lub wspólną linię pochodzenia.
- `CAPABILITY != AUTHORIZATION` — możliwość techniczna nie jest zgodą.
- `PLANNING != EXECUTION` — plan nie jest wykonaniem.
- Projekcja pozostaje przypisana do `module_id` i wersji modułu.
- Brak lub błąd jednego modułu nie unieważnia wyników pozostałych.
- Nie ma agregacji do jednej wartości, głosowania, rankingu wiarygodności ani automatycznego rozstrzygnięcia.
- GRG nie wnioskuje o intencji, motywacji, tożsamości, charakterze ani cechach psychologicznych.
- Korelacja lub współwystępowanie nie jest przyczynowością.

## 4. Model danych

### `AnalysisContext`

Identyfikuje `case_id`, `snapshot_id` i `scope`; przekazuje jawne `inputs`, `required_modules` oraz `planning_requested`. Wejścia mogą zawierać obiekty runtime przekazywane adapterom. GRG nie pobiera samodzielnie danych z sieci ani z zewnętrznych kont.

### `ModuleOutput`

Zawiera `module_id`, `version`, `status`, `signals`, `observations`, `evidence_ids`, `unknowns`, `warnings` i `metadata`. Obserwacje w wyniku muszą wskazywać ten sam `module_id`. Każdy wynik jest zachowany oddzielnie.

### `Observation`

Zawiera identyfikator, moduł, jawny `subject_id`, `comparison_key`, wartość, `epistemic_status`, identyfikatory dowodów i `comparable`.

`comparison_key` jest kontraktem adaptera. Powinien kodować wszystkie warunki potrzebne do sensownego porównania, np. znaczenie twierdzenia, zakres/populację, okno czasu, jednostkę i definicję pomiaru. GRG nie zgaduje brakujących wymiarów ani nie konwertuje jednostek.

Dozwolone statusy epistemiczne: `OBSERVED`, `DOCUMENTED`, `RECONSTRUCTED`, `INTERPRETATION`, `INFERRED`, `HYPOTHESIS`, `SIMULATED`, `UNKNOWN`, `UNRESOLVED`.

### `DivergenceCandidate`

Powstaje, gdy co najmniej dwa różne moduły dostarczają różne wartości dla tego samego `subject_id` i identycznego, jawnego `comparison_key`, a obserwacje są porównywalne i nie mają statusu `UNKNOWN` ani `UNRESOLVED`. Wszystkie obserwacje pozostają w kandydacie. GRG nie wybiera zwycięskiej projekcji, nie wyjaśnia przyczyny i nie klasyfikuje prawdziwości.

Porównanie wartości jest celowo wąskie:
- `1` i `1.0` są równoważne liczbowo;
- `bool` nie jest traktowany jak liczba;
- tekst `"1"` nie jest parsowany do liczby;
- jednostki nie są automatycznie przeliczane;
- `comparable=False`, `UNKNOWN` i `UNRESOLVED` nie tworzą rozbieżności.

### `ResonanceSignal`

Jawna relacja pomiędzy wynikami co najmniej dwóch modułów. To kandydat wzorca do dalszego oglądu, nie werdykt:

- `EVIDENCE_COOCCURRENCE`: ten sam `evidence_id` pojawia się w wielu modułach. Może oznaczać wspólną linię pochodzenia, współdzielony snapshot lub kopiowanie.
- `SHARED_SUBJECT`: ten sam jawny `subject_id` pojawia się w obserwacjach wielu modułów. Nie oznacza zgodności.
- `SIGNAL_TYPE_CLUSTER`: ten sam jawny `signal_type` występuje dla tego samego `subject_id` w wielu modułach. Nie dowodzi, że moduły używają identycznej semantyki.

GRG pokazuje relację, identyfikatory modułów i dostępne identyfikatory dowodów. Nie dopisuje niezależności źródeł, której nie wykazano.

## 5. Adaptery i granice integracji

`ModuleAdapter` udostępnia `module_id`, `version` i `analyze(context) -> ModuleOutput`. Adapter tłumaczy rzeczywiste API własnego silnika na kontrakt GRG. Nie wolno zgadywać nazw metod ani struktur danych niepotwierdzonych w kodzie źródłowym.

`CallableModuleAdapter` jest jawnym mostem dla modułów, których API nie ma jeszcze ustalonego adaptera. `ContinuityIntegrityAdapter` i `MPPEAdapter` mają określone wejścia opisane w kodzie. Ich testy kontraktowe korzystają z kontrolowanych doubles; nie są testami end-to-end.

## 6. Przebieg wykonania

1. Przyjęcie i walidacja `AnalysisContext` oraz konfiguracji.
2. Rejestracja adapterów z unikalnym `module_id` i limitem `max_modules`.
3. Uruchomienie adapterów w deterministycznej kolejności po `module_id`.
4. Walidacja typu i tożsamości każdego `ModuleOutput`.
5. Błąd adaptera lub timeout jest zapisany jako `ERROR`; pozostałe projekcje nadal są zbierane.
6. Brak wymaganego adaptera jest oznaczony `NOT_CONFIGURED`, nie jako negatywny wynik.
7. Agregacja warnings oraz osobne oznaczenie brakujących i błędnych wymaganych modułów.
8. Budowa kandydatów rozbieżności, o ile budżet obserwacji nie został przekroczony.
9. Budowa jawnych `ResonanceSignal`.
10. Opcjonalne przekazanie wyników do wstrzykniętego `DecisionGate`.
11. Opcjonalne planowanie przez `SchedulerPort`, wyłącznie po spełnieniu jawnych warunków.
12. Zwrócenie wersjonowanego `GlobalReport` z `to_dict()` i `to_json()`.

## 7. Limity, timeout i status raportu

Domyślna konfiguracja: `timeout_seconds=30`, `max_modules=32`, `max_observations=10000`.

`max_observations` jest budżetem analizy rozbieżności, a nie twardym limitem pamięci wejściowej: adapter tworzy `ModuleOutput` przed przekazaniem go do GRG. Po przekroczeniu limitu GRG zachowuje pełne wyniki modułów, oznacza raport jako `INCOMPLETE` i pomija analizę rozbieżności — bez cichego obcinania projekcji.

Timeout ogranicza czas oczekiwania na adapter, bramkę decyzji lub scheduler. Python nie pozwala bezpiecznie zakończyć dowolnego działającego wątku. Przekroczony worker może nadal działać w tle. Ograniczenie liczby workerów zmniejsza ryzyko kumulacji, ale nie zapewnia izolacji. Dla niezaufanych adapterów wymagany jest osobny proces i kontrolowane IPC.

Statusy przebiegu: `COMPLETE`, `INCOMPLETE`, `PARTIAL_ERROR`. Statusy modułów: `COMPLETE`, `INCOMPLETE`, `UNKNOWN`, `ERROR`, `NOT_CONFIGURED`.

## 8. Decyzje i planowanie

`DecisionGate` jest osobnym, wstrzykiwanym protokołem. GRG nie podejmuje decyzji. `UNDECIDED`, `REFUSE`, `DEFER`, `STOP`, `NO_OUTPUT` i `CLARIFY` nie mogą autoryzować planowania.

Planowanie wymaga jednocześnie `planning_requested=True`, jawnego `planning_authorized=True` z poprawnej decyzji oraz skonfigurowanego schedulera. Scheduler zwraca wyłącznie `SchedulerResult`; GRG nie ma interfejsu wykonania zewnętrznego.

Status `FEASIBLE` wymaga podania `verification_method`, ale sama nazwa metody nie jest niezależnym dowodem poprawności ani certyfikatem prawdy. `FEASIBLE`, `INFEASIBLE` i `UNKNOWN` pozostają odrębnymi stanami.

## 9. Navigator / Allocator / Mathematical DJ

Research Iteration 003 opisuje trzy uzupełniające się role: Navigator odpowiada na WHAT, Allocator na HOW, Mathematical DJ na WHEN & WITH WHAT. Cztery Decks i SHUFFLE opisują dynamiczną klasyfikację zadań, reorganizację zależności i zasobów oraz przestrzeń kreatywnej eksploracji.

To odrębne mechanizmy planowania i eksploracji, a nie funkcje GRG. W v0.2.0 GRG ich nie implementuje i nie traktuje prototypu Mathematical DJ jako autorytatywnego schedulera. W przyszłości może przyjąć ich wyniki przez jawne adaptery lub `SchedulerPort`, po osobnej walidacji.

## 10. Raport i serializacja

`GlobalReport` zachowuje:
- schemat i wersję GRG;
- identyfikatory sprawy i snapshotu;
- czas utworzenia raportu;
- wszystkie wyniki modułów i ich wersje;
- moduły brakujące i moduły zakończone błędem;
- kandydatów rozbieżności i sygnały relacyjne;
- decyzję i status planowania;
- warnings oraz jawne ograniczenia.

Raport JSON jest deterministycznie serializowany w zakresie uporządkowania kluczy i wyników modułów. Czas utworzenia jest zmienny. Raport nie jest trwałym magazynem ani podpisanym, niezmiennym rejestrem.

## 11. Status integracji w v0.2.0

| Moduł / obszar | Status |
|---|---|
| Continuity & Integrity v0.4.0 | Adapter istnieje; kontrakt sprawdzony na test double |
| MPPE v0.4.3 | Adapter istnieje; kontrakt sprawdzony na test double |
| PIF | Brak integracji; dostępny generyczny kontrakt callable |
| Humanity Lens v0.4.0 | Adapter live; test integracyjny z rzeczywistym HumanityTimeline |
| AI Glasses / MSMPP v0.4.0 | Adapter live; test integracyjny z rzeczywistym AIGlasses |
| HunterPiggy | Adapter kontraktowy; pipeline wstrzykiwany z osobnego repo; test z syntetycznym kontraktem, nie E2E |
| Free Will / Agency | Protokół `DecisionGate`; brak integracji live |
| Mathematical DJ / Allocator | `SchedulerPort`; brak podłączenia jako autorytatywny scheduler |
| KaiOperator | Brak integracji; aktualny szkielet nie ma rejestru modułów |
| Global Pattern Observatory | Brak konektora, crawlera i ingestii w tym pakiecie |
| AI Response Framing | Adapter live; strukturalny zapis kolejności, salience, kwalifikacji, jawnych różnic względem baseline i skutków downstream; bez automatycznego parsowania surowego tekstu |\n| PIGI | Read-only view-model adapter dla `GlobalReport`; brak integracji z konkretnym UI/runtime PIGI |

## 12. Prezentacja PIGI i framing odpowiedzi AI\n\n`AIResponseFramingAdapter` przekazuje do GRG ustrukturyzowany artefakt odpowiedzi. Kolejność i salience są danymi wejściowymi, a nie wynikiem automatycznej analizy tekstu. Różnice/pominięcia wymagają jawnego `comparison_baseline_ref`; skutki downstream zachowują status epistemiczny i referencje dowodowe. Adapter nie wnioskuje o intencji ani motywacji autora odpowiedzi.\n\n`PIGIPresentationAdapter.present(GlobalReport)` tworzy wersjonowany model widoku z wynikami modułów, sygnałami, rozbieżnościami, brakami, ostrzeżeniami, decyzją i planowaniem. Jest read-only: nie wylicza score, rankingu ani rozstrzygnięcia prawdy. Nie jest jeszcze podłączony do konkretnego frontendu PIGI.\n\n## 13. Poza zakresem

GRG v0.2.0 nie zapewnia trwałego magazynu, crawlera, uwierzytelniania źródeł, kontroli dostępu, retencji, usuwania danych, mechanizmu zgód, inferencji intencji, przyczynowości, rankingu wiarygodności, konsensusu, oceny prawdziwości ani wykonywania działań zewnętrznych.

## 14. Testy i reprodukowalność

Testy v0.2.0 obejmują zachowanie projekcji bez uśredniania, ochronę UNKNOWN/UNRESOLVED, limity, timeout adaptera/bramki/schedulera, błędne identyfikatory modułów, sygnały relacyjne, rozbieżności, serializację i blokadę planowania bez autoryzacji.

Uruchomienie:

```bash
python -m py_compile global_resonance_grid.py tests/test_global_resonance_grid.py
python -m unittest discover -s tests -v
python global_resonance_grid.py
```

Testy zgodności z v0.1.0 uruchomiono oddzielnie z poprzednim zestawem testów. Wyniki i ograniczenia są zapisane w `verification.json`.