"""Evaluation only. Never imported by retrieval or answering."""
ASSIGNMENT = [
    ("My food reached after an hour, do I get anything for the wait?", "P01"),
    ("How long until the money is back in my bank account after cancelling?", "P02"),
    ("They forgot to include my raita.", "P03"),
    ("The biryani was stone cold and soggy when it arrived.", "P04"),
    ("Amount debited from my UPI but the order did not go through.", "P05"),
    ("Can I pay by cash for a 3000 rupee order?", "P06"),
    ("I changed my mind right after placing the order, any charge?", "P07"),
    ("Can I use two coupons together?", "P08"),
    ("I got a new SIM and need to update my registered number.", "P09"),
    ("The app freezes whenever I open the cart.", "P10"),
    ("Do Gold members get free delivery on small orders?", "P11"),
    ("Nobody solved my issue for three days, who do I talk to?", "P12"),
]

LOCAL_OUT_OF_SCOPE = [
    "Explain the process of photosynthesis.",
    "What is the capital of Japan?",
    "Write a Python program to sort a list of integers.",
]
