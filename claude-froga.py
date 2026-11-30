from openai import OpenAI
import os

import os
client = OpenAI(base_url="https://api.anthropic.com/v1/", api_key=os.getenv("ANTHROPIC_API_KEY"))

messages = [{"role": "system", "content": "Euskarazko laguntzailea zara."},]


sarrera_testua = input(">> ")

while sarrera_testua != "exit":
    messages.append({"role": "user", "content": sarrera_testua})


    response = client.chat.completions.create(
        model="claude-haiku-5-5",
        messages=messages,
        stream=True
    )
    erantzuna = ""
    for chunk in response:
        delta = chunk.choices[0].delta.content or ""
        #if delta:  # the first and last chunks can be None
        print(delta, end="", flush=True)
        erantzuna += delta
    print()

    messages.append({"role": "assistant", "content": erantzuna})
    print(f"Erantzuna: {erantzuna}")
    sarrera_testua = input(">> ")

#pkill -9 -f ollama-froga.py      # kills the suspended copies
#sudo systemctl restart ollama    # frees the stuck request