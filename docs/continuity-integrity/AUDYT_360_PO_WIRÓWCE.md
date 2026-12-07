# KAI256 Continuity & Integrity Signals — synteza 360° po wirówce

## 1. Status rundy

- Materiał wejściowy: raport z Areny zawierający audyt K1–K17, kompletny samodzielny moduł v0.3 i zestaw testów.
- Przegląd kodu: wykonany przez uruchomienie kodu i testów wyodrębnionych z dostarczonego pliku.
- `py_compile`: PASS.
- Testy wersji Arena v0.3: **45/45 PASS**.
- Demo v0.3: uruchomione; zwróciło trzy oczekiwane sygnały.
- Wersja skonsolidowana 0.4.0: **56/56 PASS**, `py_compile` PASS, demo PASS.
- Środowisko testowe: Python 3.13.5. Python 3.10 nie został uruchomiony bezpośrednio; kompatybilność jest zaprojektowana, ale niezweryfikowana runtime'owo na 3.10.

To są rzeczywiste wyniki uruchomienia w tym środowisku, nie deklaracja modelu.

## 2. Co przyjmujemy z Areny i wcześniejszych przeglądów

Przyjmujemy:
- jeden spójny kontrakt konfiguracji i API zamiast sklejania niekompatybilnych łatek;
- mixed execution status jako jawny sygnał częściowej rozbieżności;
- jawne czyszczenie treści jako zdarzenie;
- grupowanie wspólnego lineage zamiast eksplozji sygnałów per para;
- jawny `lineage_status` przy powtórzeniach;
- normalizację statusów i walidację rodzaju rekordu;
- transytywne sprawdzanie konfliktów chronologii;
- iteracyjne SCC/Tarjan dla cykli;
- ograniczenie sygnału braku śladu wykonania do deklaracji statusów zakończenia;
- konfigurację szumotwórczego `ORIGIN_NOT_RECORDED`.

Nie przyjmujemy:
- `MULTIPLE_INDEPENDENT_ORIGINS` wyprowadzane z różnych nazw źródeł;
- traktowania różnych kont/publisherów jako niezależnych źródeł;
- traktowania wspólnego zadeklarowanego lineage jako potwierdzenia treści;
- automatycznego rozstrzygania prawdziwości lub fałszywości.

## 3. Nasze poprawki po dodatkowym audycie

### 3.1. Cykle życia publikacji

Wersja Arena wybierała pierwszą publikację i pierwsze późniejsze usunięcie. To nie opisywało poprawnie sekwencji:
`PUBLISHED → REMOVED → PUBLISHED → REMOVED`.

W 0.4.0 każde zamknięte zdarzeniami `PUBLISHED`/`REMOVED` okno jest osobnym epizodem. Kolejna publikacja po usunięciu rozpoczyna nowy epizod. Dodatkowe publikacje przed usunięciem są zachowane jako zdarzenia w tym samym epizodzie. Usunięcie bez wcześniejszej niezamkniętej publikacji daje ostrzeżenie, a nie wymyślony cykl życia.

### 3.2. Nakładające się okna powtórzeń

Greedy clustering mógł pominąć drugie, nakładające się okno spełniające próg. W 0.4.0 emitowane są maksymalne kwalifikujące się okna czasowe. Dwa nakładające się okna pozostają dwoma sygnałami, ponieważ opisują dwa różne zakresy obserwacji. Nie łączymy ich w jedną grupę, której cała rozpiętość przekraczałaby zadane okno.

### 3.3. Rozdzielenie korzenia znanego i nierozwiązanego

Tekstowy marker `unresolved:<id>` mógł kolidować z legalnym `evidence_id` o takiej samej nazwie. Korzenie są teraz reprezentowane wewnętrznie jako typowane pary: `(record, id)` lub `(unresolved, id)`.

Dodatkowo wspólna referencja do brakującego rodzica nie jest raportowana jako znany wspólny root. Pozostaje `LINEAGE_GAP`; sygnał powtórzenia podaje `PARTIAL_LINEAGE_RECORDED` i osobno `shared_unresolved_parent_ids`.

### 3.4. Neutralny kontekst deklaracji

Status `PLANNED` lub `CANCELLED` bez śladu wykonania nie generuje alarmu o braku wykonania, ale nie znika z raportu. Nowe `declaration_context` zachowuje dla każdej deklaracji status zadeklarowany, stan śladu, status porównania, zaobserwowane statusy oraz identyfikatory dowodów. `NO_EXECUTION_RECORD` i `NOT_COMPARABLE` są obserwacjami, nie oceną.

### 3.5. Test JSON

Poprawiono test, który wcześniej wykonywał niepotrzebne `run(...) and ...` i w praktyce serializował pusty analyzer. Test nadal sprawdza poprawny schemat i `claim_allowed: false`, ale bez mylącej konstrukcji.

## 4. Wnioski semantyczne

1. **Proweniencja, lineage i źródło to różne pola.** Nazwa publishera nie dowodzi pochodzenia. Zadeklarowany rodzic opisuje relację lineage, ale nie uwierzytelnia źródła.
2. **Powtórzenie nie jest potwierdzeniem.** Powtórzenie z brakiem lineage oznacza `NO_LINEAGE_RECORDED`, nie niezależność. Powtórzenie ze wspólnym znanym rootem oznacza `SHARED_ROOT_DECLARED`, nie corroboration.
3. **Brak śladu nie jest dowodem braku zdarzenia.** Raport mówi `UNOBSERVED` w analizowanym zbiorze.
4. **Treść i wykonanie to dwa różne strumienie ciągłości.** Rewizja/usunięcie treści nie jest tym samym co deklaracja wykonania bez śladu lub mieszane statusy wykonania.
5. **Czas jest relacją zapisaną w danych.** Konflikt chronologii jest obserwacją względem zadeklarowanego lineage; nie wyjaśnia przyczyny.
6. **Cykl jest właściwością zadeklarowanego grafu.** Nie jest dowodem manipulacji ani fałszu.
7. **Brak rekordu, brak lineage i brak pochodzenia muszą pozostać odrębnymi stanami.** Nie wolno ich sprowadzać do jednej etykiety.

## 5. Zakres, którego celowo nie dopisujemy

- Nie dodajemy `MULTIPLE_INDEPENDENT_ORIGINS`. Nie mamy kontraktu danych, który pozwalałby nawet odróżnić zadeklarowane grupy pochodzenia od uwierzytelnionych źródeł. Nawet późniejsze `origin_group` byłoby deklaracją, nie dowodem niezależności.
- Nie piszemy adaptera PASS IT FORWARD bez odczytania rzeczywistego schematu PIF.
- Nie piszemy adaptera MPPE bez ustalenia dokładnego kontraktu wejścia/wyjścia.
- Nie twierdzimy, że moduł buduje graf globalny, pobiera dane lub weryfikuje źródła. To warstwa sygnałów nad jawnie dostarczonymi rekordami.

## 6. Status końcowy

**0.4.0 — skonsolidowany kandydat, testy lokalne zaliczone.**

Nie jest to jeszcze integracja ekosystemowa ani wdrożenie produkcyjne. Następny etap powinien zacząć się od przypięcia wersji i schematów PIF/MPPE, mapowania pól bez utraty provenance oraz testów kontraktowych adapterów. Dopiero potem można oceniać przepływ end-to-end.