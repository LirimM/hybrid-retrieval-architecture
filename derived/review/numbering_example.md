# Numbered judgment text: visual extraction check

This is a structural quality check, not a review of the legal merits or a
source-version verification.

- Original: `resources/constitutional_court_decisions/KI02-23.pdf`
- SHA-256: `a41c9fcd62d7af65c7d764bfcacc78f342beb4319778188c00b9ba76bd52ca55`
- Method: rendered original PDF pages 14 and 18 with Poppler; compared the
  visible headings and numbered lines with `candidate_text/case_ki02_23.txt`.

On PDF page 14, a section headed “Relevant constitutional and legal provisions”
reproduces numbered clauses from Constitution Articles 24, 31, and 46. Those
lines restart at `1.` and are not the Court's consecutively numbered judgment
paragraphs. On PDF page 18, visible Court paragraphs `73.`–`75.` are interleaved
with numbered clauses quoted beneath Article 113 and Article 47 headings.

The candidate index therefore labels every such lead `numbered_N`, never
`paragraph_N`. The numbering audit flags resets and jumps for source review.
These labels cannot establish whether a passage states a Court finding,
applicant allegation, cited law, or quotation. Graph assertions must cite
separately reviewed source spans and attribution.
