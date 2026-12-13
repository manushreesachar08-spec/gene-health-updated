# Phase 2: Medical Knowledge Chunking Report

- **Strategy:** Section-aware hybrid chunking with sentence-boundary splitting and 1-sentence overlap (`max_chars=900`).
- **Source Documents:** 6
- **Total Chunks Generated:** 90
- **Chunk Length Range:** min=150 chars, max=985 chars, avg=525.8 chars
- **Chunks per Disease:** {
  "Beta-Thalassemia": 14,
  "Sickle Cell Disease": 14,
  "Cystic Fibrosis": 15,
  "Huntington Disease": 13,
  "Hemophilia A": 17,
  "Duchenne Muscular Dystrophy": 17
}
- **Provenance Validation:** 100% of chunks carry `chunk_id`, `document_id`, `disease`, `gene`, `inheritance_pattern`, `section_heading`, `source_title`, `source_url`, and `page_or_section`.

## Sample Chunks
### Sample 1: `MP-BETA-THAL__C001` (Beta-Thalassemia — Description)
- **Source:** [MedlinePlus Genetics: Beta thalassemia](https://medlineplus.gov/genetics/condition/beta-thalassemia/)
- **Text:** [Beta-Thalassemia | Gene: HBB | Inheritance: Autosomal Recessive | Section: Description] Beta thalassemia is a blood disorder that reduces the production of hemoglobin . Hemoglobin is the iron-containing protein in red blood cells that carries oxygen to cells throughout the body. In people with beta thalassemia, low le...

### Sample 2: `MP-SICKLE-CELL__C001` (Sickle Cell Disease — Description)
- **Source:** [MedlinePlus Genetics: Sickle cell disease](https://medlineplus.gov/genetics/condition/sickle-cell-disease/)
- **Text:** [Sickle Cell Disease | Gene: HBB | Inheritance: Autosomal Recessive | Section: Description] Sickle cell disease is a group of disorders that affects hemoglobin , the molecule in red blood cells that delivers oxygen to cells throughout the body. People with this disease have atypical hemoglobin molecules called hemoglob...

### Sample 3: `MP-CYSTIC-FIBROSIS__C001` (Cystic Fibrosis — Description)
- **Source:** [MedlinePlus Genetics: Cystic fibrosis](https://medlineplus.gov/genetics/condition/cystic-fibrosis/)
- **Text:** [Cystic Fibrosis | Gene: CFTR | Inheritance: Autosomal Recessive | Section: Description] Cystic fibrosis is an inherited disease characterized by the buildup of thick, sticky mucus that can damage many of the body's organs. The disorder's most common signs and symptoms include progressive damage to the respiratory syst...

### Sample 4: `MP-HUNTINGTON__C001` (Huntington Disease — Description)
- **Source:** [MedlinePlus Genetics: Huntington disease](https://medlineplus.gov/genetics/condition/huntington-disease/)
- **Text:** [Huntington Disease | Gene: HTT | Inheritance: Autosomal Dominant | Section: Description] Huntington's disease is a progressive brain disorder that causes uncontrolled movements, emotional problems, and loss of thinking ability (cognition). Adult-onset Huntington's disease, the most common form of this disorder, usuall...

### Sample 5: `MP-HEMOPHILIA-A__C001` (Hemophilia A — Description)
- **Source:** [MedlinePlus Genetics: Hemophilia](https://medlineplus.gov/genetics/condition/hemophilia/)
- **Text:** [Hemophilia A | Gene: F8 | Inheritance: X-Linked Recessive | Section: Description] Hemophilia is a bleeding disorder that slows the blood clotting process . People with this condition experience prolonged bleeding or oozing following an injury, surgery, or having a tooth pulled. In severe cases of hemophilia, continuou...

### Sample 6: `MP-DMD__C001` (Duchenne Muscular Dystrophy — Description)
- **Source:** [MedlinePlus Genetics: Duchenne and Becker muscular dystrophy](https://medlineplus.gov/genetics/condition/duchenne-and-becker-muscular-dystrophy/)
- **Text:** [Duchenne Muscular Dystrophy | Gene: DMD | Inheritance: X-Linked Recessive | Section: Description] Muscular dystrophies are a group of genetic conditions characterized by progressive muscle weakness and wasting (atrophy). The Duchenne and Becker types of muscular dystrophy are two related conditions that primarily affe...

