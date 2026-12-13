# GeneBridge AI — Google Stitch Master Redesign Prompt

Use the single comprehensive prompt below directly in **Google Stitch** to redesign the entire **GeneBridge AI** web application while preserving 100% of existing functionality, API integrations, security controls, and clinical guardrails.

---

```text
Design a complete, premium, futuristic genomic healthcare SaaS web application named **GeneBridge AI** (Pre-Conception Hereditary Risk Assessment & Clinical Decision Support Platform) with dual role-isolated portals (**Doctor Portal** and **Patient Portal**).

====================================================================
1. VISUAL IDENTITY, RARE COLOR PALETTE & THEME SYSTEM
====================================================================
Create a cohesive luxury-genomic aesthetic with seamless **Dark Mode** (default hero/genomic mode) and **Light Mode** support via a top-bar theme toggle, maintaining WCAG AA+ contrast in both modes:

- **Primary Dark Canvas / Surfaces (Midnight Obsidian):** `#090B14` (deep canvas), `#101426` (elevated glass panel), `#181E38` (card surface).
- **Light Mode Canvas:** `#F7F6FC` (alabaster-wisteria surface), `#FFFFFF` (frosted light cards), `#090B14` (high-contrast obsidian text).
- **Primary Accent (Iris Violet):** `#635BFF` / `#7C6CF6` (active navigation pills, primary CTAs, focus rings, interactive highlights).
- **Genomic Vitality Accent (Bio Jade):** `#10B981` / `#14D89C` (live Gemini RAG status, granted consent, verified non-carrier indicators, positive health metrics).
- **Secondary Ambient Accent (Wisteria):** `#C4B5FD` / `#A78BFA` (soft aura glows, subtle 1px glass borders, secondary badges).
- **Premium Clinical Accent (Champagne Gold):** `#EAB308` / `#F3D078` (clinician review badges, carrier indicators, experimental ML tags, educational prototype notices).
- **Clinical Status Semantic Colors (Must Remain Distinct):**
  - Affected: Crimson Red (`#EF4444`)
  - Confirmed Carrier: Amber / Champagne Orange (`#F59E0B`)
  - No Known Condition / Unaffected Non-Carrier: Bio Jade (`#10B981`)
  - Unknown Genetic Status: Cool Slate (`#94A3B8`)
- **Typography:** `Plus Jakarta Sans` or `Inter` for clean clinical UI copy; `JetBrains Mono` for Patient IDs (`GB-1001`), genotypes (`Aa`, `Dd`, `X^a Y`), probabilities, and RAG chunk citations (`[MP-BETA-THAL__C001]`).

====================================================================
2. 3D MOTION, GLASSMORPHISM & PERFORMANCE ARCHITECTURE
====================================================================
- **Continuously Rotating 3D DNA Double Helix:** Feature an interactive, smooth, GPU-accelerated 3D rotating DNA helix on the Landing Page and Login/Register hero panels, plus a subtle ambient DNA watermark in portal headers.
- **Floating Molecular Particles & Subtle Parallax:** Render gentle, low-opacity floating molecular nodes with subtle mouse/scroll parallax and animated Iris Violet → Bio Jade → Wisteria mesh gradients.
- **Glassmorphism & 3D Interactive Cards:** Use frosted translucent surfaces (`backdrop-blur-xl`), crisp `1px` Wisteria-tinted borders, subtle 3D hover lift/tilt on KPI and condition cards, animated SVG progress bars/charts, and smooth page transitions.
- **Accessibility & Performance:** Respect `prefers-reduced-motion`, preserve keyboard navigation and screen-reader labels, and keep animations lightweight so data tables, React Flow graphs, and forms remain instant and legible.

====================================================================
3. COMPLETE PAGE-BY-PAGE REDESIGN (PRESERVE ALL EXISTING ROUTES)
====================================================================

A. LANDING PAGE (`/welcome`)
- Futuristic Midnight Obsidian hero with the continuously rotating 3D DNA helix, floating molecular particles, and animated gradient aura.
- Dual primary CTAs: **Clinician Portal Login** (`/login`) and **Patient Portal Login** (`/login?role=patient`), plus **Create Account** (`/register`).
- 4 glassmorphic 3D feature cards:
  1. Validated Mendelian Engine (6 disorders across Autosomal Recessive, Autosomal Dominant & X-Linked Recessive).
  2. Interactive 3-Generation React Flow Pedigree.
  3. Live Gemini + ChromaDB Evidence-Grounded RAG Assistant.
  4. Consent-Based Access, AES-256-GCM Encryption & Immutable Audit Logs.
- Prominent Champagne Gold educational prototype banner stating synthetic data only and clinician review requirement.

B. AUTHENTICATION (`/login`, `/register`)
- Split glassmorphic card with 3D DNA visual panel on the left and role-switching form on the right (**Doctor Portal** vs. **Patient Portal** tabs).
- Environment-aware **One-Click Demo Doctor Login** and **One-Click Demo Patient Login** buttons (hidden when `ENABLE_DEMO_AUTH=false`), Forgot Password modal, and dual-role Registration form.

C. DOCTOR PORTAL LAYOUT (`Sidebar` + `Navbar`)
- **Left Glass Sidebar:** GeneBridge AI 3D-styled emblem, navigation links for **Dashboard** (`/`), **Patients** (`/patients`), **Family Genetic Tree** (`/family-tree`), **Genetic Risk Analysis** (`/genetic-analysis`), **AI Assistant** (`/assistant`), **Assessment Reports** (`/reports`), **Settings** (`/settings`), Educational Prototype card, and Logout button.
- **Top Navbar:** Global patient search input, Cases Requiring Review notification bell dropdown, Light/Dark theme toggle, current date pill, and Doctor profile chip.

D. DOCTOR DASHBOARD (`/`)
- 4 interactive 3D glassmorphic KPI cards connected to `/api/dashboard/stats`: Total Patients, Total Genetic Assessments, Cases Requiring Review, Completed Assessments.
- Animated Assessment Overview Bar Chart (status breakdown) & Condition Distribution cards.
- Recent Activity timeline feed and searchable/filterable Recent Patients table with **View Details** and **Add New Patient** actions.

E. PATIENT MANAGEMENT (`/patients`) & PATIENT DETAILS + CDS (`/patients/:id`)
- Searchable, status-filterable patient table with Add/Edit modal (Patient Info, Partner Info, Genetic Status) and Delete confirmation modal.
- **Patient Details & Clinical Decision Support (`/patients/:id`):**
  - Encrypted Patient & Partner profile cards, Quick Actions (Family Tree, Run Risk Analysis, Download PDF).
  - **Screening vs. Diagnostic Taxonomy Panel:** Clearly distinguishes **1. Pre-Conception Carrier Screening**, **2. Prenatal Screening (Risk Estimation)**, and **3. Prenatal Diagnostic Testing (Confirmatory CVS/Amniocentesis)**.
  - **Experimental ML Condition Ranking Card:** Displays Logistic Regression / Random Forest ranking scores with an explicit Champagne Gold *Non-Overriding / Synthetic Data Only* badge.
  - **Encrypted Clinician Review Notes:** Form to save screening-stage review notes (`Clinician Reviewed`, `Follow-up Recommended`, `Pending Review`) + scrollable note history + saved Mendelian assessment list.

F. INTERACTIVE ANCESTRAL FAMILY TREE (`/family-tree`)
- Patient selector dropdown, Add Family Member button, and explicit clinical guardrail banner (*Family history alone never confirms or proves carrier status*).
- Full-width **React Flow** interactive 3-generation pedigree canvas with zoom, pan, minimap, and smooth Maternal (Bio Jade) vs. Paternal (Iris Violet) lineage connectors across Generation 1 (Grandparents) → Generation 2 (Parents) → Generation 3 (Patient & Partner).
- Custom glassmorphic member nodes displaying name, relationship, lineage, known condition, color-coded status pill, and inline Edit/Delete buttons.

G. GENETIC RISK ANALYSIS (`/genetic-analysis`)
- Condition selector for all 6 supported disorders: Beta-Thalassemia (AR), Sickle Cell Disease (AR), Cystic Fibrosis (AR), Huntington Disease (AD), Hemophilia A (X-Linked Recessive), Duchenne Muscular Dystrophy (X-Linked Recessive).
- Maternal & Paternal genetic status selectors + "Save assessment to SQLite" toggle.
- Animated probability breakdown cards (`Affected`, `Unaffected Carrier`, `Not Affected & Not Carrier`) + interactive **2×2 Punnett Square** with genotype/phenotype cells.
- Dedicated **X-Linked Sex-Stratified Breakdown** card separating Biological Male Offspring (XY) vs. Biological Female Offspring (XX).
- High-visibility Amber/Champagne **Insufficient Genetic Information** alert when either parent is `Unknown` (halting numeric probabilities).
- Screening options list, independent-per-pregnancy statement, and model assumptions/limitations.

H. LIVE GEMINI RAG CLINICAL ASSISTANT (`/assistant`)
- Patient context selector (displays *De-identified clinical context — PII stripped before AI processing*).
- Live mode indicator pill: **Live Gemini RAG** (Bio Jade) when `llm_connected=true` vs. **ChromaDB Fallback Mode** (Champagne Gold) when offline/rate-limited.
- 4 one-click suggested clinical questions + sleek glassmorphic chat stream.
- **Expandable Inline Evidence Citations:** Each assistant message includes interactive, expandable citation chips/cards showing chunk ID (`[MP-BETA-THAL__C001]`), NIH MedlinePlus Genetics source title, section heading, excerpt, and clickable reference URL, alongside a right-hand Verified Medical References drawer.

I. ASSESSMENT REPORTS (`/reports`) & SETTINGS (`/settings`)
- **Reports (`/reports`):** Patient & saved assessment selectors, live glassmorphic report preview, one-click ReportLab PDF download, and mandatory `"Educational decision-support prototype. Not a diagnostic report."` banner.
- **Settings (`/settings`):** Editable Clinician Profile form, Active Security Controls card (PBKDF2, Role-Scoped JWT, Consent, AES-256-GCM, Rate Limiting), **ML Synthetic Benchmark** metrics card (Logistic Regression, Random Forest, Rule Baseline), and **Security & Clinical Audit Trail** table.

J. PATIENT PORTAL (`/patient-portal`)
- Dedicated Midnight Obsidian / Bio Jade patient header with **Download My Report** and **Logout**.
- 5 glassmorphic tabs:
  1. **Overview & Results:** Doctor-reviewed genetic assessments and encrypted clinician review notes.
  2. **Profile & Partner:** Personal & partner genetic intake form.
  3. **Family Tree:** Interactive React Flow 3-generation pedigree + Add Family Member form.
  4. **Consent & Uploads:** Explicit **Grant / Revoke Access** toggles per clinician + Encrypted Synthetic Lab Report Summary upload form.
  5. **Clinical Q&A:** Patient-scoped Live Gemini RAG assistant with expandable citations.

====================================================================
4. STRICT TECHNICAL & CLINICAL CONSTRAINTS (MUST PRESERVE)
====================================================================
- Preserve all existing React Router paths, Axios service calls (`api.js`), FastAPI endpoints, SQLite models, deterministic Mendelian engine rules, ML non-override guarantee, AES-256-GCM encryption, RBAC, audit logs, and Live Gemini + ChromaDB RAG pipeline.
- Use synthetic patient records only; never fabricate medical facts, citations, or probabilities.
- Retain prominent educational prototype & clinician-review disclaimers across all clinical outputs and reports.
```
