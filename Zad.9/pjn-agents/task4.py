# Zadanie 1
# Uwaga: zadanie może być wykonane na przeróżne sposoby
# Stwórz Agenta AI, który zapamięta konwersacje - zarówno prompty użytkownika jak i własne odpowiedzi
# Przetestuj na podanej kowersacji

def run():
    import os
    from datetime import datetime
    from zoneinfo import ZoneInfo
    from dotenv import load_dotenv

    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.messages import HumanMessage, AIMessage
    from langchain_core.tools import tool
    from langchain_classic.agents import AgentExecutor, create_openai_tools_agent


    load_dotenv()
    gemini_api_key = os.getenv("GEMINI_API_KEY")

    # Modele Gemini 3 zwracają treść jako listę bloków ({"type": "text", "text": ...}),
    # więc wyciągamy z niej sam tekst
    def as_text(content):
        if isinstance(content, str):
            return content
        return "".join(b.get("text", "") for b in content if isinstance(b, dict))

    # Agent potrzebuje przynajmniej jednego narzędzia - dajemy mu zegar,
    # żeby był prawdziwym agentem (sam decyduje, czy narzędzia użyć)
    @tool("current-time")
    def current_time(timezone: str = "Europe/Warsaw"):
        """
        Return the current date and time in the given IANA time zone (e.g. Europe/Berlin).
        Use this only when the user asks about the current time or date.
        """
        return datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M")

    tools = [current_time]

    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        google_api_key=gemini_api_key,
        temperature=0.3
    )

    # Pamięć = dodatkowy placeholder "chat_history" PRZED aktualnym pytaniem.
    # Trafiają do niego wszystkie poprzednie wiadomości użytkownika i odpowiedzi agenta,
    # więc model przy każdym wywołaniu "widzi" całą dotychczasową rozmowę.
    prompt = ChatPromptTemplate([
        ("system", "You are a helpful AI bot. Your name is Bob. "
                   "Use the conversation history to remember facts the user told you."),
        MessagesPlaceholder("chat_history"),
        ("user", "{question}"),
        MessagesPlaceholder("agent_scratchpad")
    ])

    agent = create_openai_tools_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(agent=agent,
                                   tools=tools,
                                   verbose=True)

    # Nasza pamięć - lista wiadomości (HumanMessage = użytkownik, AIMessage = agent)
    chat_history = []

    # Test rozmowy
    messages = [
        "My name is John",
        "I live in Berlin",
        "Where do I live and what is my name?"
    ]

    for message in messages:
        print(f"\nUser: {message}")
        response = agent_executor.invoke({
            "question": message,
            "chat_history": chat_history
        })
        answer = as_text(response["output"])
        print(f"Bob: {answer}")

        # Zapamiętujemy zarówno prompt użytkownika, jak i własną odpowiedź
        chat_history.append(HumanMessage(content=message))
        chat_history.append(AIMessage(content=answer))

    # Podgląd całej zapamiętanej rozmowy
    print("\n=== Pamięć agenta (chat_history) ===")
    for msg in chat_history:
        role = "User" if isinstance(msg, HumanMessage) else "Bob"
        print(f"{role}: {msg.content}")
