# Phase 3: Embedding & ChromaDB Retrieval Report

- **Selected Embedding Model:** `chromadb_onnx_all-MiniLM-L6-v2 (384-dim)`
- **Vector Store:** Persistent ChromaDB (`C:\Users\harsh\GeneHealth\backend\chroma_db`)
- **Collection Name:** `genebridge_medical_kb`
- **Source Documents Indexed:** 6
- **Total Chunks Indexed:** 90
- **ChromaDB Vector Count:** 90 (verified deduplicated via `upsert`)

## Representative Retrieval Results Across All 6 Diseases

| Condition | Query | Hits | Top Retrieved Chunk | Similarity |
| :--- | :--- | :---: | :--- | :---: |
| `beta_thalassemia` | How is beta-thalassemia inherited and how is carrier screening done? | 3 | `MP-BETA-THAL__C012` (Pre-Conception Carrier Screening) | 0.7645 |
| `sickle_cell` | What is the difference between sickle cell trait and sickle cell disease? | 3 | `MP-SICKLE-CELL__C006` (Inheritance) | 0.7167 |
| `cystic_fibrosis` | What CFTR screening and diagnostic options exist? | 3 | `MP-CYSTIC-FIBROSIS__C014` (Prenatal Screening vs. Diagnostic Testing) | 0.6462 |
| `huntington_disease` | How does Huntington disease autosomal dominant inheritance work? | 3 | `MP-HUNTINGTON__C005` (Inheritance) | 0.7443 |
| `hemophilia_a` | Why does Hemophilia A affect males differently than female carriers? | 3 | `MP-HEMOPHILIA-A__C014` (Carrier Status) | 0.6114 |
| `duchenne_md` | What are the limitations of Duchenne muscular dystrophy carrier testing? | 3 | `MP-DMD__C015` (Pre-Conception Carrier Screening) | 0.6461 |
