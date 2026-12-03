# Ćwiczenia 09 — Agenci AI (LangChain + Gemini)

Rozwiązanie zadań z paczki `pjn-agents.zip`. Kod jest w folderze [`pjn-agents/`](pjn-agents/), a zrzuty ekranu i pełne wydruki z uruchomienia w [`wyniki/`](wyniki/).

## Uruchomienie

```bash
cd pjn-agents
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
echo "GEMINI_API_KEY=twój_klucz" > .env    # plik .env jest w .gitignore
python main.py --task 1                     # numery 1–6
```

## Zmiany względem paczki od prowadzącego

Model `gemini-2.5-flash`, użyty w paczce, nie jest już dostępny dla nowych kluczy API. API zwraca błąd:

> `404 This model models/gemini-2.5-flash is no longer available to new users. Please update your code to use models/gemini-3.5-flash-lite`

Modele Gemini 3.x wymagają przy wywoływaniu narzędzi przekazywania `thought_signature`. Starsza biblioteka `langchain-google-genai 2.1.x` (z LangChain 0.3) tego nie obsługuje. Dlatego:

| Co | Było | Jest |
|---|---|---|
| model | `gemini-2.5-flash` | `gemini-3.5-flash-lite` |
| biblioteki | `langchain 0.3`, `langchain-google-genai 2.1.8` | `langchain-core 1.9`, `langchain-classic 1.1`, `langchain-google-genai 4.5.4` |
| import agenta | `from langchain.agents import AgentExecutor, create_openai_tools_agent` | `from langchain_classic.agents import ...` (to samo API) |
| import `tool` | `from langchain.tools import tool` | `from langchain_core.tools import tool` |

W LangChain 1.x `AgentExecutor` i `create_openai_tools_agent` zostały przeniesione do pakietu `langchain-classic`. Logika przykładów 1–3 się nie zmieniła.

Gemini 3 zwraca odpowiedź jako listę bloków (`[{'type': 'text', 'text': ...}]`), dlatego w zadaniach 4–6 jest mała funkcja `as_text()`, która wyciąga z niej sam tekst. Ostrzeżenie `UserWarning ... temperature will be ignored` widoczne na zrzutach jest niegroźne: ten model ma stałe parametry próbkowania.

## Zadania

### Przykłady 1–3 (od prowadzącego, tylko uruchomione)
- **task1**: łańcuch `prompt | llm | StrOutputParser()`. Bob, mistrz jajecznicy, odpowiada na pytanie. [zrzut](wyniki/task1.png) · [wydruk](wyniki/task1.txt)
- **task2**: pierwszy agent z narzędziami `task-tool` i `call-tool`. Na „Call my mom” agent wywołuje `call-tool`. [zrzut](wyniki/task2.png) · [wydruk](wyniki/task2.txt)
- **task3**: narzędzia z argumentami. Na „Play Despacito” agent wywołuje `play-music` z `{'song': 'Despacito'}` i odczytuje zwrócony komunikat. [zrzut](wyniki/task3.png) · [wydruk](wyniki/task3.txt)

### Zadanie 1 — agent z pamięcią ([task4.py](pjn-agents/task4.py))
Prompt ma dodatkowy `MessagesPlaceholder("chat_history")`. Po każdej wymianie do listy dopisywane są `HumanMessage` (prompt użytkownika) i `AIMessage` (odpowiedź agenta), a przy kolejnym wywołaniu agent dostaje całą historię. Agent ma też jedno proste narzędzie (`current-time`), bo `AgentExecutor` potrzebuje narzędzi.

Wynik: na „Where do I live and what is my name?” agent odpowiada **„You live in Berlin, and your name is John!”**. Na końcu wypisywana jest cała zapamiętana rozmowa. [zrzut](wyniki/task4.png) · [wydruk](wyniki/task4.txt)

### Zadanie 2 — narzędzie wiki-search ([task5.py](pjn-agents/task5.py))
Narzędzie `wiki-search` przyjmuje temat i zwraca 3 zdania z Wikipedii (`wikipedia.summary`). Obsługuje też tematy wieloznaczne i brak strony. Prompt systemowy mówi agentowi, żeby sięgał po narzędzie tylko wtedy, gdy nie zna odpowiedzi na pewno, a przy prośbach, które nie są pytaniem o temat, nie używał go wcale.

Wynik: „Remind me to buy milk” — bez narzędzia, agent mówi, że nie wyśle przypomnienia. „Python programming” — model odpowiada z własnej wiedzy. „Eiffel Tower” — agent wywołuje `wiki-search` i opiera odpowiedź na wyniku z Wikipedii. [zrzut](wyniki/task5.png) · [wydruk](wyniki/task5.txt)

### Zadanie 3 — streszczanie PDF ([task6.py](pjn-agents/task6.py))
Dwa narzędzia:
- `load-pdf` wczytuje plik przez `PyPDFLoader` i zwraca tekst. Bierze tylko nazwę pliku, więc nie czyta plików spoza folderu zadania.
- `summarize-text` streszcza tekst osobnym łańcuchem z drugim LLM (`prompt | llm | StrOutputParser()`, niższa temperatura).

Wynik: agent sam wywołuje `load-pdf("example.pdf")`, a potem `summarize-text` z wczytanym tekstem. Zwraca 3–4 zdania o „Who Moved My Cheese?”: postacie Sniff, Scurry, Hem i Haw, ser jako metafora celów, nauka radzenia sobie ze zmianą. [zrzut](wyniki/task6.png) · [wydruk](wyniki/task6.txt)
