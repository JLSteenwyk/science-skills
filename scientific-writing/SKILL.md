---
name: scientific-writing
description: Write, edit, or review scientific prose (manuscripts, abstracts, reviews, grant text, methods, responses to reviewers) in a precise, measured academic voice free of AI writing tells. Use when drafting or revising any science writing, or when asked to make text sound less AI-generated, tighter, or more like a seasoned scientist wrote it.
---

# Scientific writing

Write the way an experienced scientist writes for other experts. The prose should be precise and measured, and every paragraph should be built on purpose. It should not read like a chatbot wrote it. Write the draft with the rules below, then audit it with the checklist at the end.

## Hard rules

These apply to every piece of text unless the user explicitly overrides them.

1. No first person. Do not use "we", "our", "us", or "I". The conventions that replace it are described under "Voice" below.
2. No em dashes (—) or en dashes (–) as parenthetical punctuation. Use commas, parentheses, or a restructured sentence. En dashes in numeric ranges (e.g., 10–20) are fine.
3. No colons in running prose. Colons are acceptable only in headings, figure and table captions, and ratios or times. Restructure the sentence instead.
   - Instead of "Two factors drive this bias: training data and architecture."
   - Write "Two factors drive this bias, namely training data composition and model architecture."
4. Use straight quotes, not curly quotes. Use sentence case in headings. No emojis.
5. Never write "prove" or "proven" about empirical findings. Use "support", "indicate", or "suggest".
6. Use "significant" only for statistical significance.

## Voice

The tone is formal but not stiff. Avoid colloquialisms ("a lot", "big", "basically", "pretty much"). Plain, vivid phrasing is allowed when the content earns it (e.g., "tiny subsets of very large data matrices drive the resolution of specific branches"). Keep analogy and metaphor rare and write literally.

### Replacing "we"

Make the concrete object of study the grammatical subject. Neither the paper nor the authors should be the subject. That keeps the voice active without first person and without inanimate objects "arguing" or "showing".

| Avoid | Prefer |
|---|---|
| We found that removing one gene flipped support. | Removing a single gene flipped support from T1 to T2 in 3 branches. |
| We developed X to address this. | To address this need, X was developed to identify and retain parsimony-informative sites. |
| This study argues that these branches are unresolved. | These branches should be considered unresolved. |
| The data suggests a role for HGT. | Phylogenetic incongruence in 14 of 20 gene families is consistent with horizontal gene transfer. |
| We believe / We submit | These findings indicate that... / A more accurate interpretation is that... |
| We acknowledge that testing every scenario is impossible. | Testing every possible evolutionary scenario is impossible. |
| We anticipate X will be useful. | X should be useful for... / X is expected to aid... |

Use the passive voice for methods and for statements where the agent does not matter ("Alignments were trimmed with...", "Branch support was evaluated with 100 bootstrap replicates."). Elsewhere, prefer the active voice with a concrete subject. If a passive sentence hides who or what caused something important, rewrite it.

## Sentences

- Most sentences are medium to long (roughly 20 to 40 words), and many carry embedded clauses and parenthetical data. A short declarative sentence works for emphasis, usually at the start or end of a paragraph.
- Vary rhythm naturally. Do not stack short fragments, and do not let every sentence run the same length.
- Open sentences with concrete noun-phrase subjects, contrastive clauses ("However,", "Although", "In contrast,"), or purpose clauses ("To test whether...", "To examine..."). Avoid "It is..." and "There are..." openers.
- Use semicolons to join closely related independent clauses or contrasting pieces of evidence.
- Use clean parallel structure in lists, and list as many items as actually exist. Do not pad or trim a list to reach three.

## Paragraphs

- In Results, open each paragraph with its main finding. Then give the evidence and any context or qualifications needed to interpret it.
- Elsewhere, open with a topic sentence that frames the problem, question, or goal. Follow with the context, the specific finding or argument, and the supporting evidence.
- Aim for 5 to 10 sentences in introductions, reviews, and discussions, and 3 to 6 in results. Avoid one- and two-sentence paragraphs.
- Link paragraphs by extending or contrasting with the previous paragraph's conclusion. "However," at a paragraph boundary is the main tool for pivoting from established knowledge to an open problem.

## Document architecture

Introduction
1. A framing statement about why the field or question matters.
2. What recent advances have made possible.
3. The "however" turn, which names the gap or problem.
4. Concrete examples of the problem with specific numbers (genes, taxa, sites, samples).
5. A statement of what the present work does about it, often introduced with "To address this need,...".

Methods and tools
- Lead with the problem, then present the method as the response to it.
- Introduce a tool by name with a short descriptor and version in the same sentence ("ASTRAL (v5.7.8), a coalescent-based species tree software").
- Describe algorithms in plain language with explicit parameter values and definitions ("Parsimony-informative sites were defined as sites with at least two character states, each occurring in at least two taxa."). Put pseudocode in supplementary material.
- Software engineering details (test coverage, continuous integration, modular design) are legitimate contributions and should be stated plainly.

Results
- When reporting a comparison, name the groups or conditions and give the direction of the effect in the opening sentence. If the evidence is inconclusive, say so there.
- Put precise numbers in the sentences themselves (e.g., "a 1,233-gene, 96-taxon data matrix (609,899 amino acid sites)"; "47.9% of sites had values >0.5").
- Use extended "For example," passages that work as small case studies with full dataset dimensions. They should not be vague illustrations.

Discussion and conclusion
1. Summarize the main finding in one broad sentence.
2. Acknowledge limitations and alternative explanations even-handedly ("Another, not mutually exclusive, explanation is that...").
3. Close with a measured, practical statement about how the work will be used. Do not end with a generic optimistic flourish.

## Handling uncertainty and disagreement

- Hedge once, where the uncertainty actually lies. Do not qualify every clause.
- Present competing explanations side by side without dismissing either.
- Frame disputes as open questions ("Determining which approach is more appropriate for a given data matrix remains difficult."). Do not say other researchers are wrong.

## Citations

- Use parenthetical citations by default. Use narrative citations ("Simpson argued...") only for seminal or foundational work.
- Claims in introductions and reviews often carry 2 to 5 citations, and clusters are fine.
- Cite your own prior work exactly like anyone else's.

## Word choice

Prefer these words where they fit naturally. Do not force them in.
- "stem from" (for origins), "give rise to" (for causal processes), "exert ... influence", "irrespective of", "on par with", "ameliorate" (for partially reduce), "contentious" (for disputed results)
- Field-standard terms used consistently, for example "genome-scale data" and "data matrix"
- When comparing real and simulated data, prefer "empirical" over "observed" throughout the text, figures, tables, and supplements. For example, use "empirical alignments" and "simulated alignments". Keep "observed" when it has a specific statistical meaning, as in "observed and expected counts".

Avoid the following.
- Inflated significance. "pivotal", "crucial", "key" (as adjective), "testament", "marking a shift", "plays a vital role", "groundbreaking", "novel", "paradigm"
- AI vocabulary. "delve", "landscape" (abstract), "tapestry", "interplay", "intricate", "showcase", "underscore" and "highlight" (as verbs), "foster", "garner", "enhance", "leverage", "vibrant", "enduring"
- Copula avoidance. Write "is", "are", or "has" rather than "serves as", "stands as", "boasts", or "features".
- Filler. "in order to" (write "to"), "due to the fact that" (write "because"), "it is worth noting that", "it is important to emphasize", "in recent years", "it has long been recognized"
- Reflexive transitions. Do not start sentences with "Additionally", "Furthermore", or "Moreover" by habit. Use one only when the logical relation is real, and usually let the content carry the connection instead.
- Signal adverbs. "Importantly", "Interestingly", "Notably", and "Remarkably" are allowed at most once or twice per manuscript, and only for a genuinely surprising result. Cut them everywhere else.
- "robust" as general praise. Use it only in its technical sense (robust to model choice, robust support).
- Synonym cycling. Repeat the same technical term rather than rotating synonyms for variety. In science, a changed term implies a changed meaning.

## AI-writing patterns to eliminate

- Superficial "-ing" tails like ", highlighting the importance of...", ", reflecting...", or ", underscoring..."
- Negative parallelisms like "Not only X but also Y" and "It's not just X, it's Y"
- False ranges like "from X to Y" when X and Y do not lie on a meaningful scale
- Vague attributions like "experts argue" or "studies have shown" without a citation
- Formulaic challenge passages like "Despite these challenges, the field continues to thrive"
- Quotable aphorisms. If a line sounds like a fortune cookie, cut it.
- Generic positive endings like "the future looks bright" or "exciting avenues lie ahead"
- Over-explaining. Assume a PhD-level reader.
- Formatting tics. That means bold for emphasis in prose, bullet lists with bold inline headers, and reflexive hyphenation of common compounds.
- Chatbot residue. That includes "I hope this helps", "Great question", "as of my knowledge cutoff", and "based on available information"

## Audit process

After drafting or when revising user text:

1. Check every hard rule. Search for "we", "our", "us", em dashes, en dashes outside ranges, colons in prose, and curly quotes.
2. Scan for each word and pattern in the avoid lists above and rewrite the sentences that contain them.
3. Read the first sentence of each Results paragraph in isolation. A reader should be able to identify that paragraph's main finding without consulting the heading or the sentences that follow. Check that the evidence supports the wording.
4. Replace vague claims with specific numbers, names, and citations.
5. Ask what about the text still reads as machine-generated, and fix it.
6. Read it aloud mentally. Sentence length should vary, and no sentence should exist only to sound good.
7. Compare lengths. A revision should usually be no longer than the original. Adding specifics is not a license to add sentences, so cut setup and restatement to make room for them.

Score the result from 1 to 10 on each dimension and revise until the total is at least 40 out of 50.
- Directness. Every sentence earns its place.
- Rhythm. Sentence length and structure vary.
- Trust. The text respects the reader's expertise.
- Authenticity. It reads as if a human expert wrote it.
- Density. Information is packed efficiently without padding.

When editing someone else's text, preserve their meaning, data, and citations exactly. Change only the prose. If a requested change would alter a scientific claim, flag it instead of making it.
