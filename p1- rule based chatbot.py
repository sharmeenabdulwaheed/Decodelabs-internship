# ============================================================
# DecodeLabs | Batch 2026 | Artificial Intelligence
# Project 1: Rule-Based AI Chatbot
# Architecture: IPO Model (Input → Process → Output)
# ============================================================

# ── KNOWLEDGE BASE (Dictionary / Hash Map) ──────────────────
# O(1) lookup vs O(n) if-elif ladder
responses = {
    # Greetings
    "hello":        "Hello! I'm DecoBot 🤖. How can I assist you today?",
    "hi":           "Hi there! Welcome to DecodeLabs. What can I do for you?",
    "hey":          "Hey! Great to see you. Ask me anything!",

    # Identity
    "who are you":  "I'm DecoBot, a rule-based AI chatbot built at DecodeLabs.",
    "what are you": "I'm a deterministic logic engine — pure if-else, zero hallucinations!",

    # About DecodeLabs
    "what is decodelabs": "DecodeLabs is an AI training organisation that helps interns build real-world AI projects.",
    "about decodelabs":   "DecodeLabs runs industrial AI training programs. Visit www.decodelabs.tech for more info.",

    # Project info
    "what is this project": "This is Project 1: a Rule-Based AI Chatbot. It uses control flow and dictionary lookups to respond intelligently.",
    "what is project 1":    "Project 1 is your foundation milestone — build a chatbot using loops, sanitization, and a dictionary knowledge base.",

    # AI concepts
    "what is ai":           "Artificial Intelligence is the simulation of human intelligence by machines using logic, data, and algorithms.",
    "what is rule based ai":"Rule-based AI uses explicit if-else logic to make decisions — fully transparent and deterministic.",
    "what is an llm":       "An LLM (Large Language Model) is a probabilistic AI trained on massive text data. It's powerful but can hallucinate.",
    "what is a chatbot":    "A chatbot is a program that simulates conversation with users, either via rules or machine learning.",

    # Help
    "help":   "You can ask me about: AI, DecodeLabs, this project, or just say hello. Type 'exit' to quit.",
    "commands": "Try: hello | who are you | what is ai | what is project 1 | help | exit",

    # Farewells
    "bye":       "Goodbye! Keep building. 🚀",
    "goodbye":   "See you next time! Stay curious.",
    "thank you": "You're welcome! Happy to help.",
    "thanks":    "Anytime! That's what I'm here for.",
}

# ── DISPLAY: Startup Banner ──────────────────────────────────
def print_banner():
    print("=" * 55)
    print("  DecodeLabs | Batch 2026 | AI Project 1")
    print("  Rule-Based Chatbot  🤖  |  The Logic Engine")
    print("=" * 55)
    print("  Type 'help' to see what I can do.")
    print("  Type 'exit' or 'quit' to end the session.")
    print("=" * 55)
    print()

# ── PHASE 1: INPUT SANITIZATION ─────────────────────────────
def get_clean_input():
    raw_input_text = input("You: ")
    clean_input = raw_input_text.lower().strip()  # Normalize case & whitespace
    return clean_input

# ── PHASE 2: PROCESS — Intent Matching ──────────────────────
def get_response(user_input):
    # O(1) dictionary lookup with fallback (The .get() Method)
    return responses.get(user_input, "I don't understand that yet. Try typing 'help' for options.")

# ── PHASE 3: OUTPUT — Response Generation ───────────────────
def display_response(reply):
    print(f"DecoBot: {reply}")
    print()

# ── HEARTBEAT: The Infinite Loop ────────────────────────────
def run_chatbot():
    print_banner()

    while True:                          # Continuous loop — stays alive until kill command
        user_input = get_clean_input()

        # EXIT STRATEGY — Clean break command
        if user_input in ("exit", "quit", "bye", "goodbye"):
            farewell = responses.get(user_input, "Goodbye! See you next time. 🚀")
            display_response(farewell)
            break                        # Kill command — terminates the loop

        # Guard: ignore empty input
        if not user_input:
            continue

        # Get and display response
        reply = get_response(user_input)
        display_response(reply)

# ── ENTRY POINT ──────────────────────────────────────────────
if __name__ == "__main__":
    run_chatbot()