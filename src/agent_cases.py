"""Supplied Part E inputs for tests and reproducible report replay only."""
TRANSCRIPT = [
    "Hi, I am Aarav from Pune.",
    "My order ORD000266 was very late.",
    "Will I get any compensation for it?",
    "Also what is the refund timeline for UPI?",
    "Can I use two promo codes next time?",
    "How do I change my registered mobile number?",
    "Do Gold members get free delivery?",
    "The app freezes on the cart page.",
    "What is the cancellation fee after the restaurant accepts?",
    "Is Cash on Delivery allowed for a 2500 rupee order?",
    "Remind me which order I complained about and what is my name?",
    "What did I ask earlier about changing my number?",
]
DELIVERIES = [
    ("ORD000266", 30, 134, 104, 100),
    ("ORD000047", 41, 99, 58, 50),
    ("ORD000009", 37, 67, 30, 50),
    ("ORD000001", 31, 60, 29, 0),
    ("ORD000002", 29, 37, 8, 0),
]
SCENARIOS = [f"Check delay compensation for {case[0]}" for case in DELIVERIES] + [
    "ORD999999", "ORD00026", "How long does a card refund take?"
]
