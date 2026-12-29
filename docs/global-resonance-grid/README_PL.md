# KAI256 Global Resonance Grid — v0.2.0

Warstwa koordynacyjna dla wielu niezależnych projekcji. Łączy ich wyniki we wspólnym raporcie, ale ich nie uśrednia, nie głosuje, nie wylicza globalnego confidence i nie rozstrzyga, która projekcja jest „prawdziwa”.

**Zestawiamy. Nie uśredniamy. Pokazujemy wzorce, rozbieżności, luki i pochodzenie.**

## Co wnosi v0.2.0

- Zachowuje osobne wyniki, wersje, statusy epistemiczne, unknowns i warnings modułów.
- Buduje `DivergenceCandidate` tylko dla tego samego podmiotu i jawnie zgodnego klucza porównania.
- Pomija w porównaniach `UNKNOWN`, `UNRESOLVED` i `comparable=False`.
- Nie parsuje tekstu jako liczby i nie zgaduje jednostek; `1` i `1.0` są równoważne, ale `True` i `1` nie.
- Dodaje `ResonanceSignal`: wspólny identyfikator dowodu, wspólny podmiot i jawny typ sygnału dla tego samego podmiotu.
- Nie uznaje współdzielonego dowodu za niezależne potwierdzenie.
- Ogranicza liczbę adapterów i budżet analizy rozbieżności; nie obcina po cichu wyników.
- Obsługuje timeout oczekiwania na adapter, bramkę decyzji i scheduler.
- Blokuje planowanie bez jawnej autoryzacji; planowanie nie jest wykonaniem.
- Zwraca wersjonowany raport przez `to_dict()` i `to_json()`.

## Uruchomienie

```bash
python -m py_compile global_resonance_grid.py tests/test_global_resonance_grid.py
python -m unittest discover -s tests -v
python global_resonance_grid.py
```

## Ważne ograniczenia

Timeout nie zabija działającego wątku Pythona. Worker może nadal działać w tle; dla niezaufanych adapterów potrzebna jest izolacja procesowa. `max_observations` jest budżetem analizy rozbieżności, a nie twardym limitem pamięci przed ingestią. Adaptery Continuity i MPPE są przetestowane kontraktowo na doubles, nie end-to-end. PIF, AI Glasses, Free Will, Mathematical DJ, KaiOperator, PIGI i Global Pattern Observatory nie są w tej wersji zintegrowane live.

Pełny opis odpowiedzialności, rozmieszczenia architektonicznego, modelu danych, statusów i ograniczeń znajduje się w `SPEC_PL.md`.

## Bootstrap integracyjny projektu

Uruchomienie przykładowego raportu z adapterami projektu:

```python
from tools.grg_project_integrations import build_project_grid, project_required_modules
from global_resonance_grid import AnalysisContext

grid = build_project_grid()
context = AnalysisContext(
    case_id="case-001", snapshot_id="snapshot-001", scope="project-audit",
    required_modules=project_required_modules(),
)
report = grid.run(context)
print(report.to_json())
```

Dane wejściowe dla silników przekazuje się jawnie w `AnalysisContext.inputs`: `continuity.records`, `mppe.engine` + `mppe.requests`, `ai_glasses.engine`, `humanity_lens.engine` + `humanity_lens.claims`, `observatory.batch`. Brak wejścia pozostaje UNKNOWN. Observatory batch nie pobiera danych samodzielnie.
