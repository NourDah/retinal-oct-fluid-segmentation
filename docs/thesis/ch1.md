# Chapter I — Introduction

## 1-1- Background

Diabetic macular oedema is the leading cause of vision loss among working-age adults with diabetes, and the burden is growing rather than shrinking. A pooled analysis of thirty-five population-based studies covering 22,896 people with diabetes found diabetic macular oedema in 6.81% of them, which extrapolates to roughly twenty-one million people worldwide (Yau et al., 2012). More recent modelling projects the diabetic retinopathy population forward to 2045 and finds the same direction of travel (Teo et al., 2021). The condition is treatable, and that is precisely why measuring it matters: anti-vascular endothelial growth factor therapy is now the standard of care for centre-involving oedema (Diabetic Retinopathy Clinical Research Network et al., 2015), and treatment decisions are made repeatedly, on the evidence of repeated imaging.

The imaging modality that made this possible is optical coherence tomography, introduced by Huang et al. (1991) and refined into clinical practice through Fourier-domain acquisition (Wojtkowski et al., 2002), which made dense volumetric scanning fast enough for a clinic. An OCT volume resolves the retina into its layers, and fluid within those layers appears as hypo-reflective space. The relevant compartments have agreed names — intraretinal fluid, subretinal fluid, and pigment epithelial detachment — fixed by an international consensus lexicon (Staurenghi et al., 2014).

What the clinician does with that image, however, is still largely qualitative or reduced to a single number. Central subfield thickness is the measurement that trials and clinics have relied on, and it is a proxy: it reports how thick the retina is at the centre, not how much fluid is where. Persistent thickening under treatment is common and its management is genuinely uncertain (Bressler et al., 2016), which is the clinical situation in which knowing the fluid itself — which compartment, how much, whether it is receding — would change what is done next.

## 1-2- Problem statement

Automated analysis of OCT has largely solved the easier half of this problem and stopped short of the harder half.

Classification is saturated. Models that assign a whole volume or B-scan to a diagnostic category report accuracies above 99% on the public benchmark introduced by Kermany et al. (2018), and that performance has been reproduced often enough that further gains are not informative. The difficulty is that a four-class label does not support anti-VEGF management. Knowing that an eye has diabetic macular oedema does not tell a clinician whether the fluid is responding.

Segmentation addresses the right quantity. It produces per-pixel fluid maps from which volumes can be computed, and the field has matured from graph-based and kernel-regression methods (Chiu et al., 2015) through encoder-decoder convolutional networks (Ronneberger et al., 2015; Venhuizen et al., 2018) to transformer hybrids and a public challenge with a shared benchmark (Bogunović et al., 2019). But most of this work stops at the Dice coefficient. It demonstrates that fluid can be delineated; it does not derive a clinical finding from the delineation, and it does not publish the calibration from a measured fluid quantity to a decision. The exception, De Fauw et al. (2018), bridges the two — and does so with a second network at three-dimensional cost.

A second gap runs alongside the first, and it is the one a management information systems thesis is placed to address. Architectural choices in medical image segmentation are routinely justified by accuracy alone, while the resource cost of obtaining that accuracy is reported incidentally or not at all. Memory requirements in particular are stated as graphics memory in passing, without the batch size at which they were measured, which makes them incomparable. For a deployment decision — which configuration should a clinic actually run, on the hardware it actually has — that is the missing half of the evidence.

This study therefore asks a narrower question than the literature usually asks, and answers it more completely: what does inter-slice context cost, what does it buy, and does a clinical finding derived from the segmentation separate disease from health on a cohort the model has never seen?

## 1-3- Research questions

- **RQ1.** Does inter-slice context improve fluid segmentation enough to justify its resource cost?
- **RQ2.** What memory budget justifies which architecture?
- **RQ3.** How much does the splitting protocol inflate reported performance, and does that inflation exceed the difference between architectures?
- **RQ4.** Can a clinically useful volume-level finding be derived from segmentation output by a calibrated threshold?

## 1-4- Hypotheses

The manual requires hypotheses stated as relationships between independent and dependent variables, with the null hypothesis given. The independent variables in this study are the compute mode (two-dimensional against two-and-a-half-dimensional at a window of K=3), the encoder (ResNet-18 against ResNet-50), and the data-splitting protocol (patient-level against slice-level). The dependent variables are per-patient intraretinal fluid Dice, peak resident memory, per-epoch wall-clock cost, and — for the derived finding — sensitivity and specificity.

One methodological commitment applies to all five and is stated here rather than defended later. With ten annotated patients, a superiority test cannot be powered to detect the differences at stake; a null result would be indistinguishable from an underpowered one. The hypotheses are therefore stated in the manual's variable form and evaluated as **estimation with confidence intervals**, not as significance tests. An interval containing zero is reported as an inconclusive difference at this sample size, and never as evidence that two configurations perform alike. This follows the supervisory instruction of 8 October 2026, which identified a contradiction in an earlier draft that had predicted an effect smaller than seed variability and then proposed to test it for superiority.

### 1-4-1- H1 — inter-slice context and segmentation accuracy

At matched encoder, image size and effective batch size, the compute mode changes per-patient intraretinal fluid Dice by an amount to be estimated with a confidence interval.

**H1₀.** There is no relationship between compute mode and per-patient Dice: the paired per-patient difference between the two-dimensional and two-and-a-half-dimensional arms is zero.

### 1-4-2- H2 — capacity, memory and the frontier

Across the three configurations, accuracy and peak resident memory define a frontier on which one configuration dominates another when it is at least as accurate at no greater peak memory. Where neither dominates, incremental cost is reported with its uncertainty.

**H2₀.** There is no relationship between configuration and the accuracy–memory pairing: no configuration dominates any other, and the incremental cost of accuracy is indistinguishable from zero.

The earlier formulation of H2 as a ratio of Dice gained per megabyte was withdrawn before any fit was run, because a ratio becomes unstable when its denominator is small, and a preliminary observation suggested the denominator would be small. Pareto dominance with bootstrapped incremental cost requires no such division.

### 1-4-3- H3 — a host-specific selection rule

If a memory budget exists at which the frontier-optimal configuration changes, that crossover is an empirical property of the tested host and the three tested configurations.

**H3₀.** There is no relationship between the available memory budget and which configuration is frontier-optimal.

H3 is secondary and explicitly local. With one CPU-only machine and three configurations, any crossover value may be a property of this hardware rather than of the architectures, so the selection rule implemented in the application is presented as a host-specific policy prototype with uncalibrated thresholds.

### 1-4-4- H4 — the splitting protocol and reported performance

Slice-level splitting inflates apparent segmentation performance relative to patient-level splitting, by an amount to be estimated with a confidence interval.

**H4₀.** There is no relationship between splitting protocol and reported Dice: the paired per-patient difference between a slice-level and a patient-level evaluation of the same weights is zero.

### 1-4-5- H5 — from measurement to finding

A volume-level finding, obtained by thresholding the peak single-B-scan intraretinal fluid area, separates diabetic macular oedema from control eyes on an independent cohort, at a sensitivity and specificity to be estimated with confidence intervals on a held-out half.

**H5₀.** There is no relationship between the thresholded fluid measurement and the volume-level diagnosis: sensitivity and specificity do not differ from chance.

Two points about H5 are stated in advance. The decision statistic is the peak area on a single B-scan rather than a volume summed across slices, because in the validation cohort the number of B-scans per volume is confounded with the diagnosis — controls average 31.7 scans against 22.1 for cases — so any quantity summed over slices would partly measure the acquisition protocol rather than the eye. And the finding is reported as a thresholded measurement of segmented fluid, phrased as fluid being present and consistent with oedema, never as a diagnosis.

## 1-5- Scope and delimitations

This study is Phase 1 of a three-phase programme agreed with the supervisor, and its boundaries are deliberate.

- **Intraretinal fluid only.** The training cohort contains no subretinal fluid and no pigment epithelial detachment, so the segmentation head is two-class and the reported macro Dice is intraretinal fluid Dice. The four-class path remains in the code for later phases.
- **Two-dimensional against two-and-a-half-dimensional.** There is no three-dimensional arm. The host cannot run one at protocol resolution, and the training cohort's sparse annotation — eleven annotated B-scans per patient out of sixty-one — cannot supply dense volumetric supervision in any case. A reduced-resolution three-dimensional run was rejected as an unfair comparator. The infeasibility is reported as a finding, because it demonstrates directly that resource availability constrains architectural choice, which is this thesis's own argument.
- **Two cohorts, two roles.** The Duke dataset trains and scores the segmentation and is the only source of pixel annotation. The Noor Eye Hospital cohort carries one diagnosis per volume and no masks; it validates the derived finding and trains nothing.
- **No cross-vendor claim.** The RETOUCH dataset could not be obtained, and both available cohorts were acquired on Heidelberg Spectralis devices, so cross-vendor generalisation is a stated limitation and not a hypothesis.
- **Pixel units, not millimetres.** Physical voxel spacing could not be recovered for the validation cohort, so fluid is measured in pixel units on each B-scan's native grid, and the H5 result is labelled exploratory with acquisition heterogeneity stated as a limitation.

## 1-6- Significance

The contribution is not a new architecture. It is a measured accuracy–resource frontier for a clinically meaningful segmentation task, obtained under a protocol frozen before the experiments ran, together with the research information system that produced it.

That system is the instrument, not the contribution, and the distinction matters for how this thesis should be read. The application exists so that the measurements are reproducible and the governance is enforced rather than described: the training endpoint is restricted by a server-side role dependency rather than by hiding a button, the segmentation head is checked against the labels actually present in the data before a run starts, and a demonstration report states whether the volume shown was in the model's training set. For a management information systems thesis, the system's value lies in making a claim auditable.

Three findings in the chapters that follow were produced by that discipline rather than despite it, and they are the reason the thesis has something to say about method as well as about architecture. An early version of the experiment selected its checkpoint on the same patient it then reported, which would have inflated every number unequally between arms. The experiment's primary endpoint was for a time computed in a way that varied with the evaluation batch size. And the training pipeline did not seed what the protocol said it seeded, so two runs of an identical configuration differed by more than the effect being measured. Each was found before results were reported, each is documented with the evidence, and the literature on leakage and reproducibility suggests none of them is unusual (Kapoor & Narayanan, 2023; Gundersen & Kjensmo, 2018).

## 1-7- Structure of the thesis

Chapter II reviews the clinical and technical literature in four strands: the condition and its management, the imaging modality and its physics, automated analysis from classification through segmentation, and the evaluation and reproducibility practices that determine whether a reported number means anything. Chapter III sets out the methodology: the frozen protocol and its amendment record, the two cohorts and their provenance, the application as instrument, the models, the training implementation, the endpoints and the statistical plan, and the threats to validity declared before results existed. Chapter IV reports the results and discusses them. Chapter V concludes and recommends.

## 1-8- Ethical considerations

Both cohorts are published, de-identified research datasets, and this study involved no patient contact, no recruitment and no access to identifiable records. The Duke dataset is used under the terms of its publication (Chiu et al., 2015) and the validation cohort likewise; neither is redistributed by this work, and the repository that accompanies the thesis excludes both the source images and the derived annotation masks for that reason. The study is methodological, and nothing in it was used to inform the care of any patient.

One ethical point belongs with the results rather than with the data. The application produces a report that names a clinical condition, and an uncalibrated threshold must not be allowed to read as a diagnosis. The interface therefore carries two wordings, keyed on whether the frozen calibrated rule is in force: condition-linked screening language is available only when it is, and against a placeholder threshold the finding reads as a measurement, with the condition named only in order to say that it is not being inferred.
