# JRSSB disclosure and reproducibility notes

Checked November 2, 2026. These notes accompany the current manuscript and
supplement; they do not represent a submitted cover letter or a published release.

## Cover-letter draft

The editable [cover letter](../cover_letter.tex) and compiled
[one-page PDF](../cover_letter.pdf) follow the user's supplied `main (1).tex`
template: submission paragraph, substantive summary paragraph, and brief thanks,
with two author blocks. The AI disclosure is included in the summary paragraph.
The author blocks are side by side to keep the letter on one page. The user
confirmed on November 2, 2026 that neither author has competing interests to
disclose; that declaration is included. No exclusive-submission claim was added.

The addressee was checked against the
[JRSSB editorial board](https://academic.oup.com/JRSSSB/pages/editorial-board).
Kennedy's contact details were checked against his
[CMU faculty page](https://www.cmu.edu/dietrich/statistics-datascience/people/faculty/edward-kennedy.html)
and [institutional profile](https://scholars.cmu.edu/5612-edward-kennedy/about);
Dempsey's details are from the supplied template. The PDF compiled without
warnings or overfull boxes and was visually inspected. It has not been submitted.

## AI disclosure

[JRSSB's instructions](https://academic.oup.com/jrsssb/pages/general-instructions)
require AI disclosure in the cover letter and Methods or Acknowledgments, and
exclude AI tools from authorship. The
[OUP journals policy](https://academic.oup.com/pages/for-authors/journals/preparing-and-submitting-your-manuscript/ai-principles-for-oxford-journals/policy-on-ai-use-and-disclosure-for-oxford-journals-authors)
(updated July 13, 2026) specifies the tool/version, use, and authors' direction
and review. Methods disclosure may additionally be needed when AI is integral
to the research methodology. Dates and affected sections are recommended for
complex uses, not universally mandatory.

The acknowledgment follows the Dorsch acknowledgment in `main.tex` and remains
visible when the manuscript's optional blind flag is enabled. It includes
code refinement because this assistance included implementation changes as well
as review. No AI author was added.

### Cover-letter paragraph

We used GPT-6 Astra (OpenAI) for manuscript editing, repository management and
organization, code review and refinement, and technical review. The authors
directed this work, treated the outputs as suggestions for author review, and
retain full responsibility for the accuracy, integrity, and originality of the
manuscript, code, analyses, and conclusions. This use is disclosed in the
manuscript's Acknowledgments.

Before submission, the authors should complete their final accuracy review and
ensure the disclosure covers any additional tools or uses outside this recorded
work. The statement describes oversight and responsibility without claiming that
an independent human verification of every output has already been completed.

## Reproducibility requirements still to finish

JRSSB also requires a separate Data Availability section before Acknowledgments,
code access for reviewers at submission, and public code with a DOI before
acceptance; the persistent identifier must appear in text and references.
Restricted-data exceptions are rare and require a regulatory justification plus
a simulated dataset supporting all reported analyses.

- Added Data Availability before Acknowledgments using the repository's known
  restrictions; no data-sharing permission or access route is promised.
- The appendix and main-text links point to the current `results/` layout. The
  new paths must be committed and pushed before readers can follow them online.
- Archive the final public code release, obtain its DOI, and add the genuine
  identifier to the manuscript and bibliography. No DOI has been invented.
- Confirm the trial's permitted access route and the justification for any
  restriction with the study team, and address the journal's simulated-data
  requirement. The existing two-participant fixture tests the input contract;
  it is not a representative trial substitute and does not satisfy that
  requirement by itself.

The journal-specific requirements above are from the Submission and Data Sets
and Computer Code sections of the linked JRSSB instructions. No private data
were accessed, and no new empirical analyses were run for these edits.
