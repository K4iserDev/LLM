from transformers import AutoTokenizer, AutoModelForCausalLM
from transformers import TextStreamer

eredu_izena = "Qwen/Qwen2.5-0.5B-Instruct"
eredu_izena = "HiTZ/Latxa-Qwen3.5-2B"
eredu_izena = "HiTZ/Latxa-Qwen3.5-4B"

tokenizer = AutoTokenizer.from_pretrained(eredu_izena)
model = AutoModelForCausalLM.from_pretrained(
        eredu_izena,
        dtype="auto", # ereduaren jatorrizko zehaztasuna
        device_map="auto" # GPU / CPU automatikoki
        )

textStreamer = TextStreamer(tokenizer, 
                        skip_prompt=True, 
                        skip_special_tokens=True)

sarrera_testua = ""
mezuak = [{"role" : "system", "content": "Matematika laguntzaile bat zara. "
"Bakarrik erantzun True edo False, ematen dizudan zenbakia lehena den ala ez. "
"Ez duzu azalpenik emango."}]

print(mezuak)

while sarrera_testua != "exit":

    sarrera_testua = input(">>")
    mezuak = [{"role" : "system", "content": "Matematika laguntzaile bat zara. "
"Bakarrik erantzun True edo False, ematen dizudan zenbakia bikoitia den ala ez. "
"Ez duzu azalpenik emango."}]
    mezuak.append({"role": "user", "content": sarrera_testua})


    sarrera = tokenizer.apply_chat_template(
        mezuak, 
        add_generation_prompt=True, # laguntzailearen txanda
        return_tensors="pt", 
        enable_thinking=False,
        return_dict=True
        ).to(model.device)

    irteera = model.generate(**sarrera, max_new_tokens=400, 
                             #streamer = textStreamer,
                             eos_token_id=[tokenizer.convert_tokens_to_ids("<|im_end|>"),
                                           tokenizer.eos_token_id],
                            pad_token_id=tokenizer.eos_token_id,
                            )

    luzera = sarrera["input_ids"].shape[-1]
    erantzuna = tokenizer.decode(irteera[0][luzera:], skip_special_tokens=True)
    #mezuak.append({"role": "assistant", "content": erantzuna})
    print(f"{erantzuna}")
