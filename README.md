# Academic Expertise Network (Akademik Uzmanlık Ağı)

Models Computer Engineering (CS/CENG) academics at Turkish universities as graphs based on their research areas.
Term project for the Python Programming course, Bursa Technical University (BTÜ) Computer Engineering, 2026.

## Features

- **Data collection:** staff lists scraped from department web pages (requests + BeautifulSoup; Selenium supported
  for JavaScript-rendered pages) and enriched with research topics from the OpenAlex API. The data is cleaned,
  normalized and stored as JSON and CSV.
- **Own graph class** (undirected, optionally weighted) with four graphs built from the same data:

  | Graph | Nodes | Edge | Weight |
  |---|---|---|---|
  | Academic–Area | academics, areas | academic works in the area | – |
  | Academic Similarity | academics | at least one shared area | Jaccard similarity |
  | Area | areas | two areas listed by the same academic | co-occurrence count |
  | University–Area | universities, areas | the university's academics work in the area | number of academics |

- **Queries and algorithms:** academics in an area, areas of an academic, academics of a university; shortest path
  between two academics (BFS); most central academics and areas (degree); connected components; 5 most similar
  academics; strongest areas of each university; similar universities; cross-university collaboration suggestions;
  rare areas; advisor recommendation (optionally filtered by university).
- **Performance:** similarity is computed in two ways, brute force over all pairs and an inverted index
  (area → academics), and both are timed with the `time` module.
- **Visualization:** NetworkX + Matplotlib overview (node size by degree) and neighborhood subgraphs of a selected
  academic, area or university.
- **Bonus:** interactive graph (pyvis), Streamlit GUI, community detection (Louvain / greedy modularity) and an area
  hierarchy used in advisor recommendation.

Dataset at the time of writing: 702 academics, 31 universities, 385 research areas.

## Setup

```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env         # fill in OPENALEX_MAILTO (and OPENALEX_API_KEY if you have one)
```

Tested with Python 3.13.

## Usage

```bash
python main.py              # Start screen: choose a command by number (options are asked) or type it
python main.py menu         # Command-line query menu (16 options)
python main.py collect      # Collect data from OpenAlex + web pages (--limit N, --no-web, --resume)
python main.py benchmark    # Similarity performance test (--repeat N)
python main.py visualize    # Overview images as PNG (--graph akademisyen-alan|benzerlik|alan|universite-alan|hepsi, --max-nodes N)
python main.py gui          # (Bonus) Streamlit interface
pytest                      # Tests
```

Images are saved to `output/figures` and reports to `output/reports`. Menu option 13 shows the graphs as text in
the terminal; option 16 opens the interactive graph (HTML) in the browser.

## Project structure

```text
main.py              Entry point (start screen and commands)
src/models/          Academic, University, ResearchArea
src/collectors/      OpenAlex client, web scraper, collection pipeline
src/data_layer/      JSON/CSV loading and validation, cleaning, saving
src/graph/           Own Graph class, the four graphs, BFS / degree / components
src/analysis/        Similarity, the 10 queries, performance, bonus analyses
src/visualization/   Matplotlib/NetworkX drawings, pyvis
src/ui/              CLI menu, Streamlit
data/                University list and scraper settings, area synonyms and hierarchy, collected data
output/              Images and reports
tests/               pytest tests
```

## Data and privacy

Only public information is collected: name, title, department and research areas. E-mail addresses, phone numbers
and photos are not collected.

Some department pages block automated requests or load their staff list with JavaScript. For those universities
only OpenAlex data is used, so titles and departments are missing. OpenAlex now requires a free API key for paging,
so `collect` needs `OPENALEX_API_KEY` for large institutions.

## Team

Group project by Hilal Kepir, Yasemin Korkmaz and Mahmut Donalı.
