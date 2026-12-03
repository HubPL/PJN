# Zadanie 3
# Utwórz agenta z dwoma narzędziami dostępnymi:
# - ładowarką pdfów
# - narzędzie do streszcznia tekstów (tu moze być inny llm, dowolnie)
# Agent dostaje pdf (przykłąd w folderze: example.pdf) i zwraca streszczoną wersję użytkownikowi

def run():
    import os
    from pathlib import Path
    from dotenv import load_dotenv

    from langchain_google_genai import ChatGoogleGenerativeAI
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.output_parsers import StrOutputParser
    from langchain_community.document_loaders import PyPDFLoader
    from langchain_core.tools import tool
    from langchain_classic.agents import AgentExecutor, create_openai_tools_agent


    load_dotenv()
    gemini_api_key = os.getenv("GEMINI_API_KEY")

    # Folder z zadaniami - tu leży example.pdf
    base_dir = Path(__file__).parent

    # Modele Gemini 3 zwracają treść jako listę bloków ({"type": "text", "text": ...}),
    # więc wyciągamy z niej sam tekst
    def as_text(content):
        if isinstance(content, str):
            return content
        return "".join(b.get("text", "") for b in content if isinstance(b, dict))

    # Osobny LLM tylko do streszczania (niższa temperatura = bardziej rzeczowo)
    summarizer_llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        google_api_key=gemini_api_key,
        temperature=0.1
    )
    summarize_prompt = ChatPromptTemplate([
        ("system", "You summarize texts. Write a concise summary in 3-5 sentences, "
                   "keeping the key ideas, characters and the main message."),
        ("user", "{text}"),
    ])
    summarize_chain = summarize_prompt | summarizer_llm | StrOutputParser()

    # Narzędzie 1: ładowarka PDF
    @tool("load-pdf")
    def load_pdf(file_name: str):
        """
        Load a PDF file by its file name (e.g. example.pdf) and return its full text.
        """
        # Bierzemy tylko nazwę pliku, żeby agent nie czytał plików spoza folderu zadania
        pdf_path = base_dir / Path(file_name).name
        print(f"[load-pdf] Wczytuję: {pdf_path.name}")
        if not pdf_path.exists():
            return f"File '{file_name}' not found."
        pages = PyPDFLoader(str(pdf_path)).load()
        text = "\n".join(page.page_content for page in pages)
        print(f"[load-pdf] Stron: {len(pages)}, znaków: {len(text)}")
        return text

    # Narzędzie 2: streszczanie tekstu (wewnątrz drugi LLM)
    @tool("summarize-text")
    def summarize_text(text: str):
        """
        Summarize a long text. Pass the full text that should be summarized.
        """
        print(f"[summarize-text] Streszczam tekst ({len(text)} znaków)")
        return summarize_chain.invoke({"text": text})

    tools = [load_pdf, summarize_text]

    # LLM agenta - decyduje, których narzędzi i w jakiej kolejności użyć
    llm = ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        google_api_key=gemini_api_key,
        temperature=0.3
    )

    prompt = ChatPromptTemplate([
        ("system", "You are a helpful AI bot. Your name is Bob. "
                   "To summarize a PDF, first load it with load-pdf, then pass the loaded text "
                   "to summarize-text and return that summary to the user."),
        ("user", "{question}"),
        MessagesPlaceholder("agent_scratchpad")
    ])

    agent = create_openai_tools_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(agent=agent,
                                   tools=tools,
                                   verbose=True)

    user_request = "Please load and summarize the PDF file: example.pdf"

    print(f"User: {user_request}")
    response = agent_executor.invoke({"question": user_request})
    print(f"\nBob: {as_text(response['output'])}")
