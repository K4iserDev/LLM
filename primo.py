from openai import OpenAI

client = OpenAI(base_url="http://localhost:11434/v1", api_key="ollama")

def zenbaki_lehena(client, modelo, zenbakia):

    messages = [{"role": "system", 
                 "content": "Tell me if the number is prime or not. "
                 "Only answer True or False, nothing more."},
                  {"role": "user", "content": f"Is {zenbakia} a prime number?"}]
    
    response = client.chat.completions.create(
        model=modelo,
        messages=messages
    )

    erantzuna = response.choices[0].message.content.strip()
    #return erantzuna=="True"
    if erantzuna=="True":
        return True
    else:
        return False

print(zenbaki_lehena(client, "mistral", 7)) 
print(zenbaki_lehena(client, "mistral", 13)) 
print(zenbaki_lehena(client, "mistral", 14)) 