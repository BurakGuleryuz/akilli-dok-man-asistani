from dotenv import load_dotenv
load_dotenv()  # .env dosyasındaki değişkenleri yükle
from google import genai
client=genai.Client()
def cevap_uret(soru:str,baglam_parcalari:list[dict])-> str:
    for parca in baglam_parcalari:
        print(f"Bağlam Parçası:\n{parca['metin']}\n{'metin sonu'}")
    baglam_metni = "\n\n".join([p["metin"] for p in baglam_parcalari])
    prompt=f"""Sadece aşağıda verilen doküman parçalarına dayanarak soruyu cevapla. Eğer dokümanda bilgi yoksa uydurma, bilmediğini söyle.

    Doküman Parçaları:
    {baglam_metni}
    Kullanıcı Sorusu:
    {soru}
"""
    try:
        cevap = client.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
        return cevap.text
    except Exception as e:
        return f"Yapay zeka servisi şu an yanıt veremiyor: {e}"