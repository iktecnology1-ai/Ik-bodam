from bodam.assistant import BodamAssistant


def main():
    assistant = BodamAssistant()
    print("\nBODAM 10.6 | Python + C++")
    print("Console edition. Type 'exit' to quit.\n")
    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBODAM: Goodbye.")
            break
        if message.lower() in {"exit", "quit"}:
            print("BODAM: Goodbye.")
            break
        if not message:
            continue
        try:
            print("BODAM:", assistant.reply(message), "\n")
        except Exception as exc:
            print("BODAM: Error:", exc, "\n")


if __name__ == "__main__":
    main()
