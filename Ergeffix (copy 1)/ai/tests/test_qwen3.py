
"""Integration test for the Ergeffix Analyst model."""

from ai.ollama_client import OllamaClient


def main():
    client = OllamaClient()

    prompt = (
        "Reply with ERGEFFIX_ANALYST_CONNECTED. "
        "Do not add any other words."
    )

    print("Testing Ergeffix Analyst...")
    print("Model:", client.model)

    answer = client.ask(prompt)

    print("\nModel response:")
    print(answer)

    # Case-insensitive check; tolerate punctuation and extra whitespace.
    normalized = "".join(
        character
        for character in answer.upper()
        if character.isalnum() or character == "_"
    )

    if "ERGEFFIX_ANALYST_CONNECTED" in normalized:
        print("\nPASS: Ollama client is working.")
    else:
        print("\nFAIL: Expected connection marker was not found.")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
