from transformers import pipeline

sortzailea = pipeline(
"text-generation",
model="Qwen/Qwen2.5-0.5B-Instruct",
device_map="auto" # GPU badago, hura erabili
)
mezuak = [{"role": "user", "content": "Zer da Python hiru esalditan?"}]
irteera = sortzailea(mezuak, max_new_tokens=200)
print("\n")
print(irteera[0]["generated_text"][-1]["content"])