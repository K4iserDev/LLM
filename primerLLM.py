from transformers import AutoTokenizer, AutoModelForCausalLM

eredu_izena = "Qwen/Qwen2.5-0.5B-Instruct"
#eredu_izena = "HiTZ/Latxa-Qwen3.5-4B"

tokenizer = AutoTokenizer.from_pretrained(eredu_izena)
model = AutoModelForCausalLM.from_pretrained(
    eredu_izena,
    dtype="auto", # ereduaren jatorrizko zehaztasuna
    device_map="auto" # GPU / CPU automatikoki
)


sarrera_testua = input(">>")
mezuak = []

while sarrera_testua != "exit":

    mezuak.append({"role": "user", "content": sarrera_testua})

    sarrera = tokenizer.apply_chat_template(
        mezuak, 
        add_generation_prompt=True, # laguntzailearen txanda
        return_tensors="pt", 
        return_dict=True
        ).to(model.device)

    irteera = model.generate(**sarrera, max_new_tokens=200)
    luzera = sarrera["input_ids"].shape[-1]
    erantzuna = tokenizer.decode(irteera[0][luzera:], skip_special_tokens=True)
    mezuak.append({"role": "assistant", "content": erantzuna})
    print(erantzuna)
    sarrera_testua = input(">>")