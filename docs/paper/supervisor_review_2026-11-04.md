# Supervisor's review of the JMI manuscript

Received 4 November 2026 as *JMI Manuscript - draft2 - comments 1.docx*,
authored and last modified by Ali El Moussaoui, 09:39-09:40 UTC.

The file contains no Word comments and no tracked changes: it is a
standalone review, not a marked-up manuscript. Its numbering begins at
section 3, as his October file began at "Critical issue 3".

Transcribed verbatim. Assessment is in `supervisor_review_response.md`.

---

Principal scientific concern

The current “evaluation effect” does not isolate evaluation independence

The manuscript is transparent that the two compared evaluation sets differ in two important ways:

patient independence;

aggregation breadth, meaning 17 slices from eight patients versus 11 slices from one patient.

That disclosure is good. However, the manuscript still repeatedly uses causal language such as:

“pooling lifts the slice-level side”;

“aggregation therefore favors the slice-level side”;

“the asymmetry is what pooling does”;

“the aggregation rule alone moved it far enough to change the sign.”

Those statements are stronger than the design supports.

The +0.1369 quantity is an algebraic difference between two aggregation contrasts:

`0`

It is not an independently randomized estimate of the causal impact of aggregation. Patient composition, lesion burden, number of patients, number of slices, and aggregation rule all differ simultaneously.

Required wording change

Replace:

“The asymmetry, +0.1369, is what pooling does to the eight-patient side over and above what it does to the one-patient side.”

With:

“The difference between the pooled and equal-slice-weight contrasts was +0.1369. This descriptive sensitivity analysis shows that the reported evaluation contrast is highly dependent on the aggregation rule, but it does not isolate a causal aggregation effect because patient composition and pooling breadth also differ between evaluation sets.”

Replace:

“Aggregation therefore favors the slice-level side before non-independence is considered at all.”

With:

“Under pooled Dice, the multi-patient evaluation set receives lesion-area weighting across a broader and more heterogeneous set of slices. This can change the contrast relative to equal slice weighting, but the present design cannot identify how much of that change is attributable to pooling breadth, lesion burden, or patient non-independence.”

This correction should be applied in the abstract, Results 3.3, Discussion 4.1, and the conclusion.

3. Major statistical concern

The ten fold-level contrasts are not fully independent observations

The manuscript calculates a 95% interval for the +0.1098 contrast from ten outer folds. However, the folds reuse the same ten patients repeatedly:

each patient is held out once;

the other patients repeatedly contribute to training;

the slice-level evaluation groups overlap conceptually across folds;

models share substantially overlapping training data.

Therefore, the ten fold-level differences are not ten independent experimental units in the ordinary sense.

The manuscript says that patients are the resampling unit, but it does not explain exactly how this is implemented for the evaluation-design experiment where one side contains slices from eight patients.

Likely reviewer comment

“The confidence interval appears to treat cross-validation fold differences as independent, although training and slice-level evaluation samples overlap substantially between folds. Please justify the resampling procedure or use a hierarchical or repeated-cross-validation analysis.”

Required action

At minimum:

Specify exactly what values were resampled for Table 3.

State whether the ten fold differences were bootstrapped as if independent.

Acknowledge dependence created by overlapping training sets.

Label the interval as a descriptive cross-validation interval if no valid hierarchical model can be implemented.

Avoid interpreting “CI excludes zero” as confirmatory evidence without addressing cross-fold dependence.

Stronger revision recommended for acceptance

Rerun the ten evaluation fits while retaining slice-level predictions, then calculate:

pooled Dice separately for each contributing patient;

patient-balanced mean Dice for the non-independent set;

equal-slice-weight mean;

pooled multi-patient Dice;

and a hierarchical bootstrap that resamples patients first and slices second.

This would materially strengthen the paper and answer the main reviewer objection.

4. Title and framing

Current title

“Evaluation independence and aggregation choices move reported segmentation accuracy further than the tested architectural differences: a controlled measurement on retinal optical coherence tomography”

Problems

Too long.

“Move accuracy” is awkward.

“Controlled measurement” overstates the ability to separate the two effects.

“Accuracy” may be confused with pixel accuracy rather than Dice.

Recommended title

Evaluation Design and Aggregation Can Outweigh Architecture Effects in Retinal OCT Fluid Segmentation

More cautious alternative:

Sensitivity of Retinal OCT Segmentation Results to Patient Independence and Metric Aggregation

The second title is safer for editorial review.

5. Abstract corrections

The abstract is structurally strong and is within the expected 250-word range.

Required corrections

Current

“Both are often unstated.”

This claim is not directly supported by a systematic review of retinal OCT segmentation reporting.

Replace with

“Both choices are not always reported with sufficient detail to reproduce or compare published results.”

Current

“Changing the evaluation design moved the same weights by +0.1098 Dice…”

Replace with

“The pooled-Dice contrast between evaluation on slices from training patients and evaluation on an unseen patient was +0.1098…”

This says exactly what was measured.

Current

“an asymmetry worth +0.1369”

Replace with

“The contrast changed by +0.1369 when pooled aggregation was compared with equal slice weighting.”

Avoid “worth,” which is informal.

Current

“The two are not separable here, which is itself the finding…”

Replace with

“Because patient independence and pooling breadth were not independently varied, their effects could not be separated. The results nevertheless demonstrate that the reported direction and magnitude depend materially on both split definition and aggregation.”

6. Introduction review

Strong aspects

Clear practical problem.

Good distinction between model architecture and evaluation methodology.

Relevant OCT background.

Appropriate use of leakage and segmentation-metric literature.

The final paragraph openly limits the claim.

Lines needing revision

Current

“Adjacent B-scans from one eye image tissue a little over a tenth of a millimeter apart…”

Replace with

“Adjacent B-scans sample retinal tissue at approximately 118 to 128 μm intervals in the cohort used here…”

“Image tissue” is grammatically incorrect.

Current

“A split performed at the level of the slice therefore places near-duplicates on both sides…”

“Near-duplicates” may be too strong. Adjacent B-scans are correlated but not necessarily duplicates.

Replace with

“A slice-level split may therefore place strongly correlated observations from the same volume or patient on both sides of the training boundary.”

Current

“Neither choice is commonly reported.”

Replace with

“Reporting of these choices is inconsistent, and many reproducibility studies indicate that experimental variables needed to reconstruct machine-learning evaluations are incompletely documented.”

The cited 400-paper study is not specific to retinal OCT segmentation.

Current

“What has not been measured, to our knowledge…”

This novelty claim should be bounded.

Replace with

“We did not identify a retinal OCT fluid-segmentation study that directly compared the magnitude of an architecture contrast with the magnitude of changes induced by patient independence and metric aggregation on the same cohort.”

This is more defensible.

7. Methods review

7.1 Data and reference standard

Concern

The paper calls Grader 1 the “reference standard.” With inter-grader Dice of 0.4939, “reference annotation” is safer.

Replace throughout

“reference annotation”

rather than:

“reference standard”

Current

“The union inflates lesion volume and the intersection shrinks it…”

This is mathematically true relative to the component annotations, but “biases” implies knowledge of truth.

Replace with

“The union produces systematically larger masks and the intersection systematically smaller masks than either grader alone; both would redefine the endpoint rather than preserve one grader’s annotation protocol.”

7.2 Model configurations

The model comparison is clearly specified.

A reviewer may ask why adaptation of ImageNet weights from three channels to seven channels does not introduce another difference beyond input dimensionality. Explain:

how kernels were tiled or averaged;

whether scaling was applied;

whether the 2.5D stem initialization preserved activation magnitude;

whether Arm A and Arm B had identical decoder parameterization.

This is currently underdescribed.

7.3 Loss function

The manuscript says class weights were inverse square-root-frequency, normalized, and clamped, but does not report:

the clamp bounds;

whether weights differ by fold;

the exact Dice smoothing constant;

whether logits or probabilities were used;

how empty-fluid slices were treated.

These details are necessary for reproducibility.

7.4 Evaluation design terminology

The manuscript alternates between:

“slice-level evaluation”;

“slice-level split”;

“splitting protocol”;

“patient-non-independent set.”

Use one precise term:

patient-non-independent held-out-slice evaluation

This avoids implying that the complete training/test experiment uses a conventional random slice split.

Figure 3 currently says “both splitting protocols,” but the experiment does not compare two complete training protocols. It compares two evaluation populations for the same checkpoint.

Replace Figure 3 title

The same selected checkpoints evaluated on an unseen patient and on held-out slices from training patients

7.5 “Volumetric Dice” terminology

Only 11 sparse B-scans per patient have annotations. “Pooled volumetric Dice” may imply dense 3D annotation.

Use:

pooled patient-level Dice across annotated B-scans

This is more accurate.

8. Results review

Architecture results

The manuscript appropriately states that every interval includes zero and avoids equivalence claims. Figure 2 communicates patient heterogeneity well.

However, avoid:

“At ten patients this is the expected outcome.”

This sounds like a post-hoc explanation.

Use:

“With ten patients, the intervals were wide relative to the observed mean differences, limiting the ability to distinguish the configurations.”

“Nearly nine times” claim

The calculation is valid:

`0.1098/0.0125=8.780.1098 / 0.0125 = 8.780.1098/0.0125=8.78`

But the two quantities come from different sets of fits:

the architecture comparison uses 90 fits and three seeds;

the evaluation-design comparison uses ten separate fits and one seed.

Therefore, “nine times” is descriptive, not a formal effect-size ratio.

Required wording

“The pooled evaluation-design contrast was descriptively 8.8 times the mean A–B architecture contrast, although the two estimates arose from different fitting experiments and have different uncertainty.”

Aggregation reversal

Figure 4 is the manuscript’s strongest figure because it shows immediately that the result changes direction under a defensible alternative summary.

However, the figure should include uncertainty intervals for all three differences. Currently it shows point estimates only.

Recommended addition

Add paired 95% bootstrap intervals for:

+0.1098;

−0.0271;

+0.0590.

Without intervals, reviewers cannot judge whether the sign reversal is stable or driven by a small number of folds.

9. Figure 1 concern

Figure 1 is visually clear and useful.

However, the figure should make explicit that:

the 17 slice-evaluation images come from eight training patients;

approximately two annotated images per patient are included;

the evaluation sets differ in both patient count and slice count;

windows do not cross the within-volume training/evaluation boundary.

Add this directly to the diagram or caption.
