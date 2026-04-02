# Product Requirements Document

## AI-Enabled Development

### 1. Tools Used and How

During the development of the Automated Layout & Drafting System, multiple AI tools were strategically employed to accelerate delivery and enforce architectural rigor. The **Claude API (claude-3-5-sonnet-20241022)** served as the core engine for our architectural brief parser. By engineering strict system prompts, Claude effectively extracted structured entities (room types, counts, area specifications, and adjacency requirements) from unstructured human descriptions. This approach worked exceedingly well because large language models inherently excel at parsing and interpreting nuanced semantic constraints in text. However, a known limitation was its occasional tendency to over-allocate floor area; this was successfully mitigated by implementing a deterministic area-budget validation and scaling step downstream.

Additionally, AI coding tools acted as a force-multiplier for scaffolding the repository, generating ezdxf boilerplate code, constructing robust unit test suites, and orchestrating our core layout algorithms (KD-tree partitioning and matrix-suite logic). This accelerated the overall coding process by approximately 3x compared to manual authoring. It did present some limitations—early drafts required careful tuning to prevent area constraint violations—which necessitated the creation of explicit geometric bounds before producing the final correct output.

Inline generation via IDEs was utilized for rapid iteration within the layout engine itself, proving extremely fast for isolated logical adjustments. Finally, AI in research mode accelerated the initial requirements gathering phase, significantly reducing the time spent parsing NBC-2016 norms, adjacency rules, and architectural zoning conventions, thereby saving roughly two hours of manual standard-reading.

### 2. Key Trade-off Documented

LLMs were explicitly excluded from the layout engine. Spatial reasoning (placing rectangles that respect adjacency, zoning, and area constraints) is a deterministic constraint problem. Using an LLM here would introduce hallucinated coordinates and unpredictable failures. The rule-based engine—using KD-tree partitioning for public zones and a matrix suite algorithm for private spaces—is slower to write but produces verifiable, consistent output. By isolating the LLM entirely to the NLP parsing component, we preserved reliability and strictly defined system boundaries.

### 3. Domain Rules Implementation Details

The rule-based layout engine adheres to strict architectural domain rules (`DOMAIN_RULES.md`), though some rules rely on structural heuristics rather than unbreakable geometric constraints:

- **Standard NBC-2016 Areas**: The LLM parser aims for NBC-2016 minimums (e.g., bedrooms ≥ 9.5 sqm), but deterministic scaling logic ensures rooms always fit within the `total_area_sqft` bound. If the plot is too small, rooms scale down gracefully, potentially bypassing the exact NBC minimums to prevent outright generation failures.
- **Adjacency Rules**: En-suite constraints are mechanically guaranteed by matrix suite generation (pairing bedrooms with bathrooms structurally). Living-kitchen adjacency and public-private buffers are handled by algorithmic zoning (T-Corridor splitting), though KD-Tree partitioning within the public zone cannot mathematically guarantee unseparated wall-sharing in 100% of cases. The engine compensates by running explicit adjacency validation and emitting warnings if targets are unmet.
- **Zoning**: Strictly enforced. The layout is explicitly bisected by a T-Corridor, corralling public spaces (Living, Dining, Kitchen) into the exact Southern block, and sorting Private/Service rooms (Beds, Baths) into the Northern block.
- **Minimum Corridor Width**: The system hardcodes explicit 900mm widths for both the central spine and cross-corridors.
- **Standard Door Swing**: Target door size naturally defaults to 800mm, with dynamic scaling employed strictly as a fallback for generated rooms that lack sufficient wall clearance.

### 4. Honest Reflection

Reflecting on the integration of these tools reveals a profound truth about AI-assisted engineering: delegating complex spatial math to an AI initially resulted in overlapping rooms and invalid boundaries. The ultimate fix required moving away from a naive "shelf-packing" expectation towards explicit algorithmic approaches (KD-Trees, T-Corridors). AI coding tools amplify the quality of the algorithmic specification you provide them, rather than inventing novel algorithmic architectures out of thin air. Clear, mathematically sound constraints remain the developer's primary responsibility.
