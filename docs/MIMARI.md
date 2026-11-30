# Yazılım Mimarisi — Akademik Uzmanlık Ağı

BTÜ Bilgisayar Mühendisliği 2026-2027 Python Programlama Dönem Projesi.
Bilgisayar Mühendisliği (CS/CENG) akademisyenlerinin çalışma alanlarını OpenAlex ve bölüm web sayfalarından toplayıp **kendi graf yapımızla** modelleyen uygulama.

## 1. Katmanlı mimari

```mermaid
flowchart TD
    subgraph UI["Arayüz Katmanı (src/ui)"]
        CLI["cli.py - Komut satırı menüsü"]
        ST["streamlit_app.py - Bonus"]
    end
    APP["app.py - AppContext (facade)"]
    subgraph AN["Analiz Katmanı (src/analysis)"]
        Q["queries.py - QueryService (10 sorgu)"]
        SIM["similarity.py - Jaccard / Cosine"]
        PERF["performance.py - Benchmark"]
        BON["community.py / area_hierarchy.py - Bonus"]
    end
    subgraph GR["Graf Katmanı (src/graph)"]
        G["graph.py - Graph sınıfı"]
        B["builders.py - 4 graf"]
        ALG["algorithms.py - BFS / derece / bileşen"]
    end
    subgraph DL["Veri Katmanı (src/data_layer)"]
        L["loader.py - okuma + doğrulama"]
        C["cleaner.py - normalizasyon"]
        S["storage.py - JSON / CSV yazma"]
    end
    subgraph CO["Veri Toplama (src/collectors)"]
        P["pipeline.py"]
        OA["openalex_client.py + openalex_collector.py"]
        WS["web_scraper.py - BS4 / Selenium"]
    end
    VIS["visualization - Matplotlib / NetworkX / pyvis"]
    M["models - Academic / University / ResearchArea"]
    FILES[("data/processed/academics.json + .csv")]

    CLI --> APP
    ST --> APP
    APP --> L
    APP --> B
    APP --> Q
    Q --> ALG
    Q --> SIM
    B --> G
    ALG --> G
    PERF --> SIM
    CLI --> VIS
    VIS --> G
    P --> WS
    P --> OA
    P --> C
    P --> S
    S --> FILES
    FILES --> L
    M -.-> CO
    M -.-> DL
    M -.-> AN
```

**Temel kurallar**
- Üst katman alt katmanı çağırır, tersi olmaz. Arayüz yalnızca `QueryService` ile konuşur.
- Veri toplama (çevrimiçi, bir kez çalışır) ile analiz (çevrimdışı, her açılışta çalışır) birbirinden **ayrıdır**; aralarındaki tek bağ `academics.json/csv` dosyasıdır.
- Graflar **kendi `Graph` sınıfımızla** kurulur. NetworkX yalnızca çizim ve topluluk tespiti (bonus) için `Graph.to_networkx()` ile kullanılır.

## 2. Klasör yapısı

```text
Python-Programlama-Donem-Projesi/
├── main.py                       # Giriş noktası: menu | collect | benchmark | visualize | gui
├── requirements.txt
├── .env.example                  # OPENALEX_MAILTO, OPENALEX_API_KEY
├── data/
│   ├── universities.json         # 30+ üniversite: OpenAlex ID, bölüm URL, CSS seçiciler
│   ├── area_synonyms.json        # Alan eş anlamlıları (normalizasyon)
│   ├── area_hierarchy.json       # (Bonus) alan üst-alt ilişkisi
│   ├── raw/                      # Üniversite bazlı ham çıktılar (git'e eklenmez)
│   └── processed/                # TESLİM VERİSİ: academics.json + academics.csv
├── output/
│   ├── figures/                  # PNG çizimler
│   ├── interactive/              # pyvis HTML (bonus)
│   └── reports/                  # benchmark_results.csv, load_report.txt
├── src/
│   ├── config.py                 # Tüm sabitler ve yollar
│   ├── app.py                    # AppContext: yükle → graf kur → QueryService
│   ├── models/                   # academic.py, university.py, research_area.py
│   ├── collectors/               # base_collector, openalex_client, openalex_collector, web_scraper, pipeline
│   ├── data_layer/               # loader (4.1), cleaner, storage
│   ├── graph/                    # graph (kendi yapımız), builders (4 graf), algorithms
│   ├── analysis/                 # similarity, queries (4.2), performance (4.4), community*, area_hierarchy*
│   ├── visualization/            # static_plots (4.5), interactive*
│   ├── ui/                       # cli (4.6), formatters, streamlit_app*
│   └── utils/                    # exceptions, logger, text_utils
├── tests/                        # pytest + fixtures/sample_academics.json
└── docs/MIMARI.md                # Bu doküman
```
`*` = bonus

## 3. Veri toplama akışı

```mermaid
sequenceDiagram
    participant P as CollectionPipeline
    participant W as WebScraper
    participant O as OpenAlexCollector
    participant C as DataCleaner
    participant S as storage
    loop Her üniversite (universities.json)
        P->>W: collect(university) - ad, unvan, anahtar kelime
        W-->>P: Academic listesi
        P->>O: enrich(academic) - OpenAlex'te ad+kurum ile ara
        O-->>P: topics / keywords eklenmiş Academic
        Note over P,O: Web sayfası yoksa O.collect(university) ile doğrudan OpenAlex
        P->>P: save_raw(data/raw/universite.json)
    end
    P->>C: clean_all - normalizasyon + tekrar birleştirme
    P->>S: save_all - academics.json + academics.csv
```

**Gizlilik:** Yalnızca ad, unvan, birim ve çalışma alanları toplanır. E-posta, telefon, fotoğraf **alınmaz**.

## 4. Veri formatı

```json
{
  "id": "A5023888391",
  "name": "Ayşe Yılmaz",
  "title": "Prof. Dr.",
  "university": "Bursa Teknik Üniversitesi",
  "department": "Bilgisayar Mühendisliği",
  "areas": ["Computer Vision", "Machine Learning"],
  "openalex_id": "A5023888391",
  "sources": ["web", "openalex"]
}
```
CSV'de çoklu değerler `;` ile ayrılır: `Computer Vision;Machine Learning`.

## 5. Graf tasarımı

`Graph` = yönsüz, ağırlıklı, komşuluk sözlüğü: `dict[düğüm, dict[komşu, ağırlık]]`.
Düğüm kimlikleri türe göre önek alır: `A:` akademisyen, `F:` alan, `U:` üniversite (isim çakışmasını önler).

| Graf | Düğümler | Kenar | Ağırlık | Oluşturucu |
|---|---|---|---|---|
| Akademisyen–Alan | Akademisyen + Alan | Hoca → alanı | yok | `build_academic_area_graph` |
| Akademisyen Benzerlik | Akademisyen | ≥1 ortak alan | Jaccard | `build_academic_similarity_graph` |
| Alan | Alan | Aynı hocada birlikte | birlikte görülme | `build_area_graph` |
| Üniversite–Alan | Üniversite + Alan | Üniversite → alan | hoca sayısı | `build_university_area_graph` |

## 6. Gereksinim → modül eşlemesi

| Ödev maddesi | Modül |
|---|---|
| Veri toplama (OpenAlex + scraping, 30+ üniversite) | `collectors/*`, `data/universities.json` |
| JSON + CSV | `data_layer/storage.py` |
| 4.1 Okuma + hatalı satır raporu | `data_layer/loader.py` (`LoadReport`) |
| OOP modelleme | `models/*`, `BaseCollector` kalıtımı |
| Kendi graf yapısı | `graph/graph.py` |
| 4 graf | `graph/builders.py` |
| 4.2 / 1–10 sorgular | `analysis/queries.py` (`QueryService`) |
| BFS, derece, bileşen | `graph/algorithms.py` |
| Jaccard / benzerlik | `analysis/similarity.py` |
| 4.4 Performans (brute force vs inverted index) | `analysis/performance.py` |
| 4.5 Görselleştirme (genel + alt graf) | `visualization/static_plots.py` |
| 4.6 CLI menü + hata yönetimi | `ui/cli.py`, `utils/exceptions.py` |
| Bonus: pyvis | `visualization/interactive.py` |
| Bonus: Streamlit | `ui/streamlit_app.py` |
| Bonus: Topluluk tespiti | `analysis/community.py` |
| Bonus: Alan hiyerarşisi | `analysis/area_hierarchy.py`, `data/area_hierarchy.json` |

## 7. Hata yönetimi

Tüm özel hatalar `ProjectError`'dan türer (`utils/exceptions.py`). `QueryService` bulunamayan girdiler için `AcademicNotFoundError` vb. fırlatır (benzer ad önerileriyle); `CLIApp._safe_call` bunları yakalar ve anlaşılır mesaj gösterir — program çökmez.

## 8. Önerilen geliştirme sırası

1. `models` + `utils` (temel taşlar)
2. `data_layer` + test verisiyle `tests/test_data_layer.py`
3. `graph/graph.py` → `builders.py` → `algorithms.py` (+ testler)
4. `analysis/similarity.py` → `queries.py`
5. `ui/cli.py` + `app.py` (test verisiyle uçtan uca çalışan uygulama)
6. `collectors` ile gerçek veriyi topla (paralel yürütülebilir)
7. `performance.py` + `visualization`
8. Bonuslar

## 9. Örnek görev dağılımı (3 kişi)

| Üye | Sorumluluk |
|---|---|
| 1 | Veri toplama ve temizleme: `collectors/*`, `data_layer/cleaner.py`, `universities.json` |
| 2 | Graf ve algoritmalar: `graph/*`, `analysis/similarity.py`, `analysis/performance.py` |
| 3 | Sorgular, arayüz, görselleştirme: `analysis/queries.py`, `ui/*`, `visualization/*` |

Ortak: `models`, `data_layer/loader.py`, testler, rapor.
