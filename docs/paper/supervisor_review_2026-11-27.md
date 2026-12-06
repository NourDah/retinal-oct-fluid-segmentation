# Supervisor review of Draft 3 - 27 November 2026

Verbatim text of "Draft 3 - Comments.docx", extracted from the file he
sent. Paragraph breaks preserved; nothing reworded. Section numbers are
his. Kept in the repository so every response below can be checked
against what he actually asked for.

---

Recommendation: Major revision before submission.

1. Absolute submission blockers
Problem 1: The ethics section is unfinished
The manuscript still contains an internal instruction:
“[TO BE COMPLETED BEFORE SUBMISSION, FROM THE INSTITUTIONAL DETERMINATION'S OWN WORDING, NOT PARAPHRASED…]”
This cannot appear in the submitted manuscript. The journal’s current guidance includes explicit requirements relating to human participants, informed consent, disclosures, contributor roles, plagiarism screening, and large-language-model use.
Required action
Obtain the written determination from the authorized Lebanese University body and insert:
full body name;
exact determination;
date;
reference number;
whether consent was waived or considered inapplicable.
Do not paraphrase or infer the determination.

Problem 2: Repository details remain placeholders
The manuscript contains:
[REPOSITORY URL]
[VERSION TAG]
[COMMIT HASH]
[ZENODO DOI]
These must all be finalized.
The repository should include
exact analysis and verification scripts;
frozen protocol;
amendment record;
lock file;
split manifests;
aggregate per-fit results;
figure-generation scripts;
README;
software license;
citation file;
tagged release.
The exact archived release cited in the manuscript should be immutable.

Problem 3: The paper has not passed the journal’s formatting precheck
Journal of Medical Imaging currently provides a free DOCX formatting assessment through Penelope.ai and encourages authors to use it before submission.
Required action
After the scientific corrections:
Generate the final clean DOCX.
Run the DOCX through the JMI formatting assessment.
Correct all identified structural and formatting issues.
Generate the final PDF and inspect every page.
Run an iThenticate or Turnitin similarity check.

2. The manuscript’s scientific contribution is now more defensible
The current title is appropriate:
Patient Independence, Metric Aggregation, and Architecture Effects in Retinal OCT Fluid Segmentation
It no longer states that one effect definitively “outweighs” another. The abstract also correctly reports that:
architecture differences were inconclusive;
the evaluation-design mean was positive at all three seeds;
every two-level interval included zero;
and changing the aggregation reversed the sign.
This is now the paper’s valid contribution:
Reported retinal OCT segmentation performance is sensitive to patient independence, patient composition, aggregation, seed, and individual patients. These factors can produce observed changes larger than the architecture contrasts in this small cohort, although the differences remain statistically inconclusive.
That is worthy of consideration by JMI, but the manuscript must consistently present it as a methodological sensitivity study, not evidence of a confirmed leakage magnitude.

3. Major scientific issue: the central evaluation experiment remains confounded
The manuscript transparently acknowledges that the two evaluation sets differ in:
patient independence;
patient count;
slice count;
lesion burden;
pooling breadth.
That is excellent reporting. However, this means the paper cannot determine how much of the observed contrast is caused by patient non-independence.
The current manuscript sometimes still goes slightly beyond the design.
Problematic sentence in Section 3.3
“The difference between the two aggregations by itself exceeds it…”
This sounds as though aggregation has been isolated experimentally. It has not.
Required correction
Use:
“The descriptive difference between the pooled and equal-slice-weight contrasts exceeded the prespecified seed-42 evaluation contrast. Because patient composition, patient count, slice count, lesion burden, and pooling breadth differed simultaneously, this comparison does not estimate an isolated aggregation effect.”

Problematic sentence in the Introduction
“That is what makes their magnitudes comparable.”
The architecture and evaluation-design experiments differ in:
training-set size;
selected checkpoints;
number of fits;
number of seeds in the original design;
inner-validation assignments;
evaluation populations;
uncertainty structure.
They are expressible on the same Dice scale, but they are not directly statistically comparable.
Required correction
“The shared cohort, pipeline, protocol, and endpoint place the observed magnitudes on the same Dice scale, but the experiments differ in training-set composition and uncertainty and are not used for a direct inferential comparison.”

4. Major statistical issue: the two-level bootstrap does not resolve cross-validation dependence
The manuscript is commendably honest about this. However, one statement is technically incorrect.
Current wording
“Each of the ten fits trains on nine of the same ten patients…”
Each fit does not train on nine patients. The nested design uses:
eight training patients;
one inner-validation patient;
one held-out test patient.
The models may share many development patients, but “trains on nine” contradicts the Methods.
Required replacement
“The outer folds reuse substantially overlapping development cohorts: each fit uses eight patients for gradient training and one separate patient for inner validation. Consequently, predictions from different folds are statistically dependent even though their held-out test patients differ.”
Apply this correction wherever the manuscript refers to nine shared training patients.

The bootstrap should be described as a sensitivity analysis
The two-level analysis:
resamples outer folds;
resamples patients and slices inside one evaluation set;
resamples only slices on the unseen-patient side;
does not remove dependence caused by overlapping development cohorts.
Therefore, it should not be described as the statistically “correct” interval.
Better terminology
Use:
“two-level post-hoc resampling sensitivity analysis”
rather than:
“the interval that replaces the assumption.”
The analysis partially represents within-evaluation-set variation, but it does not yield fully population-valid inference for the cross-validation experiment.

5. Major statistical issue: no interval is reported for the three-seed mean
The manuscript foregrounds:
Three-seed mean = +0.0724
But it explicitly states that this mean has no interval.
That weakens the headline result because the three-seed mean is now the primary journal summary.
Recommendation
Do not invent an ordinary confidence interval from only three seeds.
Instead, report:
the three individual seed estimates;
their range, +0.0494 to +0.1098;
median across seeds, approximately +0.0581;
the corresponding two-level interval for each seed;
and the fact that all three intervals include zero.
The abstract can retain the arithmetic mean, but it should make clear that it is descriptive.
Recommended wording
“The three seed-specific point estimates were +0.1098, +0.0581, and +0.0494 Dice; their descriptive mean was +0.0724. Each seed-specific two-level interval included zero.”
This is more transparent than presenting +0.0724 as if it were an independently estimated population effect.

6. Major reviewer risk: only ten patients
This is the largest unavoidable weakness.
The study includes:
ten patients;
one OCT scanner family;
one lesion type;
sparse annotation on 11 of 61 slices;
one public dataset;
no independent external replication;
and no clinician evaluation.
Reviewers may consider the paper a valuable technical note but underpowered as a full research paper.
Most effective way to strengthen acceptance probability
Add an external replication using a multi-vendor dataset such as RETOUCH, even if limited to a smaller confirmatory analysis.
A useful replication would not need to repeat every architecture experiment. It could ask:
Does patient-non-independent evaluation and aggregation choice similarly alter reported Dice on a second dataset?
Even one external confirmatory cohort would materially improve:
generalizability;
novelty;
journal suitability;
and editor confidence.
If external replication is impossible, the paper must explicitly position itself as a measurement case study rather than a general estimate of leakage in OCT segmentation.

7. Architecture comparison contains a hidden initialization confound
The manuscript now discloses that the grayscale pretrained kernel was tiled seven times for the 2.5D input and was not divided by seven. Consequently, the initial activation scale differs between the 2D and 2.5D models.
This is important because the paper says the arms differ only in input dimensionality.
They actually differ in:
input dimensionality;
first-layer channel count;
effective initial activation scale.
Batch normalization may reduce the difference during training, but that does not prove the initialization consequence is immaterial.
Likely reviewer objection
“The 2D and 2.5D comparison is not fully controlled because tiling the averaged ImageNet kernel without normalization changes the initial activation scale.”
Recommended action
The strongest solution is a small ablation:
current tiled initialization;
tiled-and-divided-by-seven initialization;
alternatively, variance-preserving scaling by , if theoretically justified.
If no ablation is performed, stop saying the two arms differ only in input dimensionality.
Table 1 correction
Change:
“Differs from A in: input dimensionality”
to:
“Input dimensionality and resulting stem adaptation”
This protects the manuscript from an obvious reviewer criticism.

8. The loss-function exception is too complicated and insufficiently validated
The manuscript discloses a discontinuous absent-class rule based on summed softmax mass ≤ 0.5. This threshold:
was not frozen in the protocol;
was inherited from implementation;
was not sensitivity-tested;
may omit the entire Dice component on empty-fluid slices;
was not logged per sample.
This level of transparency is excellent. However, it also creates a methodological vulnerability.
Likely reviewer questions
How often did the rule fire?
Could the rule differ between architectures?
Did it affect early stopping?
Could it favor models with diffuse low-probability predictions?
Why was 0.5 selected?
Would standard Generalized Dice, Tversky, or Dice computed over the batch avoid the issue?
Recommendation
At minimum, reconstruct and report how often the rule fired from saved predictions if possible.
If that cannot be done, acknowledge explicitly:
“Because triggering was not logged during training, the frequency and architecture-specific impact of this rule cannot be quantified retrospectively.”
The rule should not occupy such a large part of the main paper. Retain the exact definition in Methods, but move the extended criticism of the rule to supplementary material.

9. The Methods are excessively long for the paper’s main message
The draft is technically rigorous but reads partly like:
a thesis chapter;
a protocol audit;
a software incident report.
The following sections are too detailed for the main manuscript:
the early-stopping leak narrative;
incomplete random-number control;
batch-dependent endpoint history;
extensive absent-class threshold discussion;
full bootstrap pseudocode;
detailed generative-AI prompt categories.
Recommended compression
Main manuscript
Keep:
final valid design;
final statistical analysis;
one concise “protocol deviations and verification” paragraph;
a citation to supplementary material.
Supplementary file
Move:
full audit history;
implementation-defect chronology;
bootstrap pseudocode;
detailed absent-class-rule discussion;
extended AI-use information.
A JMI reviewer needs enough detail to reproduce the valid study. The reviewer does not need every stage of debugging in the main text.

10. Supplementary material requires editing
The supplementary document contains phrases that are too informal:
“to produce the 376,348 bytes the first run could have written for nothing.”
“The cost of saving is known in advance and trivial. The cost of not saving is discovered later and is a rerun.”
These read like presentation slogans, not supplementary scientific prose.
Recommended action
Replace the first statement with a neutral accounting of:
stored output size;
number of reruns required;
approximate CPU time;
conclusion that prediction retention was inexpensive relative to recomputation.
The detailed categories of AI prompts may also be unnecessary. A short AI disclosure in the paper is likely sufficient unless JMI explicitly asks for prompt-level documentation.
Retain S3, the protocol-deviation audit pointer, because that directly supports reproducibility.

11. Abstract still needs tightening
Current Purpose
“We measure how far those choices move a reported Dice, against an architectural comparison on one cohort.”
Better
“We compare the magnitudes of architecture-associated differences with differences observed under two evaluation-set constructions and three aggregation rules in one retinal OCT cohort.”
This is more precise and avoids implying causality.

Current Approach
“The baseline was refitted with a fifth of its training slices withheld before any gradient step, scored on those slices and an unseen patient…”
This is difficult to parse.
Better structure
“In a separate evaluation-design experiment, 20% of annotated slices from the training patients were withheld before optimization. Each selected checkpoint was evaluated both on those held-out slices and on an unseen patient. The analysis was prespecified at seed 42 and repeated post hoc at seeds 43 and 44.”

Current Conclusion
The conclusion is appropriately cautious, but “therefore essential” is slightly stronger than the small dataset establishes.
Use:
“These findings support explicit reporting of patient independence and aggregation when interpreting retinal OCT segmentation results.”

12. Introduction novelty claim should be more bounded
Current:
“We did not identify a retinal fluid-segmentation study…”
This is safer than claiming none exists, but the manuscript does not describe a systematic literature search.
Recommended wording
“Within the literature reviewed for this study, we did not identify a retinal fluid-segmentation experiment that placed an architecture contrast and an evaluation-design contrast on the same cohort and endpoint.”
This ties the claim to the actual review coverage.

13. Results remain repetitive
The same conclusion appears in:
the abstract;
final Introduction paragraphs;
Sections 3.2, 3.3, 3.4, and 3.5;
Discussion 4.1;
Conclusion;
Tables 3 to 5;
Figures 3 and 4.
Recommendation
Delete Section 3.5 What survives.
It is a narrative summary rather than a distinct result. The information is already reported in Sections 3.1 to 3.4 and belongs in the Discussion.
This deletion would:
reduce repetition;
reduce AI-style rhetorical framing;
shorten the paper;
and improve journal tone.

14. Specific word- and line-level corrections
Introduction
Current
“what they do share is the cohort…”
Use:
“They share the cohort, pipeline, frozen protocol, and endpoint, allowing descriptive comparison on the Dice scale without implying identical uncertainty structures.”

Current
“The second is on its own large enough to account for the whole of the measured contrast.”
This is still causal-sounding.
Use:
“The descriptive change produced by switching aggregation exceeded the seed-42 evaluation contrast, demonstrating that the latter cannot be attributed to patient non-independence alone.”

Methods
Current
“no window crosses from one patient’s volume into another’s”
Correct but unnecessary. A valid OCT stack should obviously not cross patients.
Use:
“Windows were restricted to the source volume and clamped at volume boundaries.”

Current
“Training loss is never consulted…”
Use the more neutral:
“Training loss was not used for early stopping or checkpoint selection.”

Current
“A fourth property governs what the result can be read as…”
Use:
“The evaluation sets also differ in pooling breadth, which limits attribution of the observed contrast.”

Results
Current
“The observed magnitude was larger than the architectural point estimates…”
Use:
“The seed-specific and three-seed descriptive estimates exceeded the architecture point estimates, although they arose from separate experiments with different uncertainty structures.”

Current
“one patient carries 74% of what remains”
This is rhetorically strong and not obviously defined.
Use:
“At seed 44, deleting one patient reduced the estimated contrast by 74%, indicating substantial influence from that patient.”
Name the exact calculation used.

Discussion
Current heading
“What the measurement licenses”
Use a conventional journal heading:
“Interpretation of the evaluation-design contrasts”

Current
“That conclusion rests on the direction…”
Use:
“This interpretation is based on the ordering of the observed point estimates and their sensitivity to aggregation, rather than on a statistically significant contrast between architecture and evaluation effects.”

Recommendations
Current
“measure what it costs on that task”
“Costs” is ambiguous.
Use:
“quantify the resulting change in performance estimates on the study task.”

15. Tables and figure recommendations
Figure 1
The diagram clearly shows nested patient roles and fold allocation.
The caption is too long. Move methodological qualifications into Section 2.4 and keep the caption to approximately 100–130 words.
Figure 2
The architecture figure communicates patient heterogeneity and confidence intervals effectively.
Add the number of seeds to the caption and clarify whether each patient point is averaged across three seeds.
Figure 3
The evaluation-set figure is useful, but only seed 42 is visualized even though the journal result now emphasizes three seeds.
A reviewer may view this as emphasizing the largest estimate.
Recommendation
Either:
show all three seeds in separate panels; or
relabel the figure explicitly as the prespecified seed-42 analysis and accompany it with a small three-seed summary panel.
The latter is preferable.
Figure 4
The figure successfully demonstrates dependence on aggregation.
However, it only reflects seed 42. Clarify this more prominently in the figure title itself, not only in the caption.
Table 3 and Table 4
Add “seed 42” directly to the first column heading or title so these tables cannot be mistaken for three-seed results.
Table 5
The “Below zero” column is useful but may confuse reviewers.
Rename it:
Bootstrap replicates with contrast < 0
This is self-explanatory.

16. References and technical verification
The references are relevant, but final verification is needed for:
the exact publication status of Kim et al. 2026;
the use of an arXiv DOI for the PyTorch NeurIPS paper;
access date and source wording for the Duke dataset page;
consistent JMI reference punctuation;
whether all journal abbreviations follow SPIE style;
whether any paper title or pagination reflects an online-first versus final version.
The current author guidelines contain separate sections for manuscript preparation, tables, artwork, supplementary material, code/data disclosure, conflicts, human-participant use, contributor roles, plagiarism screening, and large-language-model use.
