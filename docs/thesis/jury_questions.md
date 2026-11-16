# Jury questions, with one-line answers

Defence preparation. Every number here is the number the thesis reports; the
section is named so you can turn to it if pressed. Answers are deliberately one
line — say the line, then stop and let them follow up.

The three sentences to never drift from:

- **H1:** context did not pay for itself here — +0.0125 Dice, interval crossing zero.
- **H4:** directionally consistent, statistically inconclusive — never "supported", never "evaluation design inflates Dice by 0.110".
- **H5:** calibrated but not usable — 0.44 sensitivity, and the system declines to apply it.

---

## 1 · The result, and what it establishes

**"What is the contribution in one sentence?"**
Two magnitudes measured on one cohort under one frozen design: what inter-slice context buys, and what the evaluation protocol moves — with the resource cost of each attached.

**"So what did you find?"**
That the cheapest configuration sits on the frontier, and that the choice of evaluation protocol moved the reported number by more than the choice of architecture did.

**"Is a negative result a result?"**
Yes — the field reports accuracy and not cost, so a measured interval saying context did not pay for itself on this host is information no accuracy-only paper supplies.

**"Why should anyone care about +0.0125 Dice?"**
Because it came with +24.4% compute per epoch, and that is a trade an engineer with a memory budget has to make and currently has no number for.

**"Did you beat the state of the art?"**
No, and I never set out to — the comparison is between my own three arms under one protocol, because a cross-paper Dice comparison is exactly what Chapter II shows cannot be trusted.

**"Which of your five hypotheses were supported?"**
H1 inconclusive, H2's criterion met for one pair of arms, H3 met locally, H4 directionally consistent but statistically inconclusive, H5's null rejected but the rule not clinically useful — Table 4-9 states all five in one line each.

**"So four of the five are inconclusive?"**
Four of the five return intervals that contain zero or are wide enough to be compatible with substantially different effects, and §5-2 says sample size dominates everything — the exception is H5, whose interval on Youden's J excludes zero.

**"Then what survives?"**
The ordering and the cost axis: 2.5D costs about 24% more per epoch with no demonstrable accuracy advantage, ResNet-50 costs +730.7 MB and +122%, and both of those separations are clear.

---

## 2 · The sample, and the data

**"Why only ten patients?"**
Because Duke's is the only public cohort with pixel-level intraretinal fluid masks that I could obtain; RETOUCH was unobtainable and Kermany has labels, not masks.

**"Ten patients is not enough."**
Agreed, and §5-4 names it as the binding limitation — which is why every accuracy claim is reported as an interval and none as a test.

**"Why not train on the Noor cohort too?"**
It has one diagnosis per volume and no masks, so it can validate a derived finding but cannot supervise a segmentation.

**"How many annotated images is that really?"**
110 B-scans — eleven of the sixty-one in each of ten volumes.

**"Is the annotation dense?"**
No, and that is why there is no volumetric evaluation: the 2.5D arm is supervised on a centre slice whose neighbours are unlabelled.

**"Whose annotations are you learning?"**
Grader 1's, from Chiu et al. 2015, and I say so wherever I report Dice.

**"Did you redistribute patient data?"**
No — neither cohort is redistributed by this work, and the figures built from patient scans are regenerated locally from a committed script rather than committed as images.

---

## 3 · Method and protocol

**"How did you split the data?"**
Nested leave-one-patient-out: ten outer folds, eight patients training, one patient for early stopping and checkpoint selection, one patient read exactly once as the test set.

**"Why nested?"**
Because the first version was not — early stopping ran on the held-out patient, which is leakage, and every result from before the fix was discarded (§3-6, Appendix B).

**"Why is that leak worth admitting?"**
Because it is the same class of error H4 is about, found in my own pipeline, which is the strongest evidence I have that the question matters.

**"Were the folds independent?"**
No — the ten models share nine of their ten training patients, so every accuracy interval is narrower than it should be, and §5-4 says so.

**"Did you look at the test data more than once?"**
No; the single-look rule was written into the frozen design, and the Noor held-out half was read exactly once after the threshold was locked.

**"What stopped you changing the design after seeing results?"**
A frozen design with an amendment record — one amendment was made, before the final fits, and Appendix B lists what it changed and what it explicitly did not.

**"Why confidence intervals rather than p-values?"**
Because at ten patients a non-significant result is indistinguishable from an underpowered one, so §1-4 commits in advance to estimation and never reports a null as equivalence.

**"How many models did you train?"**
Ninety fits — three arms, ten folds, three seeds — on one laptop with no GPU.

---

## 4 · H4 — the one they will push on

**"You report +0.110 and then call it inconclusive. Which is it?"**
Both, and they do not conflict: the direction holds at every seed and under the deletion of every fold, while the size roughly halves between seeds and the interval contains zero once patients and then slices are resampled.

**"Then why keep +0.110 at all?"**
Because it is the estimate at the seed I declared in advance, and deleting a pre-specified result because two later seeds weakened it would be the selective reporting the thesis criticises.

**"What are the other seeds?"**
+0.058 and +0.049, against +0.110 at the declared seed — a three-seed mean of +0.072.

**"Could another analysis have recovered significance?"**
Very likely one could, and that is why I stopped — picking a resampling scheme after seeing which one clears zero is how a null becomes a positive.

**"Is the 0.110 just an aggregation artefact?"**
Partly, and I measured that: under equal slice weighting the effect reverses to −0.027, and the pooling asymmetry alone accounts for +0.137.

**"So does slice-level splitting inflate Dice or not?"**
On this cohort, in the direction everyone assumes, at a magnitude this cohort cannot pin down — and the honest form of that sentence is the finding.

**"Why does it matter if the number is uncertain?"**
Because its direction is consistent and its central estimate is roughly six times the architectural effect I set out to measure, so a reader comparing published Dice figures across papers is comparing protocols as much as models.

---

## 5 · The model and the code

**"Is this nnU-Net?"**
No — I cite nnU-Net as literature; I implemented a U-Net directly, because the comparison required exactly one variable to change between arms.

**"What is the architecture?"**
A U-Net: a torchvision ResNet-18 or ResNet-50 encoder with ImageNet weights, four decoder blocks with skip concatenation, and a 1×1 head to four classes.

**"How does it know what fluid is?"**
It does not know anything — for each pixel it outputs four numbers and takes the largest; what it learned is the appearance signature, entirely from the grader's masks.

**"Where is the decision made?"**
One line: `logits.argmax(dim=1)` in `training/inference.py` — there is no threshold on the multiclass head and no post-hoc rule.

**"Why skip connections?"**
The deep path decides it is fluid and the skip path decides where its boundary falls; at stride 32 a fluid pocket is two pixels wide.

**"What loss?"**
Half cross-entropy, half macro soft Dice — cross-entropy gives gradient everywhere but is swamped by background at 0.1–2% lesion, and Dice is indifferent to how much background there is.

**"Why exclude absent classes from the Dice term?"**
Because Duke carries only IRF, and scoring two permanently absent compartments made the loss read about 0.63 while IRF sat at 0.06.

**"What exactly differs between 2D and 2.5D?"**
The input channel count of the first convolution, 1 against 7 — same encoder, decoder, head and loss; `training/unet25d.py` is thirty lines, twenty of them docstring.

**"Then why is it not 3D?"**
There is no convolution across the slice axis; the neighbours enter as channels, are mixed by the first convolution and then forgotten.

**"Is the comparison really one variable?"** *(volunteer this before being asked)*
Not quite — the stem tiles the averaged ImageNet kernel without dividing, so the seven-channel arm starts at about seven times the pre-activation scale, and I report that as a confound rather than claiming a clean single variable.

**"Why U-Net and not a transformer?"**
Ten patients — a transformer has far more parameters and less inductive bias, and would be the wrong instrument at this sample size.

**"Why ImageNet weights for medical images?"**
Early layers learn edges and texture, which transfer; with 110 annotated B-scans an encoder from scratch is not realistic, and all arms take the same weights so the choice cannot favour one.

**"Why no data augmentation?"**
It is a policy, not an omission — augmenting one arm and not the other confounds the comparison, and augmenting both adds a variable this study did not budget to measure.

**"Could you show us the code?"**
`training/unet2d.py` is seventy-five lines; the whole training and evaluation path is in the repository and the thesis names the file for every claim.

---

## 6 · The resource axis

**"How do you measure memory and time credibly on a laptop?"**
With five interleaved repeats per arm reported as medians with ranges, because the same identical fit measured 142.5 MB apart between repeats and the host throttles after about three hours.

**"Isn't a single machine a weak basis?"**
Yes, and H3 is labelled a secondary system-design objective for that reason — the crossover near 1.7 GB is a fact about this host, not about architectures.

**"Would a GPU change your conclusion?"**
It would change H3's crossover and make the 3D arm answerable; it would not change H1's accuracy interval, because that is a property of the data and the sample size, not of the hardware.

**"Why is there no 3D arm?"**
Three reasons, and any one is sufficient: the host cannot run it at full resolution, the annotation is too sparse to supervise it, and a reduced-resolution version would not be a fair comparator.

**"Isn't 6.3 MB a meaningless difference?"**
Yes — against a 5.7 MB within-arm range it is a hair outside the noise, so I report memory as indistinguishable between 2D and 2.5D and let the compute axis carry the claim.

---

## 7 · The clinical side, and H5

**"Can your system diagnose DME?"**
No — it reports a measurement of segmented fluid against a stated threshold and names the condition only in order to say that no diagnosis is being drawn from it.

**"How good is the threshold rule?"**
Sensitivity 0.44 and specificity 0.96 on the held-out half, with Youden's J 0.40 — which misses fourteen of twenty-five affected eyes.

**"Why does it miss them? What goes wrong in those fourteen eyes?"**
The cut of 1908 px² was calibrated on a half whose oedema eyes carry a median peak area of 2732 px² and applied to a half whose median is 1858 — fifty pixels below the cut — so by definition more than half of them fall underneath it.

> **If they push further.** Specificity survived because controls sit at 410 and 296 px² in the two halves, nowhere near the cut, so all the damage lands on sensitivity (§4-7-5). But §4-7-6 calls the severity shift and the threshold placement *likely contributors*, not established causes, and three things cannot be ruled out: segmentation error on those volumes, which is uncheckable because Noor carries no pixel masks; unmeasured differences between the halves in acquisition, field of view or image quality; and disease features that a peak single-slice area does not capture, since an eye with diffuse low-grade fluid across many slices can be genuinely oedematous and never produce one large cross-section.
>
> **Why the split did not balance for it.** It was stratified by class alone, and severity could not have been balanced in advance because severity is measured *by the model*, which did not exist when the split was frozen; §4-7-6 reports the imbalance rather than correcting it, on the ground that re-rolling a frozen split until its covariates oblige is the habit freezing exists to prevent.
>
> **The line to close on, from §4-7-8.** The design evaluates the pipeline end to end, so a poor figure cannot be attributed to the segmentation, the measurement or the threshold — what was measured is their composition and not their parts. What I can show is that the two halves differ in measured severity, that the cut falls fifty pixels above the held-out median, and that both facts point in the direction the result took. Then stop: declining to name a single cause is the stronger answer.

**"Then what use is it?"**
As a worked example of calibrating and refusing a rule: the system loads the threshold, verifies its provenance, declines to apply it, and prints why on the report.

**"Why Youden's J as the null?"**
Because "no better than chance" can be written four different ways on a balanced cohort, and a null a result can be tested against has to be a single quantity.

**"Why a peak single-slice area rather than a fluid volume?"**
Because in the Noor cohort slice count is confounded with diagnosis — 31.7 scans for controls against 22.1 for cases — so anything summed over slices partly measures the acquisition protocol.

**"Why pixels and not cubic millimetres?"**
The Noor exports do not carry recoverable voxel spacing, so printing millimetres would look authoritative and mean nothing.

**"Could the rule be better than 0.44?"**
On the half it was calibrated on it read 0.68 sensitivity at 1.00 specificity with J = 0.68, against 0.44 and 0.96 with J = 0.40 held out — the same rule looks nearly twice as discriminative when calibrated and reported on the same volumes, which is the H4 lesson appearing a second time.

**"Is your segmentation good enough to be clinically useful?"**
It reproduces one annotator's conventions at a Dice above the 0.4939 the two human graders achieve with each other, which is the context for every figure I report and not a claim of human-level segmentation.

**"Two experts only agree at 0.49?"**
On this cohort, yes, and that is why I report inter-grader Dice at all — a Dice figure without it is uninterpretable.

---

## 8 · The system

**"Why build a web application for a measurement study?"**
It is the instrument, not the contribution — it is what makes a run reproducible, records which split a volume came from, and holds the wording to what was measured.

**"What does the exposure line do?"**
It states, from the checkpoint's own recorded split, whether the volume on screen was in that model's training set, validation set, or unseen — because a score on a memorised volume looks far better than the model is.

**"Is it safe to use on patient data?"**
Everything behind data is behind a session, accounts are created from the command line rather than by self-registration, and three separate places state that it is research software and not a diagnostic device.

**"Did building it find anything?"**
Two interface defects that no amount of code reading would have found; they appeared only when the application was driven against a real result, which is itself a finding about instruments.

---

## 9 · Scope, limitations, and what next

**"What are the limitations?"**
Eight, declared in Chapter III before results existed: ten patients, overlapping folds, sparse annotation, one reference annotator, one host with no GPU, pixel units for the derived finding, a single-centre validation cohort with an uncontrolled covariate, and no cross-vendor evidence.

**"Does it generalise to other scanners?"**
Unknown, and stated as unknown — both cohorts are Heidelberg Spectralis, and RETOUCH, which would have given a second vendor, was unobtainable.

**"Are your four literature gaps gaps in the field?"**
They are gaps in the literature this review indexed — two databases plus what citation from them reached — and §2-7 says so in those words; a study answering any of them may exist in a venue the search did not cover.

**"What would you do with more resources?"**
More patients first, not a bigger model — the intervals are wide because of the sample, not because of the architecture.

**"What is the next phase?"**
Phase 2 is the manuscript, Phase 3 widens the cohort and the vendor coverage; the three-dimensional arm is deferred to a host that can run it, with its infeasibility here reported as a finding rather than hidden.

**"If you repeated this, what would you change?"**
Divide the tiled stem kernel by the channel count, and pre-register the resampling scheme for H4 alongside the seed.

---

## 10 · The awkward ones

**"Your title says diagnosis accuracy. You did not measure that."**
Correct, and §1-5 says so — the title is the phrase the work was registered under before any experiment ran, and the text states plainly that what was measured is annotation agreement and group separation, not diagnostic accuracy.

**"Did you use AI to write this?"**
I used it as a tool for drafting and for building the verification scripts; every number in the thesis is traceable to a result file in the repository, and the verifiers are there so that any claim can be checked against the data rather than taken on trust.

**"Why did you send a second copy of the thesis?"**
Because after the three-seed re-run I sharpened how the H4 verdict is worded in nine places and added one paragraph to §4-6-6 saying which analysis governs — no figure moved and nothing was re-run.

**"Isn't this mostly engineering?"**
The engineering is the instrument; the contribution is two magnitudes measured under a design frozen in advance, with the cost of each attached and the uncertainty of each reported.

**"What is the single weakest point of the thesis?"**
Ten patients with overlapping folds — it is why no accuracy interval in the thesis is confirmatory, and I would rather name it than have it found.
