# Zadanie 2
# 1) Załaduj klucz Gemini API key
# 2) Stwórz funkcję wiki-search, która przyjmuje temat zapytania i zwraca krótki opis z wikipedii
# 3) Tworzymy Agenta LangChain sugerowany model="gemini-2.5-flash"
#    (u nas gemini-3.5-flash-lite - 2.5-flash nie jest już dostępny dla nowych kluczy, patrz README)
# 4) Agent korzysta z narzędzia jeśli nie zna odpowiedzi
# 5) Agent zwraca odpwiedź

def run():
    import os
    import wikipedia
    from dotenv import load_dotenv

    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.tools import tool
    from langchain_classic.agents import AgentExecutor, create_openai_tools_agent


    # 1) Klucz Gemini z pliku .env
    load_dotenv()
    gemini_api_key = os.getenv("GEMINI_API_KEY")

    wikipedia.set_lang("en")

    # Modele Gemini 3 zwracają treść jako listę bloków ({"type": "text", "text": ...}),
    # więc wyciągamy z niej sam tekst
    def as_text(content):
        if isinstance(content, str):
            return content
        return "".join(b.get("text", "") for b in content if isinstance(b, dict))

    # 2) Narzędzie wiki-search: temat -> krótki opis (kilka zdań) z Wikipedii
    @tool("wiki-search")
    def wiki_search(topic: str):
        """
        Search Wikipedia for a topic and return a short description of it.
        Use this when the user asks about a person, place, thing or concept
        and you are not sure about the facts.
        """
        print(f"[wiki-search] Szukam w Wikipedii: {topic}")
        try:
            return wikipedia.summary(topic, sentences=3, auto_suggest=False)
        except wikipedia.exceptions.DisambiguationError as e:
            # Temat wieloznaczny - bierzemy pierwszą propozycję
            return wikipedia.summary(e.options[0], sentences=3, auto_suggest=False)
        except wikipedia.exceptions.PageError:
            # Brak dokładnej strony - pozwalamy Wikipedii zasugerować tytuł
            try:
                return wikipedia.summary(topic, sentences=3, auto_suggest=True)
            except Exception:
                return f"No Wikipedia article found for '{topic}'."

    tools = [wiki_search]

    # 3) Agent LangChain (gemini-3.5-flash-lite)
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        google_api_key=gemini_api_key,
        temperature=0.3
    )

    # 4) W prompcie mówimy agentowi, kiedy ma sięgać po narzędzie
    prompt = ChatPromptTemplate([
        ("system", "You are a helpful AI bot. Your name is Bob. "
                   "You have a wiki-search tool. When the user asks for information about a topic "
                   "and you don't know the answer for sure, use wiki-search and base your answer on its result. "
                   "If the request is not a question about a topic (e.g. a reminder), do not use wiki-search - "
                   "just answer briefly and honestly about what you can do."),
        ("user", "{question}"),
        MessagesPlaceholder("agent_scratchpad")
    ])

    agent = create_openai_tools_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(agent=agent,
                                   tools=tools,
                                   verbose=True)

    user_inputs = [
        "Remind me to buy milk",
        "Tell me about Python programming",
        "Tell me about the Eiffel Tower"
    ]

    # 5) Agent zwraca odpowiedź na każde polecenie
    for user_input in user_inputs:
        print(f"\nUser: {user_input}")
        response = agent_executor.invoke({"question": user_input})
        print(f"Bob: {as_text(response['output'])}")
