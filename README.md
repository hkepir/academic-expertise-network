# Python-Programlama-Donem-Projesi

**Akademik Uzmanlık Ağı** — Bilgisayar Mühendisliği (CS/CENG) akademisyenlerinin çalışma alanlarına göre graf ile modellenmesi.
BTÜ Bilgisayar Mühendisliği 2026-2027 Python Programlama Dönem Projesi.

Mimari ayrıntılar için: [docs/MIMARI.md](docs/MIMARI.md)

## Kurulum

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env         # OPENALEX_MAILTO değerini doldurun
```

## Kullanım

```bash
python main.py              # Giriş ekranı: aşağıdaki komutlar numarayla (parametreler sorulur) veya yazılarak seçilir
python main.py menu         # Komut satırı sorgu menüsü (16 sorgu)
python main.py collect      # OpenAlex + web scraping ile veri topla (--limit N, --no-web, --resume)
python main.py benchmark    # Benzerlik performans testi (--repeat N)
python main.py visualize    # Genel ağ görselleri, PNG (--graph akademisyen-alan|benzerlik|alan|universite-alan|hepsi, --max-nodes N)
python main.py gui          # (Bonus) Streamlit arayüzü
pytest                      # Testler
```

Görseller `output/figures`, raporlar `output/reports` altına kaydedilir. CLI sorgu menüsündeki 13. seçenek grafları
terminalde metin olarak gösterir; 16. seçenek etkileşimli grafı (HTML) tarayıcıda açar.

## Proje yapısı

```text
main.py              Giriş noktası
src/models/          Academic, University, ResearchArea
src/collectors/      OpenAlex istemcisi, web scraper, toplama pipeline'ı
src/data_layer/      JSON/CSV okuma-doğrulama, temizleme, kaydetme
src/graph/           Kendi Graph sınıfımız, 4 graf, BFS/derece/bileşen
src/analysis/        Benzerlik, 10 sorgu, performans, bonus analizler
src/visualization/   Matplotlib/NetworkX çizimleri, pyvis
src/ui/              CLI menü, Streamlit
data/                Üniversite listesi, eş anlamlılar, toplanan veri
output/              Görseller ve raporlar
tests/               pytest testleri
```
