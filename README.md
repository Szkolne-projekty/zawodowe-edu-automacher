# Zawodowe.edu.pl AutoMacher

> [!WARNING]
> Wygenerowane przez Gemini 3.1 Pro.

Skrypt automatyzujący proces generowania i rozwiązywania testów próbnych na platformie `zawodowe.edu.pl`. Narzędzie wykorzystuje bibliotekę **Playwright** do emulacji przeglądarki oraz model **Google Gemini (gemini-3.1-flash-lite)** do analizy pytań (również graficznych i wideo) oraz wskazywania poprawnych odpowiedzi.

## Wymagania systemowe

- Python w wersji 3.8 lub nowszej
- Zainstalowane przeglądarki biblioteki Playwright
- Aktywne konto na platformie `zawodowe.edu.pl`
- Klucz API do usług Google Gemini

---

## Instalacja

1. Sklonuj repozytorium lub pobierz pliki projektu.
2. Zainstaluj wymagane pakiety Pythona:

    ```bash
    pip install playwright google-generativeai
    ```

3. Zainstaluj niezbędne zależności przeglądarek Playwright:

    ```bash
    playwright install chromium
    ```

---

## Konfiguracja

Projekt wymaga utworzenia pliku konfiguracyjnego `config.json`. W repozytorium znajduje się szablon `config.json.example`.

1. Skopiuj plik szablonu i zmień jego nazwę na `config.json`:

    ```bash
    cp config.json.example config.json
    ```

2. Otwórz plik `config.json` w edytorze tekstu i uzupełnij wymagane pola.

### Opis pól konfiguracyjnych

- `gemini_api_key`: Twój indywidualny klucz API do usług Google AI.
- `session_id`: Ciasteczko sesyjne potwierdzające Twoje zalogowanie na stronie.
- `exam_count`: Liczba egzaminów, które skrypt ma wykonać sekwencyjnie w jednej pętli.
- `exam.profession`: Identyfikator zawodu ze strony (np. `technik-programista`).
- `exam.qualification`: Kod kwalifikacji do wygenerowania (np. `INF.03`).

---

### Jak uzyskać klucz API Google Gemini

1. Wejdź na stronę [Google AI Studio](https://aistudio.google.com/).
2. Zaloguj się za pomocą swojego konta Google.
3. Kliknij przycisk **Get API key** w lewym górnym rogu.
4. Kliknij **Create API key**, a następnie wybierz lub utwórz nowy projekt Google Cloud.
5. Skopiuj wygenerowany ciąg znaków i wklej go do pliku `config.json` jako wartość pola `gemini_api_key`.

---

### Jak pobrać ciasteczko `sessionid`

1. Otwórz normalną przeglądarkę (np. Chrome, Firefox, Edge) i zaloguj się na swoje konto na stronie [zawodowe.edu.pl](https://zawodowe.edu.pl/).
2. Po pomyślnym zalogowaniu naciśnij klawisz **F12** (lub kliknij prawym przyciskiem myszy w dowolnym miejscu i wybierz **Zbadaj** / **Inspect**), aby otworzyć Narzędzia Deweloperskie.
3. Przejdź do zakładki:
    - **Chrome/Edge**: `Application` (Aplikacja) -> w menu po lewej stronie rozwiń `Cookies` (Ciasteczka) -> wybierz `https://zawodowe.edu.pl`.
    - **Firefox**: `Storage` (Dane witryny) -> rozwiń `Cookies` (Ciasteczka) -> wybierz `https://zawodowe.edu.pl`.
4. Na liście odszukaj ciasteczko o nazwie **`sessionid`**.
5. Skopiuj jego wartość (długi ciąg liter i cyfr).
6. Wklej skopiowaną wartość do pliku `config.json` jako wartość pola `session_id`.

---

## Uruchomienie

Po poprawnym skonfigurowaniu plików `config.json` możesz uruchomić skrypt główny:

```bash
python main.py
```

Skrypt uruchomi okno przeglądarki, zweryfikuje stan sesji, wygeneruje wskazaną liczbę egzaminów i po kolei je rozwiąże, zapisując odpowiedzi na bieżąco. Okno przeglądarki zamknie się automatycznie po zakończeniu całej serii.

## Uwagi eksploatacyjne

- **Wygasanie sesji**: Ciasteczko `sessionid` ma określony czas ważności. Jeśli skrypt zgłosi błąd uwierzytelniania, należy ponownie zalogować się przez przeglądarkę i pobrać nową wartość ciasteczka.
- **Czas oczekiwania (timeouts)**: W skrypcie zastosowano bezpieczne opóźnienia chroniące przed zbyt szybkim wysyłaniem żądań do serwera, co minimalizuje ryzyko zablokowania IP. Nie zaleca się znacznego skracania tych wartości.
