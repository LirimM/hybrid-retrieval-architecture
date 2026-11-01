# Final-test repository-side evidence check

All 80 accepted question wordings match the candidate register. The two supplied ZIPs contain 64 answerable and 16 corpus-relative negative review proposals. No author gold decision has been made.

- Complete answerable evidence spans checked: 155
- Negative provenance spans checked: 27
- Prepared offsets normalized for whitespace or source page markers: 179; substantive reanchors: 6
- PDF page lists corrected after span normalization: 8
- Prepared normalized text hashes that differed: 9
- Every resulting character span matches the frozen adjusted-text file and full extracted text on its original PDF page(s). Raw text file hashes are pinned separately because Windows line endings differ from the recovered normalized-text hashes.
- Italy Article 24 is resolved against the repository's 51-page PDF and `constitution_italy.txt`; the package's missing-text caveat no longer applies.
- The supplied PDF page-text hashes were not reproduced byte-for-byte with this Python extractor; the original PDF bytes and complete supporting span text were checked independently.
- The 16 negative search audits are retained as review leads. Source-location validation cannot prove that no other passage answers a negative question.
- Reproduced 78 supplied negative-search regex hit sets across all 66 local canonical texts; this is a lexical audit, not semantic absence certification.
- Correct the KI196/21 operative-clause citation to PDF p.21 and KI49/20 Article 24 non-examination to §83 on PDF p.18 in the eventual gold record. These corrections do not change the question wording or accepted register fingerprint.
- The Article 224 comparison, Article 25 circumstances, TAK draft translation, wage-period and licence-date guards remain in the supplied author review notes for legal approval.
- Do not use these proposed gold facts or spans to tune systems A–D or build the graph before author adjudication and gold freeze.

## Substantive reanchors

| Slot | Set | Text | Prepared → checked range | PDF pages |
|---|---|---|---|---|
| FT-B1-14 | E1 | constitution_austria.txt | [3495,3853) → [3486,3844) | 5 |
| FT-B1-20 | negative_provenance | constitution_italy.txt | [None,None) → [9151,9539) | 10 |
| FT-B2-14 | E1 | constitution_france.txt | [49174,49448) → [49171,49419) | 24 |
| FT-B2-16 | E1 | constitution_italy.txt | [None,None) → [9151,9539) | 10 |
| FT-B2-20 | negative_provenance | constitution_austria.txt | [4394,5709) → [4385,4925) | 5 |
| FT-B3-16 | E1 | constitution_france.txt | [77191,77439) → [77188,77435) | 34 |
