# Automated Intraretinal Fluid Segmentation on OCT: A Measured Accuracy–Resource Frontier

Oct 17, 2026 · @NourD

Master's thesis, Lebanese University, Faculty of Economics and Business Administration. All five chapters, drafted against the frozen Phase 1 design (revision 37) and the completed experimental results. Formatting follows the faculty manual: Times New Roman 12, line spacing 1.5, APA referencing, international decimal numbering.

> **LEBANESE UNIVERSITY**
>
> **Faculty of Economics and Business Administration**
>
> &#91; DEPARTMENT / BRANCH — to confirm \]

> **Automated Intraretinal Fluid Segmentation on Optical Coherence Tomography:**
>
> **A Measured Accuracy–Resource Frontier**

> A thesis submitted in partial fulfilment of the requirements for the degree of
>
> **\[ Master's in Business Computer / Management Information Systems — to confirm the exact awarded title \]**

> **Submitted by**
>
> Nour Daher

> **Supervised by**
>
> &#91; SUPERVISOR NAME AND TITLE — to supply \]
>
> &#91; CO-SUPERVISOR, if any \]

> **Academic year 2026–2027**
>
> October 2026

## Front matter

The order and wording below follow the completed thesis from this faculty supplied as the structural model, rather than the manual read in the abstract. Front matter is numbered in lower-case roman numerals; Chapter I begins the arabic sequence at 1. Bracketed fields are for completion and are not guessed at.

### Page i — Title page

Text only, centred. The model thesis carries no logo, so one is optional rather than required; if the faculty supplies a template containing it, it belongs above the first line.

> LEBANESE UNIVERSITY
>
> FACULTY OF ECONOMICS AND BUSINESS ADMINISTRATION
>
> Branch: \[ BRANCH — the model thesis reads "First Branch" \]

> Automated Intraretinal Fluid Segmentation on Optical Coherence Tomography: A Measured Accuracy–Resource Frontier

> Senior Research Project to fulfill the requirements of the Master's Degree in Economics and Business Administration
>
> Major: \[ MAJOR — the model thesis reads "Business Computer" \]

> Prepared by
>
> Nour Daher

> Committee Members
>
> Supervisor: \[ NAME \]
>
> Reader: \[ NAME \]
>
> Reviewer: \[ NAME \]

> Academic Year: 2026–2027
>
> Location: Lebanon

### Page ii — Copyright notice

The faculty's own wording, as the model thesis reproduces it.

> The Faculty of Economics and Business Administration at the Lebanese University does not intend to give any approval or disapproval to the opinions expressed in the dissertations and in the senior projects: these opinions must be considered as specific to their authors.

### Page iii — Acknowledgments

*\[ Draft. The names in brackets are to be filled, and the closing paragraph replaced with your own. \]*

This thesis owes its shape to my supervisor, \[ NAME \], whose insistence that the design be frozen before any experiment ran is the reason its results can be defended at all. The decisions that mattered most here were not mine. To raise the epoch budget rather than let an arbitrary cap decide an outcome. To rerun ninety fits, at considerable cost in time, once the primary endpoint proved to depend on the evaluation batch size. To select the clinical threshold by a rule that could not be accused of having been tuned toward either kind of error. To document a literature search rather than assert a gap, which cost this review one of its claims and left the rest stronger. Each of those corrections made the work harder and better, in that order.

I thank \[ NAME \] and \[ NAME \] for serving as reader and reviewer, and for the time that reading a thesis of this length properly demands.

This study could not have been carried out at all without two groups of researchers who published their data for other people to use. Chiu, Allingham, Mettu, Cousins, Izatt and Farsiu released the Duke diabetic macular oedema cohort together with two independent graders' annotations — which is the only reason the agreement achievable on this task could be measured here rather than assumed. Rasti, Rabbani, Mehridehnavi and Hajizadeh released the Noor Eye Hospital cohort, which this study has repurposed for a question its authors did not set. Neither group gained anything by making their work reusable, and that willingness is the quiet condition on which research of this kind depends.

I thank the Faculty of Economics and Business Administration at the Lebanese University for a programme in which a management information systems thesis could be a measurement study, and for a structure of supervision that caught three errors no output of mine would have revealed.

&#91; Closing paragraph — family, friends, anyone who carried the parts of this year that do not appear in any chapter. This one should be yours. \]

### Page iv — Dedication

*\[ Draft, and a placeholder only: a dedication written by somebody else is not a dedication. Replace it. \]*

> To my family, who carried the parts of this year that appear in none of these chapters.

### Page v — Title page, short form

> Automated Intraretinal Fluid Segmentation on Optical Coherence Tomography: A Measured Accuracy–Resource Frontier
>
> Nour Daher
>
> Master's Thesis (Research) — \[ MAJOR \]

### Pages vi onward — Table of contents

Generated from the chapter headings, with dotted leaders and page numbers, listing the front matter in roman numerals and the chapters and appendices in arabic. The model thesis runs its contents across six pages and includes the appendices down to their sub-items.

The model thesis carries **no separate list of tables or list of figures**, and its contents page covers both. This document carries 26 tables — 21 in the chapters and five in the appendices — and nine figures against her smaller count, so both lists are included here. They follow the contents page.

### List of tables

Page numbers are inserted at typesetting, from Word's caption index rather than by hand, so that a table moved during final layout cannot leave a stale entry behind.

Table 2-1. The six database queries, and what each returned.

Table 2-2. Screening summary: the principal sources retained.

Table 2-3. Segmentation and pipeline literature.

Table 2-4. Classification literature, and the saturation it shows.

Table 2-5. The four gaps, and the research questions that address them.

Table 3-1. The stage gates in detail: each stage, its gate criterion, and the failure it blocks.

Table 3-2. The two cohorts, and the role each can play.

Table 3-3. The three arms, and what each one tests.

Table 4-1. Engineering completion checks on the ninety-fit sweep.

Table 4-2. Fits discarded under the invalidation list fixed in advance, and what each discard cost.

Table 4-3. Pooled per-patient intraretinal fluid Dice, by arm.

Table 4-4. Paired comparisons between arms, with percentile and BCa intervals.

Table 4-5. Seed variability within each arm.

Table 4-6. Accuracy, precision, recall and F-scores by arm.

Table 4-7. The instrument repeat: five identical fits per arm, interleaved.

Table 4-8. The accuracy–resource frontier.

Table 4-9. Leakage: the same weights scored under both splitting protocols.

Table 4-10. Peak single-B-scan fluid area by class, calibration half.

Table 4-11. The held-out result, read once.

Table 4-12. Measured disease severity in the two validation halves.

Table 4-13. Exploratory calibration-set sensitivity analysis.

Table 4-14. Summary of hypothesis outcomes.

Table A-1. The frozen parameters.

Table B-1. Amendment 1: the epoch budget before and after.

Table C-1. Verification verdict counts.

Table C-2. Entries requiring correction, withdrawal or action.

### List of figures

All nine figures are vector drawings generated from the result files by a single script, so a re-analysis regenerates them rather than leaving a figure disagreeing with the table beside it.

Figure 3-1. Data lineage: from the two source archives to the reported endpoints.

Figure 3-2. The stage gates, and what each one blocks.

Figure 3-3. Lesion burden across the ten Duke patients, spanning a twenty-fold range.

Figure 3-4. The one variable H1 changes: the input window of the 2.5D arm.

Figure 3-5. Nested leave-one-patient-out, and the leak it closes.

Figure 4-1. Per-patient paired differences for H1, with every paired interval.

Figure 4-2. The accuracy–resource frontier.

Figure 4-3. The same ten sets of weights scored under both splitting protocols.

Figure 4-4. The calibration-half trade-off between sensitivity and specificity.

### Abstract, résumé and keywords

These come **after** the contents in the model thesis, not before it: English abstract, then the Arabic résumé, then a page carrying keywords, the JEL classification and the list of abbreviations. All three are still to be written.

The abbreviations page is worth more here than in the model thesis, because this study runs on initialisms a business-faculty jury will not know: OCT, DME, IRF, SRF, PED, VEGF, ETDRS, LOPO, Dice, CI, GFLOPs.

### A difference from the model thesis worth deciding deliberately

The model thesis cites numerically, in square brackets. This thesis cites in APA author–date form, because the faculty manual mandates APA and because the verification ledger is organised by author and year. Two theses from the same faculty therefore differ on this point, and the discrepancy should be settled early rather than discovered at the defence. Converting 48 references from APA to numeric late would be costly and error-prone, so the question is worth asking early.

## Chapter I — Introduction

### 1-1- Background

Diabetic macular oedema is the leading cause of vision loss among working-age adults with diabetes, and the burden is growing rather than shrinking. A pooled analysis of thirty-five population-based studies covering 22,896 people with diabetes found diabetic macular oedema in 6.81% of them, which extrapolates to roughly twenty-one million people worldwide (Yau et al., 2012). More recent modelling projects the diabetic retinopathy population forward to 2045 and finds the same direction of travel (Teo et al., 2021). The condition is treatable, and that is precisely why measuring it matters: anti-vascular endothelial growth factor therapy is now the standard of care for centre-involving oedema (Diabetic Retinopathy Clinical Research Network et al., 2015), and treatment decisions are made repeatedly, on the evidence of repeated imaging.

The imaging modality that made this possible is optical coherence tomography, introduced by Huang et al. (1991) and refined into clinical practice through Fourier-domain acquisition (Wojtkowski et al., 2002), which made dense volumetric scanning fast enough for a clinic. An OCT volume resolves the retina into its layers, and fluid within those layers appears as hypo-reflective space. The relevant compartments have agreed names — intraretinal fluid, subretinal fluid, and pigment epithelial detachment — fixed by an international consensus lexicon (Staurenghi et al., 2014).

What the clinician does with that image, however, is still largely qualitative, or else reduced to a single number. Central subfield thickness is the measurement trials and clinics have relied on, and it is a proxy: it reports how thick the retina is at the centre, not how much fluid there is or where. Persistent thickening under treatment is common and its management genuinely uncertain (Bressler et al., 2016), and that is exactly the situation in which knowing the fluid itself — which compartment, how much, whether it is receding — would change what is done next.

### 1-2- Problem statement

Automated analysis of OCT has largely solved the easier half of this problem and stopped short of the harder half.

Classification is saturated. Models that assign a whole volume or B-scan to a diagnostic category report accuracies above 99% on the public benchmark introduced by Kermany et al. (2018), and that result has been reproduced often enough that further gains are no longer informative. The difficulty is that a four-class label does not support anti-VEGF management: knowing that an eye has diabetic macular oedema does not tell a clinician whether the fluid is responding to treatment.

Segmentation addresses the right quantity. It produces per-pixel fluid maps from which volumes can be computed, and the field has matured from graph-based and kernel-regression methods (Chiu et al., 2015) through encoder–decoder convolutional networks (Ronneberger et al., 2015; Venhuizen et al., 2018) to transformer hybrids and a public challenge with a shared benchmark (Bogunović et al., 2019). But most of this work stops at the Dice coefficient. It demonstrates that fluid can be delineated; it does not derive a clinical finding from the delineation, and it does not publish the calibration from a measured fluid quantity to a decision. The exception, De Fauw et al. (2018), bridges the two — and does so with a second network, at three-dimensional cost.

A second gap runs alongside the first, and it is the one a management information systems thesis is placed to address. Architectural choices in medical image segmentation are routinely justified by accuracy alone, while the resource cost of obtaining that accuracy is reported incidentally or not at all. Memory requirements in particular are mentioned as graphics memory in passing, without the batch size at which they were measured, which makes them incomparable between papers. For a deployment decision — which configuration should a clinic actually run, on the hardware it actually has — that is the missing half of the evidence.

This study therefore asks a narrower question than the literature usually asks, and answers it more completely: what does inter-slice context cost, what does it buy, and does a clinical finding derived from the segmentation separate disease from health on a cohort the model has never seen?

### 1-3- Research questions

- **RQ1.** Does inter-slice context improve fluid segmentation enough to justify its resource cost?
- **RQ2.** What memory budget justifies which architecture?
- **RQ3.** How much does the splitting protocol inflate reported performance, and does that inflation exceed the difference between architectures?
- **RQ4.** Can a clinically useful volume-level finding be derived from segmentation output by a calibrated threshold?

### 1-4- Hypotheses

The manual requires hypotheses stated as relationships between independent and dependent variables, with the null hypothesis given. The independent variables here are the compute mode (two-dimensional against two-and-a-half-dimensional at a window of K=3), the encoder (ResNet-18 against ResNet-50), and the data-splitting protocol (patient-level against slice-level). The dependent variables are per-patient intraretinal fluid Dice, peak resident memory, per-epoch wall-clock cost, and — for the derived finding — sensitivity and specificity.

One methodological commitment applies to all five and is stated here rather than defended later. With ten annotated patients a superiority test cannot be powered to detect the differences at stake, and a null result would be indistinguishable from an underpowered one. The hypotheses are therefore stated in the manual's variable form but evaluated as **estimation with confidence intervals**, not as significance tests. An interval containing zero is reported as an inconclusive difference at this sample size, and never as evidence that two configurations perform alike. This was settled on 8 October 2026, when a contradiction was identified in an earlier draft that had predicted an effect smaller than seed variability and then proposed to test it for superiority.

#### 1-4-1- H1 — inter-slice context and segmentation accuracy

At matched encoder, image size and effective batch size, the compute mode changes per-patient intraretinal fluid Dice by an amount to be estimated with a confidence interval.

**H1₀.** There is no relationship between compute mode and per-patient Dice: the paired per-patient difference between the two-dimensional and two-and-a-half-dimensional arms is zero.

#### 1-4-2- H2 — capacity, memory and the frontier

Across the three configurations, accuracy and peak resident memory define a frontier on which one configuration dominates another when it is at least as accurate at no greater peak memory. Where neither dominates, incremental cost is reported with its uncertainty.

```latex
a ≻ b \quad\text{iff}\quad D_a ≥ D_b \;\;\text{and}\;\; M_a ≤ M_b
```

**H2₀.** There is no relationship between configuration and the accuracy–memory pairing: no configuration dominates any other, and the incremental cost of accuracy is indistinguishable from zero.

An earlier formulation of H2, as a ratio of Dice gained per megabyte, was withdrawn before any fit was run: a ratio becomes unstable when its denominator is small, and a preliminary observation suggested the denominator would be small. Pareto dominance with a bootstrapped incremental cost requires no such division.

#### 1-4-3- H3 — a host-specific selection rule

If a memory budget exists at which the frontier-optimal configuration changes, that crossover is an empirical property of the tested host and the three tested configurations.

**H3₀.** There is no relationship between the available memory budget and which configuration is frontier-optimal.

H3 is secondary and explicitly local. With one CPU-only machine and three configurations, any crossover value may be a property of this hardware rather than of the architectures, so the selection rule implemented in the application is presented as a host-specific policy prototype whose thresholds are only partly calibrated: §3-4-3 records which of them this study measured and which remain round numbers.

#### 1-4-4- H4 — the splitting protocol and reported performance

Slice-level splitting inflates apparent segmentation performance relative to patient-level splitting, by an amount to be estimated with a confidence interval.

**H4₀.** There is no relationship between splitting protocol and reported Dice: the paired per-patient difference between a slice-level and a patient-level evaluation of the same weights is zero.

#### 1-4-5- H5 — from measurement to finding

A volume-level finding, obtained by thresholding the peak single-B-scan intraretinal fluid area, separates diabetic macular oedema from control eyes on an independent cohort, at a sensitivity and specificity to be estimated with confidence intervals on a held-out half.

**H5₀.** There is no relationship between the thresholded fluid measurement and the volume-level diagnosis: sensitivity and specificity do not differ from chance.

Two points about H5 are stated in advance. The decision statistic is the peak area on a single B-scan rather than a volume summed across slices, because in the validation cohort the number of B-scans per volume is confounded with the diagnosis — controls average 31.7 scans against 22.1 for cases — so any quantity summed over slices would partly measure the acquisition protocol rather than the eye. And the finding is reported as a thresholded measurement of segmented fluid, phrased as fluid being present and consistent with oedema, never as a diagnosis.

### 1-5- Scope and delimitations

This study is Phase 1 of a three-phase programme, and its boundaries are deliberate.

- **Intraretinal fluid only.** The training cohort contains no subretinal fluid and no pigment epithelial detachment, so the segmentation head is two-class and the reported macro Dice is intraretinal fluid Dice. The four-class path remains in the code for later phases.
- **Two-dimensional against two-and-a-half-dimensional.** There is no three-dimensional arm. The host cannot run one at full resolution, and the training cohort's sparse annotation — eleven annotated B-scans per patient out of sixty-one — cannot supply dense volumetric supervision in any case. A reduced-resolution three-dimensional run was rejected as an unfair comparator. The infeasibility is itself reported as a finding, because it demonstrates directly that resource availability constrains architectural choice, which is this thesis's own argument.
- **Two cohorts, two roles.** The Duke dataset trains and scores the segmentation and is the only source of pixel annotation. The Noor Eye Hospital cohort carries one diagnosis per volume and no masks; it validates the derived finding and trains nothing.
- **No cross-vendor claim.** The RETOUCH dataset could not be obtained, and both available cohorts were acquired on Heidelberg Spectralis devices, so cross-vendor generalisation is a stated limitation and not a hypothesis.
- **Pixel units, not millimetres.** Physical voxel spacing could not be recovered for the validation cohort, so fluid is measured in pixel units on each B-scan's native grid, and the H5 result is labelled exploratory with acquisition heterogeneity stated as a limitation.

### 1-6- Significance

The contribution is not a new architecture. It is a measured accuracy–resource frontier for a clinically meaningful segmentation task, obtained under a design frozen before the experiments ran, together with the research information system that produced it.

That system is the instrument, not the contribution, and the distinction matters for how this thesis should be read. The application exists so that the measurements are reproducible and the governance is enforced rather than described: the training endpoint is restricted by a server-side role dependency rather than by hiding a button, the segmentation head is checked against the labels actually present in the data before a run starts, and a demonstration report states whether the volume shown was in the model's own training set. For a management information systems thesis, the system's value lies in making a claim auditable.

Three findings reported in the chapters that follow were produced by that discipline rather than despite it, and they are why this thesis has something to say about method as well as about architecture. An early version of the experiment selected its checkpoint on the same patient it then reported, which would have inflated every number, unequally between arms. The primary endpoint was for a time computed in a way that varied with the evaluation batch size. And the training pipeline did not seed what the design said it seeded, so two runs of an identical configuration differed by more than the effect being measured. Each was found before results were reported, each is documented with its evidence, and the literature on leakage and reproducibility suggests none of them is unusual (Kapoor & Narayanan, 2023; Gundersen & Kjensmo, 2018).

### 1-7- Structure of the thesis

Chapter II reviews the clinical and technical literature in four strands: the condition and its management, the imaging modality and its physics, automated analysis from classification through segmentation, and the evaluation and reproducibility practices that determine whether a reported number means anything. Chapter III sets out the methodology — the frozen design and its amendment record, the two cohorts and their provenance, the application as instrument, the models, the training implementation, the endpoints and the statistical plan, and the threats to validity declared before results existed. Chapter IV reports and discusses the results. Chapter V concludes and makes recommendations.

### 1-8- Ethical considerations

Both cohorts are published, de-identified research datasets, and this study involved no patient contact, no recruitment and no access to identifiable records. The Duke dataset is used under the terms of its publication (Chiu et al., 2015) and the validation cohort likewise; neither is redistributed by this work, and the repository accompanying the thesis excludes both the source images and the derived annotation masks for that reason. The study is methodological, and nothing in it was used to inform the care of any patient.

One ethical point belongs with the results rather than with the data. The application produces a report that names a clinical condition, and an uncalibrated threshold must not be allowed to read as a diagnosis. The interface therefore carries two wordings, keyed on whether the frozen calibrated rule is in force: condition-linked screening language is available only when it is, and against a placeholder threshold the finding reads as a measurement, with the condition named only in order to say that it is not being inferred.

## Chapter II — Literature Review

### 2-1- Scope, search and screening

This review covers four strands, in the order a reader needs them.

The first is clinical: what diabetic macular oedema is, how it was classified, and how it is treated, because that determines which measurement is worth automating at all. A thesis that automates the wrong quantity has not failed technically; it has failed before it began.

The second is physical: how an OCT image is formed, because the properties of the image constrain what a model can reasonably be asked to do with it. Two of this study's methodological decisions — the absence of augmentation and the treatment of square resizing as a validity threat — follow from the physics rather than from convention.

The third is computational: how automated analysis of OCT progressed from classification to segmentation, what each architectural family contributed, and where the literature stops short of a clinical decision.

The fourth is methodological: how segmentation is evaluated, and what the recent literature on leakage and reproducibility says about whether a reported number can be believed. That strand is unusual in a review of this kind, and it is deliberate. Three defects found during this study's own experiments — a checkpoint selected on the patient whose score was reported, an endpoint that varied with the evaluation batch size, and a pipeline that did not seed what its own specification said it seeded — are each documented instances of the patterns that strand describes. A review omitting it would leave this thesis unable to explain its own most interesting findings.

The review closes with a synthesis that states the gaps in a form the research questions can address.

### 2-1-1- Keywords and databases

The search was executed on 17 October 2026 and is recorded in full — every query string, the database it ran against, and the number of records it returned — in the accompanying search record, which a script in the project regenerates on demand.

**Databases.** Europe PMC, through its REST search endpoint, and PubMed, through the NCBI E-utilities esearch endpoint. Both were queried on title and abstract fields, with no date restriction and no language filter beyond what the databases index.

**Design.** Six queries, each aimed at a specific claim this chapter makes rather than at the field as a whole. This is a structured search in support of stated claims, not a systematic review, and that distinction governs what its results are allowed to support.

**Table 2-1. The six database queries, and what each returned.**

| Query | Target | Europe PMC | PubMed | Screened |
| --- | --- | --- | --- | --- |
| Q1 | Fluid segmentation in OCT | 237 | 232 | No |
| Q2 | Thresholded fluid measurement to a clinical decision | 11 | 11 | In full |
| Q3 | Inter-slice context and 2.5D designs in OCT | 23 | 24 | In full |
| Q4 | Resource cost reporting in medical image segmentation | 192 | 206 | No |
| Q5 | Leakage and patient-level splitting | 554 | 594 | No |
| Q6 | Diabetic macular oedema and automated quantification | 83 | 81 | No |

**Screening.** Two of the six result sets are small enough to read in their entirety, and they are the two on which this chapter's gap statements rest. All 34 records returned by Q2 and Q3 were screened on title and abstract, 7 were retained, and the decision for every individual record is recorded in the search record rather than summarised. Q2 yielded Tsuboi et al. (2023), which §2-5 discusses as the closest published precedent to this study's derived finding, and Mowatt et al. (2014); its 9 exclusions are clinical outcome studies reporting visual or anatomical results after treatment, or the accuracy of a thickness measurement, none of which carries an automated measurement through to a decision rule. Q3 yielded five inter-slice designs, discussed in §2-4-2; its 18 exclusions divide into retromode and other non-OCT imaging returned on incidental term matches (5), non-retinal OCT such as coronary, dental and organoid applications (6), and retinal OCT papers contributing no inter-slice design (7).

**Sources identified otherwise.** These six queries do not recover every work cited in this chapter. The clinical, physics and methodological strands were assembled from the consensus, epidemiological and standards literature that defines the condition and the modality, and several architectural references were reached from the reference lists of retrieved papers. Those routes are not reconstructible as query strings and are not presented as such.

**What the search licenses.** A query screened in full supports a statement that the search found no work of a given kind. A query returning several hundred unscreened records supports nothing stronger than a statement about the literature reviewed here, and §2-5 and §2-7 are worded on that basis. Four limitations bound the search and are recorded with it. The two databases overlap heavily in biomedical coverage and neither indexes the engineering conference literature well, so IEEE and MICCAI venues are under-represented relative to their importance to this subject. The restriction to title and abstract makes invisible any paper reporting its peak memory in an experimental section but not in its abstract — which is precisely the reporting practice §2-4-3 criticises — so Q4 bounds that criticism weakly and is cited as context rather than as evidence. Screening was performed by a single reader, without a second screener or a measure of inter-rater agreement, for which recording every decision in full is the available substitute. And no grey literature, preprint server, or systematic hand-search of reference lists was included.

### 2-1-2- Inclusion and exclusion criteria

These criteria describe the corpus as it stands and can be verified against the verification ledger, which records what was checked for every reference.

**Included.** Peer-reviewed primary studies on retinal fluid segmentation or classification in OCT; the benchmark and challenge papers that define shared evaluation on the task; the clinical literature establishing the condition, its classification and its management, where it bears on which measurement is worth automating; the physics literature where an image property constrains a methodological decision; and the methodological literature on segmentation metrics, leakage and reproducibility.

**Excluded.** Studies on modalities other than OCT, except where cited explicitly as architectural background and labelled as such. Studies whose reported figures could not be traced to a primary source. Secondary summaries used in place of the paper itself.

**Conditionally included, and labelled.** Preprints are admissible in a narrative review but are identified as preprints wherever cited, because a preprint has not been refereed and a reader is entitled to know. One reference in the corpus is a preprint and says so.

**Verification, applied to every retained reference.** Authors, title, year, venue, volume, pages and identifier were each checked against the primary publication or the registration agency's own record rather than against a search result. Bibliographic correctness and the correctness of what the review claims about a paper were recorded separately, because they fail separately: a citation can be bibliographically perfect and attached to a claim the paper does not make. The ledger holds 49 references. Of these, 41 were bibliographically verified as first written and 7 required correction; one could not be located in any form and was removed, as §2-4-3 describes, leaving 48 retained. Of the content claims assessed, 4 required correction and 1 was found unsupported and withdrawn. Seven references were added on 17 October 2026 from the search recorded in §2-1-1, and appear as P036 to P042 below; one of them obliged this chapter to narrow a gap claim, which §2-5 states and explains. Appendix C carries the verdict counts and every entry that required a correction, a withdrawal or an outstanding action; the complete ledger, with its verification note for each of the 49 entries, is retained electronically.

### 2-1-3- Screening summary table

The table summarises the principal sources marked Keep after screening. Complete bibliographic entries appear in the References section.

**Table 2-2. Screening summary: the principal sources retained.**

| ID | Authors (year) | Theme | Relevance | Use in thesis |
| --- | --- | --- | --- | --- |
| P001 | Huang et al. (1991) | OCT physics | Introduced the modality | 2-3-1, 1-1 |
| P002 | Fercher et al. (2003) | OCT physics | Axial vs lateral resolution; basis for the resize threat | 2-3-2, 3-9 |
| P003 | Wojtkowski et al. (2002) | OCT physics | Fourier-domain acquisition; why dense volumes exist | 2-3-3 |
| P004 | Schmitt et al. (1999) | OCT physics | Speckle is multiplicative; basis for the no-augmentation policy | 2-3-4, 3-5 |
| P005 | Staurenghi et al. (2014) | Nomenclature | Consensus lexicon for layers and compartments | 2-3-5 |
| P006 | Yau et al. (2012) | Epidemiology | DME prevalence 6.81%, about 21 million worldwide | 2-2-1, 1-1 |
| P007 | Teo et al. (2021) | Epidemiology | Burden projection to 2045 | 2-2-1 |
| P008 | Das et al. (2015) | Clinical | Pathophysiology; why fluid is intraretinal | 2-2-2, 1-5 |
| P009 | ETDRS Research Group (1985) | Clinical standard | Definition of clinically significant macular oedema | 2-2-3 |
| P010 | DRCR Network, Wells et al. (2015) | Clinical management | Anti-VEGF standard of care; repeated imaging | 2-2-4, 1-1 |
| P011 | Bressler et al. (2016) | Clinical management | Persistent oedema; where quantification would change management | 2-2-4 |
| P012 | Chiu et al. (2015) | Segmentation | Source of the training cohort and its two graders | 2-4-2, 3-3-2 |
| P013 | Ronneberger et al. (2015) | Segmentation | U-Net; the architecture both arms use | 2-4-2, 3-5 |
| P014 | He et al. (2016) | Architecture | ResNet; the encoders compared | 2-4-2, 3-5 |
| P015 | Venhuizen et al. (2018) | Segmentation | Closest antecedent: fluid quantified, no decision derived | 2-4-2, 2-5 |
| P016 | Bogunović et al. (2019) | Benchmark | RETOUCH multi-vendor protocol; makes no VRAM claim | 2-4-3 |
| P017 | Cao et al. (2022) | Architecture | Swin-Unet; CT and MRI, not OCT | 2-4-3 |
| P018 | Rasti et al. (2023) | Segmentation | Fluid-specific architecture on public benchmarks | 2-4-3 |
| P019 | Isensee et al. (2021) | Pipeline | Takes a memory budget as input, not as an outcome | 2-4-4 |
| P020 | Cardoso et al. (2022) | Tooling | Reproducible pipelines; preprint | 2-4-4 |
| P021 | De Fauw et al. (2018) | Decision pipeline | The only reviewed work bridging segmentation to a decision | 2-5, 1-2 |
| P022 | Kermany et al. (2018) | Classification | The benchmark; Inception-v3 at 96.6% | 2-4-1 |
| P023 | Rasti et al. (2018) | Classification | Source of the validation cohort | 2-5, 3-3-4 |
| P024 | Yoo et al. (2021) | Classification | Few-shot learning for rare pathologies | 2-4-1 |
| P025 | Wang et al. (2023) | Classification | Transformer with distillation for point of care | 2-4-1 |
| P026 | Inferrera et al. (2023) | Classification | Decomposes diagnosis into eight discrete signs | 2-4-1 |
| P027 | Al-Amiry et al. (2024) | Classification | 99.79%: direct evidence of benchmark saturation | 2-4-1 |
| P028 | Shahzadi et al. (2024) | Classification | Preprocessing changes downstream capacity | 2-4-1 |
| P029 | Memiş et al. (2025) | Classification | Deployable decision-support platform | 2-4-1 |
| P030 | Yang et al. (2025) | Classification | Dual-branch fusion of local and global context | 2-4-1 |
| P031 | Muchuchuti et al. (2026) | Classification | The only reviewed work reporting a resource figure | 2-4-3, 2-7 |
| P032 | Dice (1945) | Metrics | Origin of the coefficient | 2-6-1 |
| P033 | Taha & Hanbury (2015) | Metrics | Metric selection is a decision; basis for pooled Dice | 2-6-1, 3-7-1 |
| P034 | Kapoor & Narayanan (2023) | Reproducibility | Leakage taxonomy; the literature H4 belongs to | 2-6-2, 1-6 |
| P035 | Gundersen & Kjensmo (2018) | Reproducibility | Reporting practice; basis for the frozen-design record | 2-6-3 |
| P036 | Tsuboi et al. (2023) | Measurement to decision | Publishes a calibrated fluid-volume threshold with its sensitivity and specificity; the closest precedent to H5 | 2-5, 2-7 |
| P037 | Kim et al. (2026) | 2.5D segmentation | Cross-slice feature fusion validated on the Duke DME cohort; the published precedent for H1 | 2-4-2, 2-7 |
| P038 | He et al. (2022) | Inter-slice context | Adjacent-slice similarity exploited for OCT fluid specifically | 2-4-2 |
| P039 | Jiang et al. (2022) | Pseudo-3D architecture | Names and tests the pseudo-3D family this study's 2.5D arm belongs to | 2-4-2 |
| P040 | Fang et al. (2024) | Inter-slice to measurement | Inter-slice flow feeding a derived clinical quantity; the pipeline this study builds, in another region | 2-4-2 |
| P041 | López-Varela et al. (2023) | Acquisition constraint | Clinical cubes trade slice count against image quality; the basis of the sparse annotation and the slice-count confound | 2-4-2, 3-3-4 |
| P042 | Mowatt et al. (2014) | Evidentiary standard | Sensitivity and specificity for an OCT-based decision, with the decision strategy costed | 2-5, 2-1-1 |

Six further retained references are software rather than literature — the deep-learning framework, the array and scientific-computing libraries, the application framework, the templating engine and the CSS framework — and are cited in 3-4-1 and 3-10 rather than screened as sources. They are recorded in the ledger on the same terms as the rest, with their versions taken from the environment lock file.

### 2-2- Diabetic macular oedema

#### 2-2-1- Burden

The scale of the problem is established rather than estimated. A pooled analysis of individual participant data from thirty-five population-based studies, covering 22,896 individuals with diabetes and standardised to the 2010 world diabetes population, found any diabetic retinopathy in 34.6% and diabetic macular oedema in 6.81%; extrapolated to the world diabetic population, that is approximately ninety-three million people with retinopathy and twenty-one million with macular oedema (Yau et al., 2012). The authors are explicit that their estimate pools studies conducted at different times with differing methods, which is a limitation of the figure rather than of its order of magnitude.

More recent modelling projects the burden forward and finds it rising with the prevalence of diabetes itself (Teo et al., 2021). The direction matters for a thesis about automation: the imaging workload this study addresses grows rather than shrinks, and the clinical capacity to read it does not grow at the same rate.

#### 2-2-2- Pathophysiology

Diabetic macular oedema arises from the breakdown of the blood–retinal barrier. Chronic hyperglycaemia damages the retinal microvasculature; vascular endothelial growth factor, upregulated in response to the resulting hypoxia, increases vascular permeability, and inflammatory mediators contribute alongside it. Fluid then accumulates within the retinal layers, principally in the inner nuclear and outer plexiform layers, and the macula — the region responsible for central acuity — is where that accumulation costs vision (Das et al., 2015).

Two features of this mechanism shape the present study. The accumulation is **intraretinal**, which is why intraretinal fluid rather than subretinal fluid is the compartment of interest in a diabetic cohort, and why a study restricted to one compartment can still address the condition rather than a convenient subset of it. And because the mechanism is one of permeability rather than of structural destruction, the fluid is potentially reversible under treatment, which is what makes a repeatable quantitative measurement clinically valuable rather than merely descriptive.

#### 2-2-3- Classification, and the measurement it bequeathed

The Early Treatment Diabetic Retinopathy Study defined clinically significant macular oedema on stereoscopic colour fundus photography, in terms of retinal thickening or hard exudates within specified distances of the macular centre, and established focal laser photocoagulation as treatment on that definition (Early Treatment Diabetic Retinopathy Study Research Group, 1985). The definition was a considerable achievement: it converted a clinical impression into criteria that could be applied reproducibly by different graders.

Its legacy for automated analysis is double-edged. It established **retinal thickening** as the quantity that mattered, and when OCT arrived the natural successor measurement was central subfield thickness — the mean retinal thickness within the central millimetre, computed automatically by the device.

Central subfield thickness remains the dominant endpoint in trials and in clinics, and its limitation is structural rather than technical. It measures thickness, not fluid. A retina may be thick because of fluid, because of fibrosis, or because of vitreomacular traction, and a single thickness value does not distinguish them. It localises nothing: two eyes with identical central thickness may have quite different distributions of fluid, and a clinician looking at the number alone cannot tell which. And it says nothing about compartment, although intraretinal and subretinal fluid carry different prognostic weight.

The measurement this study automates — the quantity of intraretinal fluid, and where its largest cross-section lies — is therefore not a refinement of central subfield thickness. It is a different quantity, closer to what the pathophysiology describes.

#### 2-2-4- Treatment, and why the measurement is repeated

Anti-vascular endothelial growth factor injection displaced laser as the standard of care for centre-involving diabetic macular oedema. The DRCR.net Protocol T trial randomised 660 eyes across aflibercept, bevacizumab and ranibizumab at eighty-nine sites and reported mean visual-acuity gains at one year of 13.3, 9.7 and 11.2 letters respectively, with aflibercept's advantage concentrated in eyes with worse baseline acuity and narrowing by the second year (Diabetic Retinopathy Clinical Research Network et al., 2015).

The important feature of this paradigm, for the present study, is not which agent prevails. It is that therapy is delivered as a **series** of injections with imaging between them, so the measurement is repeated and the decision is longitudinal: continue, extend the interval, or switch. That is a decision about change in fluid over time, and it is made from images.

In that setting, persistent oedema under treatment is the genuinely hard case. Bressler et al. (2016) examined eyes with persistent central thickening during ranibizumab therapy and found the management question open rather than settled. A measurement reporting how much fluid remained, in which compartment, and whether its largest cross-section had shrunk would inform that question in a way a single thickness value cannot — and it is a measurement no clinician can make by hand on a sixty-one-slice volume at every visit.

This is the clinical case for automation, and it is worth stating precisely what kind of case it is. It is a **quantification** case, not a classification case. The diagnosis is usually not in doubt by the time a patient is receiving injections; what is in doubt is the response.

### 2-3- Optical coherence tomography: how the image is formed

#### 2-3-1- Principle

Optical coherence tomography is low-coherence interferometry applied to tissue. Light from a broadband source is divided between a reference arm and the sample; light returning from the two arms interferes, and because the source has low temporal coherence, interference occurs only when the two path lengths match to within the coherence length. Scanning that condition through depth recovers a one-dimensional reflectivity profile, the A-scan. Sweeping the beam laterally and assembling adjacent A-scans produces a two-dimensional cross-section, the B-scan, and a set of parallel B-scans forms a volume (Huang et al., 1991; Fercher et al., 2003).

The original demonstration imaged the retina and a coronary artery in vitro at roughly 15 micrometres of axial resolution (Huang et al., 1991). What made the modality clinically decisive is that the retina is transparent, so an optical technique can reach it, and that the structure of interest — layered tissue of differing refractive index — is exactly what reflectivity against depth reveals.

#### 2-3-2- Axial and lateral resolution are not the same thing

One consequence of the measurement geometry matters for any model trained on B-scans, and it is easy to overlook because a B-scan is displayed as an ordinary rectangular image.

Axial resolution is set by the coherence length of the source and is therefore inversely proportional to its spectral bandwidth; it is independent of the focusing optics. Lateral resolution is set by the numerical aperture of the delivery optics, as in any microscope, and in the eye it is limited by the pupil and by ocular aberrations. The two are decoupled, and in retinal imaging the axial figure is typically several times finer than the lateral one (Fercher et al., 2003).

The implication for this study is direct. The two axes of a B-scan are not physically equivalent, so resizing a B-scan to a square input distorts it anisotropically: it compresses one physical dimension relative to the other by a factor that depends on the device. This study resizes to 256 by 256 pixels, as nearly all deep-learning work on OCT does, and records the distortion as a validity threat rather than treating a resized image as equivalent to the original. It is also the reason fluid is measured on each B-scan's own native grid rather than on the model's input grid, a decision §3-3-4 returns to.

#### 2-3-3- Fourier-domain acquisition

Early time-domain systems recovered depth by mechanically translating the reference mirror, one depth position at a time, which was slow enough to limit clinical scanning to a few cross-sections. Fourier-domain detection recovers the entire depth profile from the interference spectrum in a single exposure, by Fourier transform rather than by mechanical scanning, raising acquisition speed by orders of magnitude and improving sensitivity (Wojtkowski et al., 2002).

That advance is why dense volumetric scanning is a routine clinical procedure rather than a research curiosity, and it is the immediate reason the datasets this study uses exist in the form they do: stacks of tens of B-scans per eye, acquired in seconds. It is also why inter-slice context is a question worth asking at all. A volume acquired slice by slice over minutes would have motion between slices that no model could exploit; a volume acquired in seconds has genuine three-dimensional continuity for a model to use — which is precisely what H1 tests.

#### 2-3-4- Speckle, and what it forbids

OCT images carry speckle, and its character determines what preprocessing is legitimate. Speckle in OCT is not additive sensor noise. It arises from interference between wavefronts scattered from sub-resolution structures within the sample, and it is therefore signal-dependent and multiplicative, carrying some information about tissue microstructure as well as obscuring boundaries (Schmitt et al., 1999).

Two implications follow for this study, and both are design decisions rather than observations.

First, adding synthetic Gaussian noise as a data augmentation would not simulate the noise this modality actually has. It would train the model to be robust to a perturbation that does not occur, while leaving it exposed to the one that does. This is one reason the augmentation policy here is to apply none — a policy stated explicitly in §3-5 rather than left as an omission.

Second, speckle contributes to the genuine ambiguity of fluid boundaries. A fluid pocket's edge is not a sharp discontinuity in a speckled image, and where a human draws it involves judgement. That ambiguity is visible downstream as disagreement between annotators, and this study measures it: the two independent graders of its training cohort agree with each other at a Dice of 0.4939.

#### 2-3-5- Nomenclature and the appearance of fluid

The retinal layers and the reflective bands visible on OCT acquired inconsistent names in the early literature, frequently not matching histology, which made cross-study comparison unreliable. An international panel resolved this by labelling the same B-scans independently, comparing their outputs, and negotiating a unanimous term for each feature; the resulting consensus lexicon also introduced the term **zone** for features that localise to an anatomical region without definitive evidence of the reflective structure responsible, as with the myoid, ellipsoid and interdigitation zones (Staurenghi et al., 2014).

This study uses that lexicon for layer and compartment names. The relevant appearance is simple to state and harder to delineate: fluid is **hypo-reflective**, appearing as dark space where layered reflective tissue would otherwise be, and it displaces and deforms the layers around it. The displacement is itself diagnostic to a human reader and is part of why purely intensity-based methods struggle — a point the segmentation literature returns to in §2-4-2.

### 2-4- Automated analysis of OCT

#### 2-4-1- Classification, and its saturation

The modern wave of deep learning on OCT began with classification. Kermany et al. (2018) assembled a large public dataset of OCT B-scans labelled in four categories — normal, drusen, choroidal neovascularisation and diabetic macular oedema — and applied transfer learning from an ImageNet-pretrained Inception-v3 network, reporting accuracy above 96% together with occlusion testing to indicate which regions drove each decision. The dataset, rather than the architecture, is the lasting contribution: it became the field's standard benchmark.

What followed is a decade of incremental improvement on that benchmark, and the pattern is instructive. Al-Amiry et al. (2024) report 99.79% accuracy with a custom convolutional model on the benchmark's second version, with cross-dataset transfer tested on an independent diabetic macular oedema cohort. Wang et al. (2023) embed convolutional inductive bias into a hierarchical transformer, reaching 98.60% and adding knowledge distillation so the model can run at the point of care. Yang et al. (2025) fuse a ResNet-50 branch with a Swin Transformer branch to capture local structure and global context together. Shahzadi et al. (2024) show that domain-specific preprocessing — wavelet filtering and adaptive histogram equalisation — materially changes downstream classification capacity, which is a useful corrective to the assumption that architecture is the only lever.

Others address the long tail. Yoo et al. (2021) combine few-shot learning with generative augmentation to improve accuracy for rare pathologies from very few labelled exemplars. Muchuchuti et al. (2026) extend that to out-of-distribution detection, integrating sparse cross-attention with prototype-based metric learning under severe label scarcity. Inferrera et al. (2023) take a different and clinically thoughtful route, decomposing diagnosis into eight discrete abnormality signs with a binary classifier for each, which yields an output a clinician can interrogate rather than a single label. Memiş et al. (2025) wrap a DenseNet-201 classifier in a deployable decision-support platform with hash-based data-integrity checks and automatic image validation.

Two conclusions follow, and they shape this thesis.

The first is that **classification on this benchmark is saturated**. When reported accuracies cluster above 99%, further work on the benchmark measures the benchmark rather than the problem, and the interesting question becomes the distance between the benchmark and the clinical task.

The second is that the distance is large. A four-class image label does not say how much fluid there is, where it is, which compartment holds it, or whether it has changed since the last visit — and those are the quantities anti-VEGF management turns on, as §2-2-4 set out. Even the most carefully decomposed classification output (Inferrera et al., 2023) reports the presence of a sign, not its magnitude. A label cannot be subtracted from last month's label to give a response.

#### 2-4-2- Segmentation, from graph methods to encoder–decoder networks

Segmentation produces the quantity classification omits, by assigning a class to every pixel.

The pre-deep-learning state of the art on this exact task is also the source of this study's data. Chiu et al. (2015) combined kernel-regression classification of pixel-level features with graph-theoretic dynamic programming to segment eight retinal layer boundaries and fluid simultaneously on a cohort of ten patients with diabetic macular oedema, and published the images and two independent graders' annotations. The method is interpretable in a way neural approaches are not — the graph search enforces anatomical ordering of the layers by construction — and the authors are candid about where it struggles: low contrast, and the fluid-induced deformation of layers that makes the ordering assumption harder to satisfy.

The architecture that displaced such methods is the U-Net: a convolutional encoder–decoder in which skip connections carry high-resolution detail across the bottleneck, so that localisation accuracy is not sacrificed to contextual depth. It was introduced for biomedical segmentation with the explicit claim of training from very few annotated images (Ronneberger et al., 2015). That claim is directly relevant here, because this study has 110 annotated B-scans in total, and it is the reason both arms compared in this thesis are U-Nets.

Applied to retinal fluid, Venhuizen et al. (2018) demonstrated automated segmentation and volumetric quantification of intraretinal cystoid fluid with a convolutional approach, evaluated across scanners from several manufacturers, addressing both scanner variability and the consistency of the resulting volume measurements. Their work is the closest antecedent to this study's segmentation task, and the difference is instructive: they quantify fluid volume; they do not derive a decision from it.

Encoder capacity became the conventional axis of improvement, and residual learning is why deep encoders train at all. He et al. (2016) reformulated layers to learn residual functions with reference to their inputs, which made networks of far greater depth optimisable; ResNet-18 and ResNet-50 are the encoders this study compares, and the comparison is deliberately of two depths within one family rather than of two unrelated designs.

The other axis of improvement is dimensionality, and it is the axis this study tests. A two-dimensional network sees one B-scan at a time and cannot know that a fluid pocket continues into the next, which appears as slice-to-slice inconsistency when the predictions are reassembled into a volume. A three-dimensional network sees the whole cube and pays for it in memory. Between the two sits a family of designs — called 2.5D or pseudo-3D according to author — that give a two-dimensional network a window of neighbouring slices instead of the whole volume.

That family is well populated, and its motivation is stated in almost identical terms wherever it appears. Jiang et al. (2022) fuse neighbourhood information into a pseudo-3D U-Net for OCT angiography reconstruction, and report that the fusion idea carried over when they transplanted it into other architectures. Fang et al. (2024) extract inter-slice features from consecutive adjacent slices through a convolutional gated recurrent flow that corrects a two-dimensional pre-segmentation, and find the benefit concentrated in low-quality images. He et al. (2022) build a contrastive objective out of the similarity between adjacent slices within one volume, and apply it to OCT fluid specifically — the compartment this study segments — under point supervision rather than full masks.

Closest of all is Kim et al. (2026), who propose a 2.5D framework with a cross-slice feature fusion module on a U-Net backbone, motivated in the terms this thesis itself uses: two-dimensional methods suffer slice-to-slice inconsistency for want of context across adjacent B-scans, while three-dimensional methods capture that context but require expensive computational resources. They validate on a clinical dataset and on the Duke DME dataset — this study's own training cohort — and report an 8.56% reduction in mean absolute distance and a 13.92% reduction in root mean square error against the same network with the fusion module removed.

Two things follow for this thesis. The first is that H1 is not an arbitrary pairing of configurations: inter-slice context is an established proposition with published support on this study's own data, which is precisely what makes it worth measuring rather than assuming. The second is what none of these papers reports. Kim et al. name computational expense as the reason three-dimensional methods are impractical, and then quantify only accuracy; the comparison that would justify the compromise they propose — what the context costs, set against what it buys — does not appear. That asymmetry is the subject of §2-4-5 and of this study's H2.

One further result from this strand bears on the data rather than the architecture. López-Varela et al. (2023) set out to synthesise intermediate B-scans precisely because routine clinical cubes trade slice count against image quality, so examinations are ordinarily acquired with high in-plane resolution and few slices. That is an independent account of the constraint behind both of this study's cohorts: it is why the Duke dataset annotates eleven B-scans per patient out of sixty-one, and it is why slice count varies enough in the validation cohort to be confounded with diagnosis, which §3-3-4 documents and which determines the form this study's decision statistic has to take.

#### 2-4-3- Transformers, hybrids, and a shared benchmark

More recent segmentation work introduced attention into the encoder–decoder frame. Cao et al. (2022) replaced the convolutional blocks entirely with Swin Transformer blocks in a U-shaped architecture, and it should be noted precisely what that paper is: a general medical-image segmentation study evaluated on computed tomography and magnetic resonance data, cited here as architectural background rather than as an OCT result.

The field's most valuable collective contribution was a shared benchmark. The RETOUCH challenge supplied common data and a common evaluation protocol for the detection and segmentation of all three fluid compartments across three device manufacturers (Bogunović et al., 2019). Its findings are worth reporting carefully, because this study's own earlier draft misreported them. Detection performance approached inter-observer agreement; pigment epithelial detachment was segmented more consistently than subretinal or intraretinal fluid; and one participating method that applied no denoising proved robust to speckle. The paper makes **no** statement about graphics memory or VRAM. An earlier version of this review cited it in support of a memory claim it does not contain, and the correction is recorded in this study's reference ledger.

Architectures designed specifically for retinal fluid have since been evaluated against that benchmark, among them a self-adaptive multi-attention network assessed on RETOUCH and other public cohorts (Rasti et al., 2023).

A second correction to this section is of a different kind, and it is reported because it is the clearest demonstration that verification at source does work. An earlier draft of this review cited a 2021 article on multi-class fluid segmentation in the Journal of Biophotonics, described as a cascade in which a first network isolates a region of interest and a second segments fluid within it. That article could not be located in any form: the cited digital object identifier does not resolve, no paper of that title appears in the citation databases, and the named author has no article matching it in that journal or year. The content attributed to it belongs to a different work, by different authors, available only as a preprint and therefore not interchangeable with a peer-reviewed citation.

The reference was removed rather than replaced, and the finding is recorded in the verification ledger with the evidence for it. The episode is the reason this thesis treats bibliographic verification as a gate rather than a courtesy: the claim the missing reference supported was plausible, the citation looked ordinary, and nothing short of resolving the identifier would have revealed it.

Two observations about this strand bear on the present study. First, reported accuracy differences between recent architectures on shared benchmarks are frequently smaller than the variation between folds or between random seeds, which makes them difficult to interpret without uncertainty estimates — and uncertainty estimates are not always given. Second, the resource cost of the newer architectures is seldom reported in a form that permits comparison, so a reader cannot tell what the accuracy was bought with. The nearest prior work on that axis within this review reports a reduction in floating-point operations alongside its accuracy (Muchuchuti et al., 2026), which is the exception rather than the norm.

#### 2-4-4- Self-configuration, and what it does and does not settle

Isensee et al. (2021) showed that a systematically configured U-Net — with preprocessing, patch size, batch size and network topology derived by rule and cross-validation rather than designed by hand — outperforms most bespoke architectures across a wide range of segmentation tasks. The result is a standing argument that architectural novelty is often worth less than careful configuration.

The overlap with the present study must be described precisely rather than overstated, because nnU-Net does take a memory budget as an input. It accepts a GPU memory budget and derives patch size, batch size and topology from it, selecting among two-dimensional, three-dimensional full-resolution and cascaded configurations. What it answers is *given this budget, what configuration performs best*. What it does not answer is *what does each configuration actually cost on the hardware available, and does the accuracy gain justify the cost* — which is the deployment-oriented question this thesis asks, and which requires measuring cost as an outcome rather than accepting it as a constraint.

Infrastructure for reproducible medical imaging workflows has matured in parallel, offering configurable and comparable pipelines (Cardoso et al., 2022, preprint), again without making the resource question an object of study.

#### 2-4-5- Summary of the architectural literature

**Table 2-3. Segmentation and pipeline literature.** Every field is taken from the verification ledger, where it was recorded against the primary publication rather than an abstract or a secondary source.

| Study | Method | Data and device | Reported | Principal limitation for this study |
| --- | --- | --- | --- | --- |
| Chiu et al. (2015) | Kernel-regression classification with graph-theoretic dynamic programming | Duke DME cohort, 10 subjects, Heidelberg Spectralis | Layer boundary error in pixels; fluid Dice against two graders | Degrades on low contrast and fluid-induced layer deformation; no clinical decision derived |
| Ronneberger et al. (2015) | U-Net encoder–decoder with skip connections | Architectural reference | — | General architecture; not an OCT study |
| He et al. (2016) | Residual learning (ResNet) | Architectural reference | — | General architecture; encoder depth only |
| Venhuizen et al. (2018) | Cascade of networks incorporating retinal anatomy priors | EUGENDA on Spectralis HRA+OCT, plus OPTIMA, 30 volumes across four devices | Dice 0.754 ± 0.136 for intraretinal cystoid fluid; ICC 0.936 for quantification | Quantifies fluid but stops short of a decision rule; no resource reporting |
| Bogunović et al. (2019) | RETOUCH challenge benchmark, eight participating teams | 112 volumes, three vendors: Cirrus, Spectralis, Topcon | Per-fluid Dice, absolute volume difference, detection AUC | Vendor dependence; makes no statement about memory or VRAM |
| Cao et al. (2022) | Pure Swin Transformer U-shaped encoder–decoder | Synapse multi-organ CT; ACDC cardiac MRI — no OCT | Dice and Hausdorff distance | Not an OCT study; cited as architectural background only |
| Isensee et al. (2021) | Self-configuring 2D / 3D / cascade U-Net, chosen by heuristic | 23 public datasets across 11 challenges | Challenge-leading Dice across 23 datasets | Takes a memory budget as input; does not measure cost as an outcome |
| Rasti et al. (2023) | Self-adaptive, multi-attention convolutional network | Public fluid benchmarks including RETOUCH | Dice and related segmentation measures | Resource cost not reported |
| De Fauw et al. (2018) | Two stage: 3D segmentation network then 3D classification network | Moorfields cohort, Topcon 3D OCT, with a Spectralis transfer set | Referral accuracy matching retina specialists | Three-dimensional cost; the decision is learned, not a stated rule |

**Table 2-4. Classification literature, and the saturation it shows.** The accuracies below are the reason this study measures fluid rather than predicting a label.

| Study | Method | Data | Reported accuracy |
| --- | --- | --- | --- |
| Kermany et al. (2018) | ImageNet-pretrained Inception-v3, transfer learning | OCT2017 / UCSD, 108,312 B-scans, Spectralis | 96.6%, sensitivity 97.8%, specificity 97.4%, AUC 99.9% |
| Rasti et al. (2018) | Multi-scale convolutional mixture-of-experts ensemble | Noor Eye Hospital, Tehran; 148 subjects | Precision 98.86%, AUC 0.9985 |
| Yoo et al. (2021) | Few-shot learning with GAN-based augmentation | OCT2017 plus a small rare-disease set | Improvement over baseline from few exemplars |
| Wang et al. (2023) | Hierarchical transformer with OCT multi-head self-attention | The authors' own collected dataset, not a public benchmark | 98.60% |
| Inferrera et al. (2023) | Nine binary VGG-16 classifiers: healthy versus abnormal, plus one per sign | 10,770 central-fovea B-scans screened from 21,500 | 93–99% across the signs |
| Al-Amiry et al. (2024) | Custom CNN with depthwise-separable convolutions | UCSD-v2, with a Duke set as a cross-dataset check | 99.79% on UCSD-v2; 99.69% on Duke |
| Shahzadi et al. (2024) | Custom network against modified VGG-19, Inception-v3, ResNet-101 | 84,495 images in four classes, from Kaggle | 99%; modified VGG-19 97% |
| Memiş et al. (2025) | DenseNet-201 in a deployable decision-support platform | OCT images across CNV, DME and drusen | 94.42%, F1 0.9442 |
| Yang et al. (2025) | Dual-branch ResNet-50 and Swin Transformer with feature fusion | OCT-2017, OCT-2014, OCT-C8 | 99.06%, 99.44%, 98.76% |
| Muchuchuti et al. (2026) | Sparse cross-attention with prototype-based metric learning | Few-shot and out-of-distribution evaluation | Competitive accuracy at 26.8% less computation, 4.1 to 3.0 GFLOPs |

Three observations follow from the second table, and they are the review's reason for existing.

The reported accuracies cluster between 94% and 99.8%, and the highest of them are obtained on the same public benchmark. A field whose benchmark is answered to within a fraction of a percent is measuring the benchmark.

The datasets are not interchangeable, and the table makes the problem visible. Four studies report on OCT2017 or its successor, one on a Kaggle re-distribution of four classes, one on the authors' own unpublished collection, and one on a cohort of 148 subjects from a single hospital. A reader cannot rank 98.60% on a private dataset against 99.06% on a public one, and most of these papers do not ask them to — but nor do they say so.

Only one of the ten reports a resource figure at all. Muchuchuti et al. (2026) give a reduction in floating-point operations beside their accuracy; the remaining nine report accuracy alone. That single row is the clearest statement of the gap this thesis addresses: the resource axis is not contested in this literature, it is absent from it.

### 2-5- From a segmented map to a clinical decision

Very little work closes the distance between a fluid map and a clinical finding, and the distance is where the clinical value lies.

The outstanding exception is De Fauw et al. (2018), which separates the problem into two networks: the first produces a device-independent tissue segmentation map, and the second maps that representation to a referral decision, reaching expert-level performance on referral triage across a large clinical cohort. The design is instructive for two reasons that pull in opposite directions. Its architecture establishes the value of an explicit structural segmentation as an interpretable intermediate representation — a clinician can inspect the tissue map and see why the referral was made, which a direct image-to-decision model does not permit. But the decision itself is **learned** by the second network rather than derived from a stated rule, and the pipeline is three-dimensional with two networks, which places it beyond the resources of the setting this study is concerned with.

The closest published precedent, however, is Tsuboi et al. (2023), and it is close enough that this study's contribution has to be stated against it rather than around it. They segment intraretinal and subretinal fluid automatically from OCT angiography volumes, reduce the segmentation to a single macular fluid volume, and threshold that volume to predict whether a retina specialist treated the eye — a decision those specialists made from the clinical examination and the structural scans without access to the measurement, which makes the reference standard genuinely independent of the thing being evaluated. They publish the curve (AUROC 0.81, 95% CI 0.73 to 0.90), the rule that selects the operating point (Youden's J), the operating point itself (0.031 mm³), and the sensitivity and specificity achieved at it (0.77 and 0.81). That is a calibration from an automatically measured fluid quantity to a clinical decision, published in full. The gap this section describes is therefore narrower than the absence of such work, and an earlier draft of this chapter overstated it.

What the reviewed literature does not contain is such a calibration confirmed on data held apart from the data that produced it. In Tsuboi et al. the 0.031 mm³ cut is the Youden-optimal threshold computed on all 139 eyes, and the sensitivity and specificity reported at it are the sensitivity and specificity of those same 139 eyes; the paper describes no development-and-confirmation split, and its limitations section — which names four others and calls for multi-centre validation — does not raise the optimism that follows from selecting an operating point on the data it is then scored against. The rest of the literature stops earlier still. The segmentation literature reports Dice and derives no finding from it. The classification literature reports accuracy on a label that does not support management. De Fauw et al. close the distance with a learned model at a cost most clinics cannot meet. And nowhere in the reviewed literature is a calibration of this kind reported together with the resource cost of the model that produced it.

The contribution this study can claim against that precedent is therefore narrower than a better number, and more durable for being narrow. Tsuboi et al. establish that thresholding an automatically measured fluid quantity to reach a clinical decision is feasible and clinically motivated. What their design does not supply — and what no work this review found supplies — is independent confirmation of such a threshold: an operating point fixed on one set of eyes and then evaluated, once, on eyes deliberately held back from its selection. That confirmation step is this study's contribution on the clinical side, as the measured accuracy–resource frontier is its contribution on the engineering side.

No numerical comparison between the two studies is drawn here, and none would be sound. The endpoints differ: treatment-required oedema among eyes that already have it, against the presence of disease versus controls. The cohorts differ in centre, device and selection. And the statistic differs — a volume in cubic millimetres from a system with known voxel spacing, against a single-B-scan area in pixels, because this cohort's spacing could not be recovered. Their work establishes that fluid-based thresholding exists and is pursued; it is not a benchmark against which this study's figures can be set.

This is the gap H5 addresses, and the thesis is candid about the scale at which it does so. The validation cohort here is one hundred volumes from a single centre, acquired on one device family, measured in pixel units because physical spacing could not be recovered. That is not a clinical validation study and is not presented as one. It is a demonstration that the calibration step can be specified, frozen and evaluated honestly — which is a methodological contribution, and a precondition for the clinical study that would follow.

The cohort used for it was published as a classification dataset (Rasti et al., 2018), and this study repurposes it for a different question: not whether a network can classify these volumes, but whether a threshold on a segmentation-derived measurement can.

### 2-6- Evaluation, and whether a reported number can be believed

#### 2-6-1- The metric, and the fact that it is a choice

The coefficient now universally called Dice originates in ecology, as a measure of association between species (Dice, 1945). Its ubiquity in medical image segmentation makes it feel like a default rather than a decision, and that feeling is misleading in two ways.

First, metric selection ought to follow from the properties of the task. Taha and Hanbury (2015) review twenty segmentation metrics, provide fuzzy definitions for each, and argue explicitly that the choice should be reasoned rather than inherited — noting, among other difficulties, that multiple incompatible definitions of the same metric circulate in the literature.

Second, and more concretely, *how* a Dice is aggregated is itself a choice with consequences. A Dice can be computed per slice and averaged, or accumulated across a patient's slices into a single ratio. These are different quantities: the first gives a slice containing four fluid pixels the same weight as one containing four thousand, while the second weights by lesion size. The literature frequently does not say which was used.

```latex
\mathrm{Dice}(A,B) = \frac{2\,|A \cap B|}{|A| + |B|}
```

That argument proved concrete in this study, in a way worth reporting in the review because it illustrates the point better than an abstract example could. The frozen design specifies a pooled volumetric Dice per patient. The implementation initially computed a mean of per-batch scores instead — neither declared quantity, and one that varies with the evaluation batch size. On a constructed test case the same predictions scored 0.158 at batch size one and 0.900 at batch size eleven, while the pooled figure was 0.900 at every batch size. For a period, the reported endpoint was a function of a training hyperparameter rather than of the segmentation. All ninety fits were re-run once this was found.

#### 2-6-2- Leakage

The most directly relevant methodological literature concerns leakage, and it is recent. Kapoor and Narayanan (2023) survey machine-learning-based science across seventeen fields, find leakage affecting 294 papers, and provide a taxonomy of eight distinct leakage types ranging from textbook errors to open research problems. In one case study — civil-war prediction — the entire reported advantage of machine learning over older statistical methods disappeared once the leakage was corrected. They propose model info sheets as a practical remedy.

Their taxonomy names two failure modes this thesis encountered, which is the reason the paper matters here rather than as general context.

The first is **non-independence between training and test samples**: splitting data in a way that places closely related observations on both sides of the boundary. In OCT this is immediate, because adjacent B-scans from one eye are highly correlated — they image tissue a few micrometres apart — so a slice-level split places near-duplicates in both training and validation. H4 of this study measures the inflation that produces, on this task and this cohort, rather than assuming it.

The second is **using the test set during the training procedure**, which is subtler and was present in this study's own first implementation. Early stopping and checkpoint selection ran on the same held-out patient whose score was then reported, so the reported figure was a maximum over epochs taken on the data meant to estimate generalisation. No patient-level disjointness check detects this, because no patient crosses a boundary; the leak runs through the stopping rule rather than through the data. It was fixed by nesting the cross-validation, and the correction is documented in §3-2-4.

#### 2-6-3- Reproducibility

Gundersen and Kjensmo (2018) surveyed reporting practice in artificial-intelligence research and found that the information required to reproduce a reported result is frequently absent, proposing a framework for what documentation would suffice.

That finding informs how the present study documents itself: a design frozen and dated before the experiments ran, an amendment log recording every change with its authority and its evidence, a pinned software environment, per-run metadata in every results row, and the held-out predictions saved so that any future metric can be recomputed without retraining.

The last of those provisions was not foresight. It was added only after the endpoint defect described above forced all ninety fits to be re-run, because nothing had been saved from which the correct statistic could be recovered. That sequence is itself an argument for the literature's recommendations: the provision that would have made the error cheap was obvious in hindsight and absent in advance.

### 2-7- Synthesis: the gaps this study addresses

Four gaps emerge from the review, and they map onto the research questions.

**Table 2-5. The four gaps, and the research questions that address them.**

| Gap | What the literature does | What is missing | Addressed by |
| --- | --- | --- | --- |
| Quantification | Classification saturated above 99%; segmentation reports Dice; one study publishes a calibrated fluid-volume threshold with its sensitivity and specificity | A calibration confirmed on data held apart from the data that chose it, and reported alongside the resource cost of the model producing it | RQ4 / H5 |
| Resource cost | Accuracy reported; memory mentioned incidentally, usually without the batch size it was measured at | A measured frontier of accuracy against resource on stated hardware | RQ2 / H2, H3 |
| Dimensionality | 2.5D and pseudo-3D adopted for inter-slice context, including on this study's own cohort, and justified by accuracy alone | What the context costs, and whether the gain exceeds measurement noise | RQ1 / H1 |
| Evaluation integrity | Splitting protocols vary; leakage documented across seventeen fields | A direct measurement of the inflation on this task and cohort | RQ3 / H4 |

The review also fixes the two reference points against which this study's results must be read.

The first is **human disagreement**. The training cohort carries two independent graders, so the agreement achievable on this task is a measured quantity rather than an assumption. That figure anchors how large an architectural difference would have to be before it could be called practically meaningful — though §3-3-3 is careful about what it does and does not license, because an earlier draft of this study used it incorrectly in two different ways.

The second is the **saturation of classification**. It is why this study measures fluid rather than predicting a label, and why its clinical finding is derived from that measurement by a stated and frozen rule rather than learned by a second model. A derived rule can be published, audited, and argued with. A learned decision function can only be evaluated.

## Chapter III — Methodology

### 3-1- System-oriented methodology

The faculty manual's methodology chapter is written for studies with a survey population or a company case. This study has neither. What it has instead is a reproducible pipeline, and the methodology is documented as one: inputs, outputs, metrics, and the controls that make the outputs attributable to the inputs. This follows the structure used by a prior thesis in the same faculty for a comparable system-building study, where a system-oriented methodology section replaced the case study, with each methodological choice justified by citation rather than asserted.

The translation of the manual's demands is direct. The *population* is OCT B-scans of eyes with diabetic macular oedema. The *sample* is the Duke cohort of ten patients for segmentation and the Noor cohort of one hundred volumes for the derived finding. The *sampling method* is not a sample at all but the complete public dataset, evaluated by leave-one-patient-out cross-validation. The manual's requirement to define the population precisely and to beware of bias is where the small sample size, the sparse annotation and the splitting-protocol finding belong, and they are treated there as findings rather than as apologies.

Figure 3-1. Data lineage: from the two source archives to the reported endpoints, with the conversion, audit and freezing steps that make each result attributable. — insert figures/fig-data-lineage.svg

### 3-2- Research design

#### 3-2-1- A frozen design, and why

The commitment that governs everything else is that the design was frozen before any experiment ran. A document of some twelve thousand words fixes the hypotheses and their wording, the endpoints and how they are aggregated, the splitting scheme, the loss, the model-selection rule, the image and batch sizes, the seeds, the statistical plan, and an explicit list of circumstances that would require a result to be discarded rather than reported. It was fixed on 12 October 2026, and from that point nothing in it changed silently. Appendix A reproduces its frozen parameters and its rules; the complete document is retained electronically rather than printed here, and this chapter carries only what a reader needs to follow the argument.

The reason is the one the reproducibility literature gives (Gundersen & Kjensmo, 2018; Kapoor & Narayanan, 2023). Once a result is visible, no choice of endpoint, threshold, split or selection rule made afterwards can be shown to be independent of it, and a choice that cannot be shown independent cannot be defended. Freezing converts those choices from opinions into commitments.

#### 3-2-2- Stage gates

The work proceeded through gates, each closing before the next stage began, and each blocking one specific way the result could have been wrong without anyone noticing.

Figure 3-2. The stage gates, and what each one blocks. A gate passed after the stage it guards is not a gate. — insert figures/fig-governance.svg

**Table 3-1. The stage gates in detail: each stage, its gate criterion, and the failure it blocks.**

| Stage | Gate | What it blocks |
| --- | --- | --- |
| 0 | References verified at source | A review repeating claims never checked |
| 1 | Data audit: checksums, coverage, inter-grader agreement | Training on data nobody inspected |
| 2 | Pipeline: exact-equality checks, metric unit tests | A metric that scores empty slices as perfect |
| Freeze | Design: hypotheses, endpoints, split, selection | Choosing the analysis after seeing results |
| Preflight | Engineering: one fold per arm, 28 assertions | A leak or wiring fault found after 90 fits |
| 3 | Experiments: leakage study, then arms A, B and C | — |

#### 3-2-3- Amendments and factual corrections

A frozen design must still be able to change when it is wrong, and the mechanism matters. Two kinds of change are distinguished, and both are dated and recorded with the superseded text preserved.

An **amendment** changes what the study will do. It is dated, and it is recorded with the evidence that prompted it. One was made. On 13 October 2026, after a convergence diagnostic showed macro Dice still moving by up to 0.49 between the last two recorded epochs, the epoch budget was raised from a maximum of 40 with patience 8 and a minimum of 15, to a maximum of 100 with patience 15 and a minimum of 20. The same amendment resolved three internal inconsistencies: a learning rate given as 1e-4 in one section and 1e-3 in another, the phase to which H5 belonged, and a stale entry in the application mapping. The amendment was necessary rather than cautious: under the corrected implementation one arm selected epoch 42 and another epoch 54, neither of which the old cap could have reached. Appendix B records that amendment in full — the state of the experiments when it was made, the three inconsistencies it resolved, the divergences found while implementing it, and the explicit list of what it did not change — together with the factual corrections, which carry no supervisory authority but are dated and preserve the superseded wording.

A **factual correction** changes a statement about what was measured and leaves the design untouched. Four were made, all concerning the resource measurements, and each is recorded with the original wording intact. Three were entered as they were made; the fourth was found on 20 October 2026 while tracing a figure in Chapter IV back to the measurement it rests on. All four are recorded in the amendment log that Appendix B condenses, each beside the wording it replaced.

#### 3-2-4- Implementation defects, treated as findings

Five defects were found in the instrument: three in the training pipeline, and two more in the interface, during the design work of 19 October 2026. They are reported here, in the methodology, because each is a methodological finding and because the thesis's claim to reproducibility depends on their being disclosed rather than discovered.

The first was a leak through the stopping rule. Early stopping, checkpoint selection and the reported score all ran on the same held-out patient, so the reported number was a maximum over epochs taken on the very data meant to estimate generalisation. It is biased upward by an amount that grows with the epoch budget and that is larger for whichever arm has the noisier validation curve — precisely the comparison H1 makes. No patient-level disjointness check catches it, because no patient crosses a boundary. It was fixed by nested leave-one-patient-out, and a two-epoch preflight had already shown inner-validation Dice at 0.090 against a held-out 0.034 on the same fold, so the magnitude was not hypothetical.

The second was an unseeded pipeline. The frozen design states that the seed governs fold assignment, inner-patient choice, weight initialisation and data order; only the first two were true, because nothing in the sweep path seeded the framework's random number generator, and every fit runs in its own process. Two fits of an identical configuration differed by up to 0.117 Dice — larger than any difference the arms are compared for, and worse than a reproducibility problem, because the analysis pairs arms on the assumption that paired fits differ only in architecture. After the fix, a fit repeated bit-for-bit.

The third was the endpoint defect described in §2-6-1: a mean of per-batch scores in place of the pooled volumetric Dice fixed in advance, varying with batch size. All ninety fits were re-run.

The remaining two were in the interface, and neither could have been found by reading the code. Both appeared only when the application was driven against a real result, which is itself the finding: an instrument's defects are not all visible in its source.

**A measurement was rendered as a finding.** The two result tiles carrying the lesion-slice count and the total fluid volume were marked amber and red respectively, in the markup, fixed rather than driven by any threshold. Every result therefore displayed a permanently amber count and a permanently red volume, whatever had been measured and whatever decision rule was in force. In this interface red denotes the thing that is wrong, so a measurement was presented as a positive finding directly above the panel whose own words read *measurement only, no DME finding inferred* and *uncalibrated threshold — placeholder value, not a clinical result*. The colour contradicted the text, and the colour is what a reader takes in first. This matters more than a styling error because the two-wording mechanism described in §3-4-4 exists precisely to stop an uncalibrated measurement reading as a diagnosis; a coloured number undermined it silently, without appearing in any wording that anyone reviewed. Both tiles are now neutral, and severity remains where it is earned, in the finding panel that encodes it from the threshold actually in force.

**An advertised input path was unreachable.** The inference form offers a volume chosen from the uploaded list or, as a stated alternative, the name of a volume held in the demonstration data. The submit handler accepts either. The select element, however, was marked required, so the browser refused the form before that handler ever ran, and the alternative the interface advertised could not be used — the attempt failed silently, with no message, because no submission was ever dispatched. The defect had gone unnoticed because every uploaded volume in the running instance held a single slice, and the only multi-slice volumes available were reachable solely by the blocked path; the slice viewer had therefore never been exercised against a volume it could page through. Removing the constraint restored the path, and the handler's own check, which refuses an empty pair with a message, is what should have been doing the work throughout.

A third, smaller inconsistency was corrected with them. The slice viewer labelled its position from zero against a zero-based maximum, reading *slice 8 of 15* on a sixteen-slice volume, while the measurement tile a few centimetres above read 16. Both were correct; together they read as an error. The label now counts from one, and the index remains zero-based wherever it is used.

### 3-3- Data

#### 3-3-1- Two cohorts, two roles

**Table 3-2. The two cohorts, and the role each can play.**

|  | Duke / Chiu (2015) | Noor Eye Hospital |
| --- | --- | --- |
| Role | Train and score segmentation | Validate the derived finding |
| Device | Heidelberg Spectralis | Heidelberg Spectralis |
| Unit | 10 subjects, 610 B-scans | 100 volumes, 17–61 B-scans each |
| Labels | Pixel masks on 110 B-scans | Volume-level diagnosis only |
| Supervision | 41,902,080 labelled pixels | 100 labels |
| Supports | H1, H2, H4 | H5 |

A diagnosis says fluid exists somewhere in an eye; it does not say which pixels, so it cannot train segmentation and Dice is undefined on it. What it can do is validate the end of the pipeline, because the derived finding and the specialist's diagnosis are both volume-level and therefore comparable.

#### 3-3-2- Duke: conversion and verification

The source distributes one MATLAB file per patient holding the full volume, two graders' fluid annotations and two graders' layer boundaries. Conversion to this project's PNG layout writes all sixty-one B-scans per patient, not only the eleven annotated ones, because a 2.5D model needs unannotated neighbours as input even though it is supervised only on the annotated centre slice; discarding them would have made the 2.5D arm impossible and silently removed the dimensional comparison. All 720 written images were verified pixel-identical to the source arrays.

Grader 1 is the reference standard, declared in advance. The union and the intersection of the two graders were both rejected: union inflates lesion volume and intersection shrinks it, and either biases the quantity the endpoint measures. A single consistent annotator is not more accurate, but it is interpretable.

Two audit findings bear on the analysis. Inter-grader Dice is **0.4939**, ranging from 0.3427 to 0.6390 across the ten patients. And lesion burden varies twenty-fold between patients, from 0.104% to 2.123% of annotated pixels, so fold heterogeneity is expected and is reported in full rather than averaged away.

Figure 3-3. Lesion burden across the ten Duke patients, spanning a twenty-fold range. Fold heterogeneity is a property of the cohort, not an artefact of the split. — insert figures/fig-lesion-burden.svg

#### 3-3-3- Inter-grader agreement: what it is and is not

The 0.4939 figure is easy to misuse and an earlier draft of this study did misuse it, in two ways since corrected.

It is **not a ceiling**. A model scored against Grader 1 can agree with Grader 1 more closely than Grader 2 does, because it is fitted to that grader's conventions and Grader 2 is not. Nothing forbids a Dice above 0.4939.

It is **not a minimum effect of practical interest** either. It is an agreement level between two annotators; a difference between two architectures is a different quantity that merely shares the scale. The earlier claim — that any arm difference smaller than 0.4939 is practically unimportant — would have ruled out every realistic result in advance, since no plausible 2D-versus-2.5D gap approaches half a Dice point. That claim is withdrawn.

What the figure is used for instead: evidence that the reference standard itself is uncertain; context for how much agreement is achievable on this task at all; the reason every endpoint is reported with a confidence interval and with all ten patient-level values rather than a mean alone; and a standing reason not to overclaim a small apparent difference between arms.

#### 3-3-4- Noor: scope, freezing and measurement units

The validation cohort holds 148 volumes — 50 control, 50 with diabetic macular oedema, and 48 with dry age-related macular degeneration. Phase 1 uses the 100 control and oedema volumes; the 48 are outside the scope of this study and are not read.

The 100 were split at volume level into a calibration half (25 control, 25 oedema) and a held-out half (25 control, 25 oedema) on 8 October 2026 under a recorded seed, before any outcome was computed. The manifest records an anonymous identifier, source folder, class label, partition, B-scan count and SHA-256 per volume, together with the splitting script's own hash and a hash over the assignment body alone, so that a later edit is detectable independently of formatting changes. Re-running the script re-derives the same split from the seed and re-checksums every volume on disk.

One covariate imbalance is reported rather than corrected: the control volumes in the calibration half average 26.2 B-scans against 37.2 in the held-out half. It is not corrected because re-rolling a frozen split until its covariates look agreeable is the habit freezing exists to prevent, and because it bites only a statistic that scales with slice count — which the chosen endpoint does not.

That endpoint choice follows from the cohort's own geometry. An audit of all 100 volumes found uniform 496×512 pixel dimensions but no physical spacing: the resolution unit is recorded as none, and the files carry an acquisition software tag rather than device spacing metadata. The published protocol for the dataset does not match the files as distributed, so spacing could not be recovered from either source. Millimetric measurement is therefore impossible, and fluid is measured in pixels on each B-scan's native grid — never on the model's square input grid, because counting on the model grid would make the reported volume a function of a training hyperparameter; changing the image size from 128 to 256 multiplied it by twenty-three on the training cohort.

More consequentially, slice count is confounded with class: control volumes average 31.7 B-scans against 22.1 for cases, a difference of 9.6. Any statistic summed over slices would therefore partly measure the acquisition protocol rather than the eye. The H5 decision statistic is consequently the **peak single-B-scan intraretinal fluid area in pixels**, which is slice-count independent: a maximum over slices cannot be moved by sampling the same pathology more densely, and padding a volume with normal B-scans leaves it untouched. Mean area per B-scan is recorded as a declared secondary; summed volume is demoted and is no longer the endpoint. This change was made before any Noor outcome was computed or inspected.

```latex
S(V) = \max_{s = 1, …, n_V} a_s , \qquad a_s = \#\left\{\, p ∈ s : ŷ_p = \mathrm{IRF} \,\right\}
```

### 3-4- The application as instrument

The application is the instrument that produces the measurements, and it is documented here in that role rather than as a software product. Its value to the study is that the governance it implements is enforced rather than described.

#### 3-4-1- Architecture and stack

The system is a server-rendered web application: FastAPI for the HTTP layer (Ramirez, 2018), Jinja for templating (Ronacher, 2008), Bootstrap 5 for layout and components, and PyTorch for training and inference (Paszke et al., 2019), with NumPy for array computation (Harris et al., 2020) and SciPy for the statistical routines (Virtanen et al., 2020). Volumes are uploaded as DICOM series, image stacks or archives; training runs as a background job with per-epoch progress; inference produces per-slice overlays, per-compartment measurements and a PDF report.

#### 3-4-2- Where the governance actually lives

Three controls matter for the integrity of the measurements, and in each case the enforcement is in the route rather than in the interface.

- **Training is an administrative action.** The dashboard hides the training and job-monitoring cards from a clinician account, but the hiding is presentation. `POST /train` and the runtime compute-override endpoint each carry a server-side administrative role dependency, so a clinician account is refused by the route whether or not the controls are rendered.
- **The segmentation head is checked against the data.** Before a run starts, the labels actually present in the masks are inspected, and a head narrower than the data is refused while a head wider than the data raises a warning that names the number of channels that would train on empty masks. This exists because a four-class head on a two-class cohort trains output channels on empty masks and makes the reported macro Dice something other than intraretinal fluid Dice.
- **The report states the model's exposure to what it is showing.** A segmentation displayed on a volume the model memorised looks far better than the model is, and no reader can tell by eye. Every report therefore states whether the volume shown was in the model's training set, its validation set, or unseen, derived from the checkpoint's own recorded split.

#### 3-4-3- Selecting a configuration for the host

The application chooses a compute mode and an encoder from the machine it finds itself on. Until 19 October 2026 that choice read graphics memory and nothing else, which had a consequence worth recording: on a machine with no graphics card the encoder test could never pass, so every processor-only host received the same answer regardless of its capacity. A laptop with sixty-four gigabytes of system memory and one with four were treated identically, and the quantity that actually constrains a processor-only fit — system memory — never entered the decision at all.

The rule now reads it. A host with a graphics card is decided as before. A host without one is decided in two steps.

The first is feasibility. The requirement for each encoder is its measured peak resident memory, taken from the instrument study of §4-4-1 rather than estimated, plus the measured variability of that peak across repeats of an identical fit, plus a reserve for the operating system and whatever else the operator has open. A host below the requirement of the smaller encoder is told so, in those terms, because the honest answer there is that the machine is marginal rather than that a smaller model makes it comfortable.

```latex
R(e) = \frac{M_e + v}{1024} + r , \qquad v = 142.5\ \mathrm{MB} , \quad r = 2.5\ \mathrm{GB}
```

The second is preference, where both encoders fit. The smaller one is selected, and the reason is this study's own result rather than caution: the deeper encoder cost substantially more memory and more than twice the time per epoch for an accuracy difference whose interval contains zero. Chapter V states the principle — where the accuracy differences cannot be resolved at this sample size and the resource differences can, the resource differences should decide. The interface reports that the deeper encoder is feasible where it is, and leaves the override to the operator. Selecting the costlier configuration automatically would contradict the study the application exists to run.

Two details are deliberate. The rule reads total system memory rather than memory free at that moment, because free memory moves by whole gigabytes depending on what else is open — on the host used here it was observed below one gigabyte while a browser was running — and a selection whose answer depends on that is not one an operator can reproduce or reason about. And the interface now states which encoder was chosen and why, in a sentence, because an automatic choice whose reasoning is not visible is one nobody can check.

This changes the policy the application implements, not any result. The crossover reported under H3 in §4-5 is a measurement of where the configurations stop being feasible on the tested host, and is unaffected by which configuration the application then chooses. The thresholds themselves are now mixed in status, and the mixture should be stated plainly: the memory requirements are derived from this study's measurements, while the reserve for the rest of the system remains a judgement, and the graphics-memory thresholds inherited from the original rule remain the uncalibrated round numbers they always were. The whole remains what §1-4-3 calls it, a host-specific policy prototype, and a single machine cannot calibrate it further.

#### 3-4-4- The demonstration report, and a rule the application declines to use

The application names a clinical condition, so it must not read as a diagnosis unless a rule entitles it to. Two wordings are implemented and keyed on whether a calibrated rule is in force: condition-linked screening language belongs to the calibrated rule alone, and otherwise the finding reads as a measurement with the condition named only in order to say it is not being inferred. The PDF carries a boxed demonstration-only banner in title weight. The three renderers that produce this text — the assessment module, the browser view and the PDF writer — are kept in step deliberately, since a disclaimer that appears in two of three places is worse than none.

What makes this more than a wording policy is that a calibrated rule now exists and the application still does not use it. H5 locked a cut of 1908 px² with its provenance, and the system can read that record; it declines to act on it, and prints the reason on the report. Three conditions have to hold before the placeholder wording is dropped, and each fails in a way worth distinguishing.

**Provenance.** The cut was calibrated against one checkpoint's output, named in the locked record by hash. A different checkpoint segments differently, so the cut does not transfer to it, and a request served by any other model is refused on that ground alone.

**Statistic.** The cut is calibrated on the peak single-B-scan area in px², where the application's default finding keys on fluid summed over the volume in px³. These are different quantities. Applying 1908 to the second would look authoritative and mean nothing, so the rule names the field it is calibrated for and the application refuses a record whose statistic it does not compute.

**Fitness.** The rule must be good enough to act on, and this one is not. Read once on the held-out half it reaches a sensitivity of 0.44, missing fourteen of twenty-five affected eyes — below the 0.80 the application requires before it will name a condition, which is the weakest operating point §4-7-7 tabulates as worth considering at all. The threshold is therefore loaded, verified, and declined.

The refusal is the designed behaviour rather than an unfinished state, and the distinction it preserves is one a report cannot afford to blur: *no rule has been calibrated* and *a rule exists and this system will not act on it* are different statements, and only the second is true here. A system that published screening language from a rule its own evaluation found unfit would be making a claim the study behind it does not support — which is precisely what the two wordings exist to prevent. The mechanism is built so that nothing has to be rewritten if a later rule passes all three tests; what it demonstrates in the meantime is a system refusing to deploy its own result, and saying why on the page.

### 3-5- Models and arms

Both arms are U-Nets with ImageNet-pretrained residual encoders, identical but for what the encoder receives. The 2D arm takes a single B-scan. The 2.5D arm takes a window of 2K+1 = 7 contiguous B-scans stacked as channels and is supervised only on the annotated centre slice, with the window clamped at volume boundaries so that no window crosses from one patient's volume into another's.

```latex
x_i = \left[\, b_{i-K},\ …,\ b_i,\ …,\ b_{i+K} \,\right] ∈ ℝ^{(2K+1) × H × W} , \qquad K = 3
```

Figure 3-4. The one variable H1 changes: the 2.5D arm receives seven contiguous B-scans as input channels and is supervised on the centre slice alone. — insert figures/fig-25d-input.svg

**Table 3-3. The three arms, and what each one tests.**

| Arm | Mode | Encoder | Tests |
| --- | --- | --- | --- |
| A | 2D | ResNet-18 | Baseline |
| B | 2.5D, K=3 | ResNet-18 | H1 — inter-slice context |
| C | 2D | ResNet-50 | H2 — the alternative memory spend |

The comparison is controlled on everything else: image size 256×256, batch size 4 with 2 gradient-accumulation steps for an effective batch of 8, Adam at a learning rate of 1e-3 with no scheduler, ImageNet weights from the same source with the first convolution adapted to the input channel count, and no augmentation of any kind.

The augmentation policy is stated explicitly because no augmentation is a policy rather than an omission. A horizontal flip would be defensible on a B-scan, and applying it to one arm and not another would confound the comparison entirely.

### 3-6- Training implementation

#### 3-6-1- Fold construction

Nested leave-one-patient-out, ten outer folds. Within each fold, eight patients train, one patient is the inner validation set driving early stopping and checkpoint selection, and one patient is the held-out test set, read exactly once after the weights are fixed. Patient-level disjointness across all three sets is asserted in code, and a violation raises rather than warns.

Figure 3-5. Nested leave-one-patient-out: separating the three jobs the held-out patient previously did at once. — insert figures/fig-nested-cv.svg

The cost is one patient's worth of training data per fold, and it is the right price to pay: an eighth less training data costs a little accuracy in both arms alike, whereas the leak it removes cost an unknown amount unequally.

#### 3-6-2- Selection and stopping

The checkpoint is the epoch with the highest inner-validation macro Dice, ties breaking to the earliest such epoch at a tolerance of 1e-6. An epoch whose Dice is undefined is never selectable, and if no epoch yields a defined Dice the final epoch is kept and the run is flagged in the results file. Early stopping uses the same signal and the same tolerance, with patience 15 epochs, a minimum of 20 and a maximum of 100. Training loss is never consulted for either purpose.

```latex
e^* = \min\left\{\, e ∈ E^{+} \;:\; D_e ≥ \max_{k ∈ E^{+}} D_k - τ \,\right\} , \qquad τ = 10^{-6}
```

```latex
E_{\text{run}} = \max\left( e^* + P ,\ E_{\text{min}} \right) , \qquad P = 15 , \quad E_{\text{min}} = 20 , \quad E_{\text{max}} = 100
```

Ties breaking to the earliest epoch also fixed an inconsistency: selection previously counted a tie as an improvement while early stopping did not, so a converged run reported its best epoch at the very end of its plateau.

#### 3-6-3- Loss and class weights

Cross-entropy weighted by measured pixel frequency, as the inverse square root of frequency normalised to mean 1.0 and clamped, plus a macro soft Dice term excluding background with absent compartments skipped and hallucinated ones penalised. Weights are measured on the training subset of each fold alone, which excludes both the inner and the outer patient.

```latex
w_c = \mathrm{clamp}\left( \frac{u_c}{\frac{1}{C} \sum_{j=1}^{C} u_j} ,\ \frac{1}{50} ,\ 50 \right) , \qquad u_c = \left( \frac{1}{f_c} \right)^{1/2}
```

```latex
L_{\mathrm{CE}} = -\frac{1}{N} \sum_{p=1}^{N} {w_{y_p} \log q_{p, y_p}}
```

```latex
L_{\mathrm{Dice}} = 1 - \frac{1}{\left| C^{+} \right|} \sum_{c ∈ C^{+}} \frac{2 \sum_{p} {q_{p,c} \, y_{p,c}} + s}{\sum_{p} q_{p,c} + \sum_{p} y_{p,c} + s} , \qquad s = 1
```

```latex
L = \frac{1}{2} L_{\mathrm{CE}} + \frac{1}{2} L_{\mathrm{Dice}}
```

The weighting is not cosmetic. This data is over 99% background, so an unweighted cross-entropy is minimised by predicting background everywhere, and that collapse was observed: one run reported a macro Dice of exactly zero on both evaluation sets while background accuracy reached 0.998.

#### 3-6-4- Seeds and process isolation

Three seeds — 42, 43 and 44 — governing fold assignment, inner-patient choice, weight initialisation and batch order. The training loader is given its own generator rather than drawing on the global state, so that batch order cannot depend on how many random draws model construction happened to consume: ResNet-18 and ResNet-50 do not consume the same number, and without the separate generator two arms at the same seed and fold would see their batches in different orders.

Every fit runs in its own process. This is not optional, because peak resident memory is the resource axis of the study and must be attributable to one configuration. Measured with three arms running sequentially in a single process, the 2.5D arm reported a *lower* peak than the 2D arm despite taking seven input channels instead of one — an allocator artefact of running second, since the first fit absorbs one-time initialisation into its high-water mark and later fits reuse memory already returned.

### 3-7- Endpoints

#### 3-7-1- Primary: pooled per-patient Dice

The primary endpoint is per-patient intraretinal fluid Dice with background excluded, aggregated as **pooled volumetric Dice**: all of a patient's annotated slices are concatenated and one ratio is computed over the union, rather than a Dice computed per slice and averaged. Three reasons, all fixed in advance. It is the quantity the clinical measurement corresponds to, since a clinician reads fluid burden over an eye rather than an average of slice-wise agreements. It weights a slice by its lesion size instead of giving a slice holding four fluid pixels the same vote as one holding four thousand. And it has no undefined-slice problem, because an empty slice contributes zero to both numerator and denominator rather than needing a skip rule.

```latex
D_j = \frac{2 \sum_{s ∈ S_j} \left| P_s \cap T_s \right|}{\sum_{s ∈ S_j} \left| P_s \right| + \sum_{s ∈ S_j} \left| T_s \right|}
```

The mean of per-slice Dice is recorded as a declared secondary. A correctly-predicted empty slice is never scored as perfect: thirty-two of the 110 annotated B-scans contain no fluid, and scoring them as perfect would lift a true 0.50 to a reported 0.645 and hand a background-only model a free 0.291.

```latex
D_j^{\text{slice}} = \frac{1}{\left| S_j^{+} \right|} \sum_{s ∈ S_j^{+}} \frac{2 \left| P_s \cap T_s \right|}{\left| P_s \right| + \left| T_s \right|}
```

#### 3-7-2- Resource endpoints

Peak resident memory on the host, not graphics memory, measured one fit per process and reported with the batch size at which it was obtained. Per-epoch wall-clock cost, reported as a median with its range.

Both required an instrument study of their own, because both proved less stable than a single sweep suggests. Peak memory for the largest arm varied by 203 MB between two runs of a bit-identical fit, and per-epoch cost is bimodal: the host throttles after about three hours of sustained load, so an arm measured first on a cool machine and an arm measured later on a throttled one are not comparable. Five repeats per arm were therefore run interleaved rather than arm by arm, and both quantities are reported as medians with ranges, with no repeat excluded.

#### 3-7-3- What would invalidate a result

Declared in advance. Any of the following requires discarding the affected runs rather than reporting them: a disjointness violation raised during splitting; a fold whose validation patient also appears in training; a loss or endpoint changed mid-sweep; a seed added after seeing results; memory or timing figures taken without process isolation; memory reported without its batch size; an H5 threshold calibrated on volumes also used to report sensitivity; and fluid volumes counted on the model grid rather than the native B-scan grid.

This list was applied rather than merely written. Four fits were discarded for timing contamination when an unrelated process shared the host, one for the same reason in a later arm, and all ninety were discarded twice over — once for the seeding defect and once for the endpoint defect.

### 3-8- Statistical plan

The analysis unit is the patient. Each patient is the held-out set in exactly one fold per seed; that patient's predictions are aggregated to one pooled Dice per seed, the three seed values are averaged arithmetically to give one value per patient per arm, and arms are compared as **paired per-patient differences** over ten pairs. The per-seed spread is reported beside each patient value, because a patient whose seeds disagree widely is telling us something the mean hides.

```latex
δ_j = \overline{D}_{j,b} - \overline{D}_{j,a} , \qquad \overline{D}_{j,a} = \frac{1}{3} \sum_{m ∈ \{42, 43, 44\}} D_{j,a,m} , \qquad θ = \frac{1}{10} \sum_{j=1}^{10} δ_j
```

Uncertainty comes from a percentile bootstrap with 10,000 resamples in which the resampling unit is the patient and patients are resampled as **paired units**: when a patient is drawn, both arms' values come with it, so the resampling distribution is of the paired difference and the pairing is preserved. A bias-corrected and accelerated interval is reported beside the percentile interval, never instead of it, because at ten units the jackknife acceleration term is itself estimated from ten points and is not reliable; reporting both and preferring the simpler is more honest than choosing the narrower after seeing them.

```latex
θ^*_{(b)} = \frac{1}{n} \sum_{j=1}^{n} δ_{J_j^{(b)}} , \qquad \mathrm{CI}_{95} = \left[\, Q_{0.025}\left( θ^* \right) ,\ Q_{0.975}\left( θ^* \right) \,\right] , \qquad B = 10\,000
```

```latex
α_1 = Φ\left( z_0 + \frac{z_0 + z_{α/2}}{1 - a \left( z_0 + z_{α/2} \right)} \right) , \qquad z_0 = Φ^{-1}\left( \frac{\#\left\{\, b : θ^*_{(b)} < θ \,\right\}}{B} \right)
```

```latex
a = \frac{\sum_{j=1}^{n} \left( \overline{θ} - θ_{(j)} \right)^{3}}{6 \left[ \sum_{j=1}^{n} \left( \overline{θ} - θ_{(j)} \right)^{2} \right]^{3/2}}
```

A Wilcoxon test over fold-level pairs is **not** used. Folds share training subjects, so those observations are not independent; an earlier draft specified this and was corrected.

Interpretation is estimation only. Ten patients cannot support a claim of equivalence, so an interval containing zero is reported as an inconclusive difference at this sample size and is never written as evidence that the arms perform alike.

### 3-9- Threats to validity, declared in advance

Written before the results existed, in the manner of the prior thesis this chapter's structure follows.

- **Sample size.** Ten annotated patients. Confidence intervals will be wide, a null result is weak evidence of absence, and no equivalence claim is available.
- **Sparse annotation.** Eleven of sixty-one B-scans per patient carry masks, so the 2.5D arm is supervised on a centre slice whose neighbours are unlabelled, and no dense volumetric evaluation is possible.
- **Single reference annotator.** Dice is measured against Grader 1's conventions. A model fitted to those conventions may agree with them more closely than the second grader does, and that must not be reported as human-level performance.
- **Square resize.** A 256×256 resize distorts an anisotropic image, for the reasons given in §2-3-2.
- **One host, CPU only.** All resource measurements are properties of a single machine with 6.3 GB of usable memory and no GPU. H3's crossover is explicitly local.
- **No cross-vendor evidence.** Both cohorts are Heidelberg Spectralis.
- **Pixel units.** The validation cohort's physical spacing is unrecoverable, so H5 is reported in pixel measurements and labelled exploratory, with acquisition heterogeneity stated as attenuating the estimates by an unknown amount.
- **No negative cases in the training cohort.** All ten Duke subjects have oedema, which is why the derived finding must be calibrated on a second cohort and cannot be calibrated where the model was trained.

### 3-10- Software, environment and archiving

Python 3.13.3 with PyTorch 2.13.0+cpu, NumPy 2.5.1, SciPy 1.18.1 and Pillow 12.3.0, on Windows 11 with an eight-core, sixteen-thread processor, 6.3 GB (5.86 GiB) of usable memory and no CUDA device. The environment is pinned in a lock file and recorded in every results row.

One row is written per fit, holding the accuracy and the cost side by side: pooled, slice-wise and batch-mean Dice, per-class Dice, the inner-validation selection signal beside the endpoint so the two cannot be confused, peak and delta resident memory, the batch and accumulation sizes those were measured at, epochs run, selected epoch, whether stopping was early, the degenerate-selection flag, process isolation, wall-clock, and the outer and inner patient identifiers.

The held-out predictions, their targets and their identifiers are saved for every fit — volume and slice index for each scored B-scan — so that any present or future metric can be recomputed without retraining. That provision was added after the endpoint defect forced a full re-run precisely because nothing had been saved from which the correct statistic could be recovered.

## Chapter IV — Results and Discussion

### 4-1- How these results are to be read

Four reading rules were fixed before any result existed, and they are restated here because each of them changes what the numbers below are allowed to support.

**Estimation, not significance testing.** Every comparison is reported as a point estimate with a confidence interval. An interval containing zero is an inconclusive difference at this sample size and is never reported as evidence that two configurations perform alike. With ten patients, a null result and an underpowered one are indistinguishable.

**All ten patient values, not only their mean.** Lesion burden varies twenty-fold across this cohort, so the mean conceals more than it conveys. Per-patient tables are given in full, with the spread across the three seeds beside each value.

**The resource figures carry the instrument's own uncertainty.** Peak memory and per-epoch cost proved less stable than a single sweep suggests, so both are reported as medians with the range observed across five repeats of an identical fit, and no repeat is excluded.

**H5 is exploratory.** The validation cohort's physical voxel spacing could not be recovered, so its measurements are in pixel units on each B-scan's native grid, and the cohort is not uniform in field of view. It was declared in advance that the sensitivity and specificity obtained under those conditions are presented as attenuated by measurement noise of unknown size rather than as clean estimates.

### 4-2- Engineering completion of the sweep

The experiment is ninety fits: three arms by three seeds by ten folds, each in its own process, 24.0 hours of continuous compute. Every arm passed every structural check before any accuracy figure was read.

**Table 4-1. Engineering completion checks on the ninety-fit sweep.**

| Check | Result |
| --- | --- |
| Fits completed | 90 of 90, none failed |
| Coverage | 3 seeds × 10 folds per arm, every pair unique |
| Each patient held out once per seed | No repeats in any arm |
| Degenerate selections | 0 |
| Runs reaching the 100-epoch cap | 0; longest run 69 epochs |
| Stopping rule exact | 90 of 90 obey max(best epoch + 15, 20) |
| Process isolation | Every row |
| On frozen settings | 256 px, 2 classes, batch 4×2, K=3; no off-design flag |

Two figures from this table are worth drawing out. No run reached the epoch cap, which means the budget raised under Amendment 1 was adequate rather than binding in the direction of truncation. And the stopping rule held in all ninety rows, including the one Arm B fit that peaked at epoch 4 and therefore ran to the twenty-epoch minimum rather than to its best epoch plus patience — a case the rule covers explicitly.

#### 4-2-1- What was discarded, and why

The invalidation list fixed in advance was applied rather than merely declared, and the discards are part of the result.

**Table 4-2. Fits discarded under the invalidation list fixed in advance, and what each discard cost.**

| Discarded | Reason | Cost |
| --- | --- | --- |
| 4 Arm A fits | Wall-clock contaminated by a concurrent process on the host | 1 hour |
| 1 Arm C fit | Same, 22% above the arm's median per-epoch cost | 20 minutes |
| All 90 fits | Weight initialisation and batch order were not seeded, contrary to the frozen design | 5 hours |
| All 90 fits | Primary endpoint computed as a mean of per-batch scores rather than pooled per patient | 21 hours |

The last two are implementation defects described in §3-2-4, and both were found before any accuracy figure was reported. The re-runs cost about thirty-one hours of compute in total, which is the price of the discipline rather than evidence against it.

#### 4-2-2- Reproducibility, established rather than asserted

After the seeding defect was corrected, an identical fit repeated bit-for-bit. This was verified three times at increasing scale: a three-epoch fit, a thirty-four-epoch fit returning identical test Dice to sixteen decimal places along with an identical selected epoch, and finally the whole sweep, whose Arm A and Arm B whole-arm means reproduced the superseded sweep exactly at 38.2 epochs and selected epoch 23.2, and 38.4 and 23.4.

The instrument repeat adds a fourth confirmation: five repeats of one identical fit per arm returned identical pooled Dice and identical selected epochs in all three arms, which is what licenses the interpretation of the resource spread in §4-4 as the host's variability rather than the pipeline's.

### 4-3- H1 — inter-slice context and segmentation accuracy

#### 4-3-1- Per-patient results

Pooled volumetric intraretinal fluid Dice per patient, averaged across the three seeds, with the paired difference in the final column.

**Table 4-3. Pooled per-patient intraretinal fluid Dice, by arm.**

| Patient | 2D R-18 | 2.5D R-18 | 2D R-50 | 2.5D − 2D |
| --- | --- | --- | --- | --- |
| Subject\_01 | 0.7531 | 0.7840 | 0.7788 | +0.0309 |
| Subject\_02 | 0.5484 | 0.4837 | 0.5661 | −0.0647 |
| Subject\_03 | 0.3966 | 0.4843 | 0.5241 | +0.0877 |
| Subject\_04 | 0.6127 | 0.5958 | 0.6053 | −0.0168 |
| Subject\_05 | 0.7416 | 0.7199 | 0.6627 | −0.0217 |
| Subject\_06 | 0.6636 | 0.6366 | 0.6859 | −0.0270 |
| Subject\_07 | 0.7454 | 0.7576 | 0.7653 | +0.0122 |
| Subject\_08 | 0.6024 | 0.6036 | 0.6029 | +0.0012 |
| Subject\_09 | 0.3336 | 0.1231 | 0.3207 | −0.2104 |
| Subject\_10 | 0.5299 | 0.6135 | 0.5554 | +0.0835 |
| **Mean** | **0.5927** | **0.5802** | **0.6067** |  |

The spread across patients is the first thing to notice: from 0.33 to 0.75 in the 2D arm. That range is a property of the cohort rather than of the method, and it tracks the lesion burden recorded in the data audit — Subject\_09, the hardest patient in every arm, carries the smallest annotated fluid area at 0.104% of annotated pixels.

#### 4-3-2- The paired comparison

**Table 4-4. Paired comparisons between arms, with percentile and BCa intervals.**

| Comparison | Mean difference | 95% percentile CI | 95% BCa CI | Favours | SD |
| --- | --- | --- | --- | --- | --- |
| 2D − 2.5D | +0.0125 | \[−0.0326, +0.0661\] | \[−0.0260, +0.0812\] | 2D in 5 of 10 | 0.0844 |
| R-50 − R-18 (2D) | +0.0140 | \[−0.0146, +0.0468\] | \[−0.0129, +0.0491\] | R-50 in 7 of 10 | 0.0508 |
| R-50 − 2.5D | +0.0265 | \[−0.0123, +0.0740\] | \[−0.0074, +0.0857\] | R-50 in 6 of 10 | 0.0743 |

All three intervals contain zero. H1-null is therefore not rejected, and under the reading rules of §4-1 that is reported as an inconclusive difference rather than as equivalence.

What can be said positively is narrower but not empty. The point estimate does not favour 2.5D: plain 2D is ahead by 0.0125 on average and in five of ten patients, so inter-slice context at K=3 bought no measurable accuracy on this cohort. The direction matters because 2.5D is the more expensive configuration, and a configuration that costs more while not demonstrably gaining anything is not on the frontier — a point §4-4-3 returns to.

Figure 4-1. Per-patient paired differences for H1, which split five to five, with all three paired comparisons beneath them. Every interval contains zero, and one patient carries the mean — which is why the verdict is inconclusive rather than equivalent. — insert figures/fig-paired-h1.svg

#### 4-3-3- Seed variability dwarfs the architectural effect

This is the most consequential observation in the chapter, and it was predicted before the experiments ran.

**Table 4-5. Seed variability within each arm.**

| Arm | Median seed spread | Largest seed spread |
| --- | --- | --- |
| 2D R-18 | 0.0783 | 0.1832 (Subject\_03) |
| 2.5D R-18 | 0.0796 | 0.2260 (Subject\_02) |
| 2D R-50 | 0.0643 | 0.2721 (Subject\_09) |

The median spread between three seeds on a single patient is about 0.078 Dice. The mean difference between the two architectures is 0.0125. The seed, in other words, moves a patient's score roughly six times as much as the architecture does.

That single comparison explains why the design was rewritten in September 2026 to report estimation rather than a superiority test. An earlier draft had predicted a gain smaller than seed variability and then proposed to test it for superiority — a contradiction identified before the experiments ran, and which these numbers make concrete. It also means any study of this task that reports a single seed per configuration is reporting noise at the magnitude of the effect it claims to measure.

#### 4-3-4- Where 2.5D fails worst

Subject\_09 is worth examining rather than averaging away. The 2.5D arm scores 0.1231 on it against 0.3336 for 2D, a deficit of 0.2104 — by far the largest per-patient difference in the table and the only one above 0.09.

Subject\_09 is also the patient with the least fluid in the cohort. A plausible reading, offered as a hypothesis rather than a result, is that stacking seven B-scans as input channels dilutes a small, spatially confined signal: the centre slice's fluid occupies a small fraction of the input, and six neighbouring slices in which the fluid is smaller still or absent contribute mostly background. On the patients with substantial fluid, 2.5D is level with or ahead of 2D — Subject\_01, Subject\_03, Subject\_07 and Subject\_10 all favour it. Testing that reading would require stratifying by lesion burden with more patients than this cohort has, and it is listed in Chapter V as the clearest line for further work.

#### 4-3-5- What the Dice does not separate

A Dice coefficient folds the two kinds of error into one number. A model that finds fluid where there is none and a model that misses fluid that is there can score alike, and they fail differently in a clinic. The measures below separate them. They are recomputed from the held-out predictions saved for every fit, which is the provision §3-10 records, and they are descriptive additions rather than endpoints: the primary endpoint is unchanged, and nothing here alters the ordering of the arms or any conclusion drawn from it.

**Table 4-6. Accuracy, precision, recall and F-scores by arm.** Aggregated exactly as the primary endpoint is: the confusion matrix is pooled over each patient's annotated slices, the three seeds are averaged, and the ten patients are averaged last.

| Measure | 2D R-18 | 2.5D R-18 | 2D R-50 |
| --- | --- | --- | --- |
| Pixel accuracy | 99.42% | 99.40% | 99.42% |
| Intraretinal fluid precision | 0.5851 | 0.5571 | **0.5952** |
| Intraretinal fluid recall | 0.6559 | 0.6405 | **0.6565** |
| Intraretinal fluid F1 | 0.5927 | 0.5802 | **0.6067** |
| Intraretinal fluid F2 | 0.6186 | 0.6096 | **0.6314** |
| Macro F1 | 0.7949 | 0.7886 | **0.8019** |
| Macro F2 | 0.8077 | 0.8031 | **0.8141** |

Three things in that table carry less than they appear to, and saying so is part of reporting them.

**F1 on the fluid class is the Dice coefficient.** The two are one quantity written twice, so that row reproduces Table 4-3's means exactly rather than confirming them from another direction. It is kept because a reader who looks for F1 should find it, and because the identity is worth stating once.

**Pixel accuracy is near-constant by construction.** The held-out pixels are 99.17% background, so a model predicting background everywhere scores 99.17%. The three arms lie between 99.40% and 99.42%. That is why accuracy appears nowhere in this study as evidence of anything, and why it is given here with its baseline beside it rather than alone.

**Micro-averaged F equals accuracy, at every weighting.** With one label per pixel a false positive for one class is a false negative for the other, so pooled precision and pooled recall are equal and their harmonic mean is that same number. Micro-F1 and micro-F2 are therefore not tabulated: they would repeat the accuracy row under two other names.

What the remaining rows show is new, and is why the table earns its place. Precision is below recall in all three arms — 0.5851 against 0.6559 in the baseline — so false positives outnumber false negatives and every configuration **over-calls fluid rather than missing it**. The Dice cannot show this, because it folds the two errors together. The direction matters for the clinical argument of §4-7: over-calling is the safer failure for a screening-flavoured task, and F2, which weights recall four times precision, is accordingly above F1 in every arm.

The ordering is unchanged on every measure. ResNet-50 leads, the baseline follows and the 2.5D arm is last, which is the ranking Table 4-3 already gives, by differences no larger. And the per-patient spread remains the dominant feature: fluid precision runs from 0.283 to 0.799 across the ten patients in the baseline arm and from 0.166 to 0.785 in the 2.5D arm, so these means conceal at least as much as those in Table 4-3.

### 4-4- H2 — the accuracy–resource frontier

#### 4-4-1- Measuring the instrument before measuring the arms

The resource figures required an instrument study of their own, and the reason is itself a result.

An identical Arm C fit — same seed, same fold, weights returning bit-for-bit identical Dice — reported peak resident memory of 1728.5 MB on one run and 1525.9 MB on another, a difference of 203 MB on a quantity that is supposed to characterise the configuration. Separately, per-epoch wall-clock proved bimodal: the host throttles after about three hours of sustained load and stays throttled, so an arm measured first on a cool machine and an arm measured later on a hot one are not comparable. Arm A's thirty fits split into eighteen at 15.36 s/epoch and twelve at 19.27.

That second effect produced a spurious result which is worth recording as a cautionary one. Comparing Arm B's throttled median against Arm A's cool-dominated median made 2.5D appear 53.7% more expensive per epoch. Compared in a matched thermal state the figure is 22.5%, and an earlier sweep run as three separate invocations gave 23.0%. The 53.7% was an artefact of when each arm happened to run.

An instrument repeat was therefore run: five repeats of one identical fit per arm, **interleaved** A–B–C rather than arm by arm, so that each arm is measured across the same thermal range and arm order cannot become part of the result.

**Table 4-7. The instrument repeat: five identical fits per arm, interleaved.**

| Arm | Peak resident memory, median (range) | Per-epoch cost, median (range) |
| --- | --- | --- |
| A — 2D R-18 | 997.7 MB (995.7 – 1001.4) | 15.52 s (15.39 – 16.92) |
| B — 2.5D R-18 | 1004.0 MB (1003.4 – 1007.1) | 19.31 s (19.16 – 19.65) |
| C — 2D R-50 | 1728.4 MB (1585.9 – 1729.9) | 34.38 s (34.33 – 34.45) |

All three arms returned identical pooled Dice and identical selected epochs across all five repeats, which is what licenses reading the spread above as the host's variability rather than the pipeline's.

Arm C's instability reproduced in the open: one repeat of five came in at 1585.9 MB against a median of 1728.4, a departure of 142.5 MB, while the other four sat within 1.6 MB of each other. It is intermittent, roughly one repeat in five, and it is reported as a measured range with no repeat excluded. Excluding it would have been a post-hoc exclusion rule chosen after seeing which repeat was low.

#### 4-4-2- Memory

2.5D costs **+6.3 MB** over 2D in median peak memory, against within-arm ranges of 5.7 and 3.7 MB. The difference is barely outside what the instrument can resolve and is not an established quantity. ResNet-50 costs **+730.7 MB**, two orders of magnitude outside the noise.

The small 2.5D figure was predicted in advance, and the prediction is worth quoting because the design staked a methodological decision on it. A synthetic two-epoch observation had put the cost at about 9.5 MB at 128², and the design recorded that if it held at full resolution then "memory is not the binding constraint on dimensionality, because only the first convolutional layer widens while activations dominate", and that H2 would then turn on compute and leakage risk instead. Measured on real data at 256²: +3.7 MB in median delta over baseline, +6.3 MB in median peak.

Both figures come from the instrument repeat of §4-4-1. An earlier pass gave the same quantity as a mean rather than a median, and the sweep after it moved that mean by eight megabytes while the other two arms stayed put. A quantity that moves by eight megabytes between sweeps cannot honestly be reported to a tenth of a megabyte, which is why it is now measured as an instrument and reported as a median with its range. Appendix B-4 dates both corrections.

The arithmetic agrees. Only the stem convolution widens from one input channel to seven; every activation after it is identical in the two arms. The additional cost is one input tensor — six extra channels at 256×256×4 bytes across a batch of four, about six megabytes.

This also corrects an estimate made before the measurement existed. A compute-budget table fixed at the freeze had put the difference at +113 MB and called both differences large enough to read; it was built from two-epoch runs, which under-measure a full fit's high-water mark. The correction is dated and recorded with the original wording preserved. The methods note written beside that table was right and the table was wrong by a factor of eighteen.

#### 4-4-3- Compute

Per-epoch cost separates cleanly where memory does not. 2.5D costs **+24.4%** per epoch over 2D, against within-arm ranges of 1.53 s and 0.48 s, which are 9.8% and 2.5% of their medians and do not overlap: the slowest 2D repeat, at 16.92 s, is still faster than the fastest 2.5D repeat at 19.16 s. This is the fourth independent measurement of that quantity, after +20.3%, +22.5% and +23.0% from differently-conditioned runs, and the four agree.

ResNet-50 costs +122% per epoch over 2D ResNet-18, consistent with its depth.

#### 4-4-4- The frontier

**Table 4-8. The accuracy–resource frontier.**

| Arm | Per-patient Dice | Peak memory | Per-epoch cost |
| --- | --- | --- | --- |
| A — 2D R-18 | 0.5927 | 997.7 MB | 15.52 s |
| B — 2.5D R-18 | 0.5802 | 1004.0 MB | 19.31 s |
| C — 2D R-50 | 0.6067 | 1728.4 MB | 34.38 s |

H2 is Pareto dominance, not a ratio: a configuration dominates another when it is at least as accurate at no greater peak memory.

**Arm A against Arm B.** Arm A is more accurate by a point estimate of 0.0125 (interval containing zero), uses 6.3 MB less memory (within the instrument's range), and costs 24.4% less per epoch (clearly separable). Formally the analysis reports Arm A as dominating Arm B, and that claim should be read with its margin in view: 6.3 MB against a 5.7 MB instrument range is a hair outside the noise, not a robust separation on the memory axis. The defensible statement is that **Arm A is at least as accurate as Arm B, indistinguishable from it in memory, and materially cheaper in compute** — so there is no budget at which Arm B is the rational choice among these three, which is the practical content of dominance here.

**Arm C against Arm A.** Arm C is ahead by 0.0140 on an interval containing zero, and costs +730.7 MB and +122% compute to obtain it. Neither dominates: Arm C is nominally more accurate at strictly greater cost. The rule fixed in advance for this case is to report incremental cost with its uncertainty, which amounts to roughly 52 MB per 0.001 Dice — a figure whose numerator is solid and whose denominator is inconclusive, so it is reported as an illustration of the trade-off rather than as a rate to extrapolate from.

```latex
\mathrm{IC} = \frac{M_C - M_A}{D_C - D_A} = \frac{730.7\ \mathrm{MB}}{0.0140} ≈ 52\ \mathrm{MB}\ \text{per}\ 0.001\ \text{Dice}
```

Figure 4-2. The accuracy–resource frontier. Arm A dominates Arm B outright, being more accurate at less memory; A and C both remain on the frontier, so choosing between them is a memory budget decision rather than an accuracy one. — insert figures/fig-frontier.svg

### 4-5- H3 — a host-specific crossover

H3 asks whether a memory budget exists at which the frontier-optimal configuration changes. On these three configurations and this host, it does, and the crossover is trivial to locate: below approximately 1.7 GB of available memory, Arm C cannot run at full resolution and the frontier-optimal configuration is Arm A; above it, Arm C becomes available and the choice turns on whether an inconclusive 0.0140 Dice justifies 730.7 MB.

That is a thinner finding than H3's wording invites, and the thinness is the point. With one CPU-only host and three configurations, a crossover value is a property of this machine. The selection rule implemented in the application is accordingly presented as a host-specific policy prototype whose thresholds are only partly calibrated, as §3-4-3 sets out — an information-systems artefact demonstrating the mechanism, not a generalisable rule. Calibration across hardware profiles is deferred to Phase 3.

One observation does generalise, and it is the infeasibility of the three-dimensional arm. The host segfaults on 3D at full resolution, and the training cohort's sparse annotation — eleven annotated B-scans per patient out of sixty-one — could not supply dense volumetric supervision even on adequate hardware. Reported as a finding rather than an omission, it demonstrates directly that resource availability constrains architectural choice, which is this thesis's own argument.

### 4-6- H4 — the splitting protocol

#### 4-6-1- Result

Ten held-out patients, each with a leaky evaluation set drawn from the eight training patients' slices and a clean set that is the held-out patient itself, both scored from the same selected checkpoint.

**Table 4-9. Leakage: the same weights scored under both splitting protocols.**

| Statistic | Estimate | 95% CI |
| --- | --- | --- |
| Mean optimism | **+0.1098** | \[+0.0388, +0.1883\] |
| Median optimism | +0.1256 | \[+0.0427, +0.1598\] |
| Mean leaky Dice | 0.7632 |  |
| Mean clean Dice | 0.6533 | \[0.5807, 0.7158\] |

The gap is positive in **nine of ten patients**, and the interval excludes zero. H4-null is rejected: slice-level splitting inflates the reported score by about 0.11 Dice on this task and cohort.

Figure 4-3. The same ten sets of weights scored under both splitting protocols. Only the scoring differs, and the resulting optimism is the only interval in this study that excludes zero. — insert figures/fig-leakage.svg

#### 4-6-2- The inflation is larger than the effect H1 measures

Put beside §4-3, the comparison is stark. The difference between the two architectures is 0.0125 Dice on an interval containing zero. The difference made by the splitting protocol is 0.1098 on an interval excluding it — roughly nine times larger, and the only one of the two that this cohort can establish.

A study of this task that split by slice rather than by patient would therefore report a difference attributable to its evaluation design that is an order of magnitude larger than the architectural difference it set out to measure. That is the practical content of H4, and it is the strongest result in this thesis.

#### 4-6-3- The estimate is a floor

A researcher who split by slice would also early-stop and select their checkpoint on that slice-level set, because it would be the only validation set they had. This experiment selects on a separate patient, so its leaky score carries none of that second inflation. Real practice is therefore at least this optimistic and probably more so.

#### 4-6-4- The endpoint correction changed this conclusion, not merely its decimals

Computed on the superseded batch-mean statistic, the same experiment gave +0.0590 with an interval of \[−0.0094, +0.1291\] — a positive point estimate on an interval containing zero, reportable only as inconclusive. On the pooled endpoint fixed in advance the estimate nearly doubles, the interval clears zero, and the count of patients showing the effect rises from seven to nine.

H4 is therefore the hypothesis most directly affected by the metric defect described in §3-2-4, and it is a concrete demonstration of Taha and Hanbury's (2015) argument that metric selection is a methodological decision rather than an inherited default. Had the defect not been found, this thesis would have reported its central methodological finding as inconclusive.

### 4-7- H5 — the derived clinical finding

#### 4-7-1- The model and the rule, both chosen before the data was touched

Two decisions the frozen design had not settled were taken on 17 October 2026, after the arm results were visible and before the validation cohort was touched. Both were taken in the way that removes discretion rather than exercising it, and §4-7-3 sets out how that order is fixed by record rather than asserted.

The **model** is Arm A, 2D with ResNet-18, trained on all ten Duke patients — chosen because it is the baseline designated in advance, so it is selected for its role rather than its score. Arm C had finished marginally ahead at 0.6067 against 0.5927, which is precisely why choosing it at that moment would have been post-hoc model selection, and its advantage is inconclusive in any case.

Training on all ten patients leaves no inner-validation set, so the frozen selection rule had nothing to run on. The epoch count was therefore fixed in advance at **24**, the median selected epoch across Arm A's thirty cross-validation fits, read from the committed results file rather than chosen. Since this model trains on 110 annotated slices where a fold had 88, twenty-four epochs here delivers about a quarter more gradient updates than a fold received, so the count is if anything generous rather than short.

The **rule** is Youden's J — the cut maximising sensitivity plus specificity minus one — approved on the grounds that no clinically justified sensitivity target had been predeclared. An earlier 0.95 sensitivity target had been withdrawn as having been set without clinical rationale, prevalence or a confidence bound, and the calibration function's default of 0.95 was explicitly disabled so that the withdrawn target could not reappear by omission. Youden's J is symmetric, so it cannot be accused of having been tuned toward either error.

```latex
J(t) = \mathrm{Sens}(t) + \mathrm{Spec}(t) - 1 , \qquad t^* = \arg\max_t J(t) = 1908\ \mathrm{px}^2
```

#### 4-7-2- Measurement

All 2,689 B-scans of the 100 in-scope volumes were measured in a single blind pass: the measurement script reads each volume's anonymous identifier, partition and slice count, and not its diagnosis. The statistic is the peak single-B-scan intraretinal fluid area in pixels, computed on each B-scan's native grid after nearest-neighbour upsampling of the predicted label map.

#### 4-7-3- Calibration, on the calibration half alone

**Table 4-10. Peak single-B-scan fluid area by class, calibration half.**

|  | Median peak area | Range |
| --- | --- | --- |
| Oedema (n = 25) | 2732 px² | 386 – 6628 |
| Control (n = 25) | 410 px² | 0 – 1908 |

Youden's J is maximised at a cut of **1908 px²**, with J = 0.68. The optimum is unique: the next-best candidates reach 0.64, so the declared tie rule never had to decide. On the calibration half the cut yields sensitivity 0.68 at specificity 1.00.

The threshold, the rule, the calibration set's identifiers, the model checkpoint's hash and a hash over the whole record were then written to a locked file, which the calibration script refuses to overwrite without an explicit force flag.

**How the order is fixed, and how a reader can check it.** That the cut was chosen before the held-out half was read rests on records rather than on assurance, and every one of them can be re-checked from the files accompanying this thesis. The split was frozen on 8 October 2026 under a recorded seed — nine days before any threshold existed — with a hash taken over the assignment itself, so that an edit to it is detectable independently of formatting. The measurement pass then loaded no label at all: all 2,689 B-scans were measured from the images, and the file it wrote records that no label was read. The cut was computed on the calibration half alone and written at 07:50:36 UTC on 17 October 2026 to a locked record carrying the rule, the cut, the calibration identifiers, the model checkpoint's hash, the split manifest's hash, the measurement file's hash, and a hash over its own body. The held-out half was scored 81 seconds later by a separate script, which recomputes all four of those hashes before it scores anything and refuses to run if one of them has moved.

What that chain rules out is narrow and exact. The cut cannot have been edited after the held-out half was read; the held-out half cannot have been exchanged for another; and the measurements cannot have been recomputed under a different model or a different checkpoint — because each of those would break a hash the evaluation tests before it scores. The four checks were re-run while this chapter was prepared, and all four still hold: the reported result cites the same locked record, unchanged.

Figure 4-4. The calibration-half trade-off between sensitivity and specificity. The Youden cut falls exactly at the top of the control range, which buys perfect specificity and leaves no margin once the held-out cases prove milder. — insert figures/fig-h5-calibration.svg

#### 4-7-4- The held-out result, read once

**Table 4-11. The held-out result, read once.**

|  | Estimate | 95% CI |
| --- | --- | --- |
| Sensitivity | **0.4400** | \[0.2400, 0.6400\] |
| Specificity | **0.9600** | \[0.8800, 1.0000\] |
| Precision | 0.9167 | \[0.7500, 1.0000\] |
| Accuracy | 0.7000 | \[0.6000, 0.8000\] |
| Youden's J | **0.4000** | \[0.2000, 0.6000\] |

Confusion matrix: 11 true positives, 14 false negatives, 1 false positive, 24 true negatives.

```latex
\mathrm{Sens} = \frac{TP}{TP + FN} , \quad \mathrm{Spec} = \frac{TN}{TN + FP} , \quad \mathrm{Prec} = \frac{TP}{TP + FP} , \quad \mathrm{Acc} = \frac{TP + TN}{TP + TN + FP + FN}
```

H5-null is rejected in the weak sense the hypothesis states. Youden's J has an interval excluding zero, so a threshold on peak single-B-scan intraretinal fluid area does separate these volumes better than chance.

The rule is **not clinically useful as stated**, and that is the honest conclusion. Specificity of 0.96 and precision of 0.92 mean that when it calls fluid it is almost always right. Sensitivity of 0.44 means it misses fourteen of twenty-five oedema eyes. A screening rule that misses more than half the cases is not a rule-out anyone could act on, whatever its specificity.

#### 4-7-5- The split earned its keep

Youden's J was 0.68 on the calibration half and 0.40 held out; sensitivity fell from 0.68 to 0.44 while specificity held at 0.96.

Had the threshold been calibrated and reported on the same volumes — the error the frozen split exists to prevent — H5 would have been written up at nearly twice the value it reached on eyes held back from its selection. That held-out value is not itself a clean estimate of discriminative power — the two halves differ in measured severity, as §4-7-6 sets out — but it is the only one of the two obtained without the rule being judged on the data that chose it. This is the same lesson H4 delivers on the training side, arriving independently on the calibration side, and together they are the methodological core of this thesis.

#### 4-7-6- Part of the drop is a covariate difference, not optimism

The two halves are not equally diseased as measured, and this must be reported rather than absorbed into the optimism figure.

**Table 4-12. Measured disease severity in the two validation halves.**

|  | Calibration | Held out |
| --- | --- | --- |
| Oedema, median peak area | 2732 px² | 1858 px² |
| Control, median peak area | 410 px² | 296 px² |

The held-out oedema volumes carry visibly less measured fluid, and the locked cut of 1908 px² sits just above their median, so more than half of them fall below it. Threshold placement and this shift in case severity are therefore both likely to have contributed to the low sensitivity.

They are not established as its only causes, and this study cannot establish that they are. Segmentation error on the held-out volumes cannot be excluded, because the cohort carries no pixel masks against which the segmentation itself could be checked; nor can other differences between the two halves that were not measured — acquisition settings, field of view, image quality, or disease features not captured by peak fluid area. What can be said is that the two halves differ in measured severity, that the cut falls where it does relative to that difference, and that both facts point in the direction the result took.

The frozen split was stratified by class alone, so it could not balance severity — and severity could not have been measured before the model existed to measure it. The imbalance is reported rather than corrected, for the reason fixed in advance: re-rolling a frozen split until its covariates oblige is the habit freezing exists to prevent. A declared secondary analysis stratified by measured burden is listed in Chapter V as future work, but it cannot be run on this split without breaking the single-look rule.

#### 4-7-7- Exploratory calibration-set sensitivity analysis

The locked Youden threshold is the only confirmatory rule in H5. No alternative threshold has been evaluated on the held-out cohort, and none will be: that cohort has had the single reading the design allows, and selecting an operating point against the data meant to judge it is the error the split exists to prevent.

What can be asked without spending data is narrower. On the calibration half alone, where fitting was always permitted, what does the trade-off look like at operating points other than Youden's? The table below answers that and nothing else. It is an exploratory calibration-set sensitivity analysis, declared on 17 October 2026 before it was computed, and it is not a result.

**Table 4-13. Exploratory calibration-set sensitivity analysis.** Calibration performance only; not an H5 result.

| Operating point | Cut (px²) | Sensitivity | Specificity | Precision | Youden's J |
| --- | --- | --- | --- | --- | --- |
| Youden's J — the locked rule | 1908 | 0.68 | 1.00 | 1.00 | 0.68 |
| Target sensitivity 0.80 | 1142 | 0.80 | 0.80 | 0.80 | 0.60 |
| Target sensitivity 0.90 | 814 | 0.92 | 0.72 | 0.77 | 0.64 |
| Target sensitivity 0.95 | 500 | 0.96 | 0.60 | 0.71 | 0.56 |

Sensitivity can be bought on this half: it rises from 0.68 to 0.92 as the cut falls from 1908 px² to 814 px², at a cost in specificity from 1.00 to 0.72.

Four constraints govern how far that reading goes. Every figure is calibration performance, chosen and measured on the same fifty volumes, and optimistic by construction for that reason. The confidence intervals recorded with it hold the cut fixed, so they do not account for the cut having been selected on the same data, and the true uncertainty is wider than they show. The calibration half is the more severely affected of the two, so a cut fitted on it would be expected to sit high for a representative cohort. And the table cannot say how any of these operating points would behave on unseen eyes.

That last question needs a cohort this study does not have. It is listed in Chapter V among the lines for further work, together with the observation that a sensitivity-weighted rule would require a stated prevalence and a clinical rationale for its asymmetry, neither of which this study is in a position to declare.

#### 4-7-8- What H5 does not show

Stated in advance and repeated here because it is the part most easily lost in summary. H5 is **not segmentation validation**. The validation cohort carries one diagnosis per volume and no pixel masks, so no Dice, no boundary error and no segmentation accuracy of any kind is computable on it. What was evaluated is narrower: whether a decision rule applied to predicted intraretinal fluid separates the selected oedema volumes from the selected control volumes in this cohort.

The measurement is in pixel units because the cohort's physical voxel spacing could not be recovered — the files carry no spacing metadata and the dataset's published protocol does not match the files as distributed. Volumes are therefore comparable only between scans of equal dimensions, and this cohort is not uniform in field of view. The estimates above are attenuated by measurement noise of unknown size, exactly as the design declared in advance would be the case if spacing proved unrecoverable.

### 4-8- Discussion

#### 4-8-1- Summary of outcomes

**Table 4-14. Summary of hypothesis outcomes.**

|  | Hypothesis | Outcome | Evidence |
| --- | --- | --- | --- |
| H1 | Compute mode changes per-patient Dice | **Inconclusive**; point estimate does not favour 2.5D | +0.0125, CI \[−0.0326, +0.0661\] |
| H2 | Accuracy and memory define a frontier | **Supported in part**: 2.5D is dominated; A against C is a genuine trade-off | +6.3 MB and +24.4% compute for −0.0125 Dice |
| H3 | A budget exists at which the optimum changes | **Supported, locally only** | Crossover at \~1.7 GB, one host, three configurations |
| H4 | Slice-level splitting inflates reported Dice | **Rejected null** | +0.1098, CI \[+0.0388, +0.1883\], 9 of 10 patients |
| H5 | A thresholded finding separates disease from health | **Rejected null, not clinically useful** | J = 0.40, CI \[0.20, 0.60\]; sensitivity 0.44 |

#### 4-8-2- Against the literature

The accuracy obtained here — a mean per-patient pooled Dice of 0.5927 for the baseline configuration — is not directly comparable with published figures on this task, and the review in §2-6-1 explains why: aggregation differs between studies and is frequently unstated, so a number computed per slice and averaged is not the same quantity as one pooled per patient, and this study's own experience is that the difference can exceed 0.18 on a single fold.

What can be compared is the relationship between the numbers and the human disagreement on the same data. Inter-grader Dice on this cohort is 0.4939, and the per-patient scores of all three arms sit above it. The design anticipated this and stated plainly that it is permitted: a model fitted to Grader 1's conventions can agree with Grader 1 more closely than Grader 2 does, so 0.4939 is not a performance ceiling. The honest claim is therefore narrow — the models reproduce one annotator's conventions closely — and it is explicitly **not** a claim of human-level segmentation. An earlier draft of this study treated 0.4939 as both a ceiling and a minimum effect of practical interest, and both readings were withdrawn.

The finding that inter-slice context buys nothing measurable sits against a literature that has largely adopted 2.5D and 3D inputs on the assumption that it does. This study does not contradict that literature, because its interval contains zero and ten patients cannot establish a null. What it does show is that on this task, at this scale, the effect is smaller than the variation between random seeds — which means studies reporting a single seed per configuration cannot distinguish the effect from the noise, and the field's reporting conventions make it difficult to tell how many of them do.

The resource findings are, as far as this review established, without a direct comparator. The nearest prior work reports a reduction in floating-point operations alongside accuracy (Muchuchuti et al., 2026); the dominant convention is to mention memory in passing without the batch size at which it was measured, which makes it incomparable. The specific finding that 2.5D's memory cost is about six megabytes rather than the hundred-plus that intuition suggests — because only the stem convolution widens — is the kind of result that a frontier study surfaces and an accuracy-only study cannot.

#### 4-8-3- The methodological findings are results

Three implementation defects were found during this study, each before any affected figure was reported, and they are treated here as findings rather than as confessions.

**The checkpoint-selection leak.** Early stopping, checkpoint selection and the reported score all ran on the same held-out patient. The reported number was therefore a maximum over epochs taken on the data meant to estimate generalisation. The bias grows with the epoch budget and is larger for whichever arm has the noisier validation curve — which is exactly the comparison H1 makes, so the leak would have biased the arm comparison and not merely the absolute level. No patient-level disjointness check detects it, because no patient crosses a boundary. This is the second leakage type in Kapoor and Narayanan's (2023) taxonomy, arriving in a pipeline whose author was reading that taxonomy.

**The unseeded pipeline.** The frozen design stated that the seed governed fold assignment, inner-patient choice, weight initialisation and batch order. Only the first two were true. Two fits of an identical configuration differed by up to 0.117 Dice — larger than the effect H1 measures, and more damaging than a reproducibility problem, because the paired analysis assumes paired fits differ only in architecture.

**The batch-dependent endpoint.** Discussed in §4-6-4. Its consequence was to render H4 inconclusive when it is in fact the study's strongest result.

The common feature is worth stating. None of the three announced itself. Every run completed, every log looked healthy, every results row was internally consistent, and each defect was found only because something else was being checked: the leak while writing a specification, the seeding while investigating a timing discrepancy, the endpoint while preparing the analysis. The discipline that found them is the frozen design and the gates — not inspection of the outputs, which looked correct throughout.

The practical recommendation that follows is the one provision this study added only after it was needed: save the held-out predictions and their identifiers. Correcting the endpoint cost a full re-run of ninety fits purely because nothing had been saved from which the correct statistic could be recomputed. The storage required was 664 kilobytes.

#### 4-8-4- Threats that were realised, and threats that were not

Chapter III declared the threats to validity before the results existed. Reporting which ones materialised is part of honouring that declaration.

**Realised.** Sample size dominates everything: four of the five hypotheses return intervals that contain zero or are wide enough to be compatible with substantially different effects. Fold heterogeneity was expected and appeared, with per-patient scores spanning 0.12 to 0.78 across the three arms. The unrecoverable voxel spacing forced H5 into pixel units, as the declared fallback anticipated. And the covariate imbalance between the validation halves, which the frozen split could not control for, materially depressed the held-out sensitivity.

**Not realised, or not detectably so.** No disjointness violation was raised in any of the ninety fits. No run reached the epoch cap, so no result was truncated by the budget. Seed variability, although large relative to the architectural effect, did not prevent the paired design from producing usable intervals, because pairing removes the between-patient variance that would otherwise have swamped them. And the square-resize distortion, declared as a threat, cannot be shown to have harmed anything measurable here — which is not evidence that it is harmless, only that this study has no instrument to detect it.

**A threat not declared in advance, and found during the work.** The host's thermal behaviour. Per-epoch cost is bimodal because the machine throttles under sustained load, and an arm measured first on a cool host is not comparable with an arm measured hours later on a hot one. It produced a spurious 53.7% figure where the matched comparison gives 22.5%. Nothing in the design anticipated it, and it is recorded here so that any replication of this study on a laptop interleaves its arms rather than running them in sequence.

## Chapter V — Conclusion and Recommendations

### 5-1- What was asked and what was done

This study set out to measure something the literature on retinal fluid segmentation has largely left unmeasured: not whether a network can delineate intraretinal fluid, which is established, but what the architectural choices cost, whether the costlier choice buys anything, and whether a clinical finding can be derived from the measurement by a stated rule and then honestly evaluated.

What was done is ninety cross-validation fits across three configurations, three seeds and ten patients under a design frozen before any experiment ran; a slice-leakage experiment on the same cohort; an instrument study of the resource measurements themselves; and a calibration of a volume-level finding on an independent cohort of one hundred volumes, with the threshold locked before the held-out half was read once.

The result is a frontier with uncertainty attached to both of its axes, four of five hypotheses answered within the limits of a ten-patient cohort, and three implementation defects found and documented before any affected figure was reported.

### 5-2- Answers to the research questions

**RQ1 — Does inter-slice context improve fluid segmentation enough to justify its cost?** No, on this evidence. The paired difference between the two-dimensional and two-and-a-half-dimensional arms is +0.0125 Dice in favour of plain two-dimensional, with a confidence interval of \[−0.0326, +0.0661\] that contains zero. The answer is therefore reported as inconclusive on accuracy — ten patients cannot establish a null — but the direction is informative when set beside cost: the point estimate does not favour the costlier configuration, which runs 24.4% slower per epoch. There is no budget among these three configurations at which the two-and-a-half-dimensional arm is the rational choice.

A more specific observation deserves to survive into any follow-up. The seed moves a patient's score about six times as much as the architecture does — a median spread of 0.078 Dice across three seeds against an architectural difference of 0.0125. Any study of this task that reports a single seed per configuration is reporting noise at the magnitude of its claimed effect.

**RQ2 — What memory budget justifies which architecture?** The answer separates cleanly into a part that is solid and a part that is not. Encoder depth is expensive and plainly measurable: ResNet-50 costs +730.7 MB of peak resident memory and +122% per-epoch compute, two orders of magnitude outside the instrument's own variation, for an accuracy gain of +0.0140 Dice whose interval contains zero. Dimensionality is almost free in memory and not free in compute: the two-and-a-half-dimensional arm costs about +6.3 MB, which is barely outside what the instrument can resolve, and +24.4% per epoch, which is not.

The memory finding was predicted in advance by the design's own methods note and contradicted by its budget table, which had estimated +113 MB. The measurement vindicated the note: only the stem convolution widens from one input channel to seven, every activation after it is identical, and the additional cost is one input tensor of about six megabytes. The table was corrected by a dated factual correction with the original wording preserved.

**RQ3 — How much does the splitting protocol inflate reported performance?** By about 0.11 Dice on this task and cohort: mean optimism +0.1098 with an interval of \[+0.0388, +0.1883\], positive in nine of ten patients. This is the study's most robust finding and the only hypothesis whose interval excludes zero on the accuracy axis.

Its significance is comparative. The inflation attributable to the evaluation design is roughly nine times the difference between the two architectures the study set out to compare. A study of this task that split by slice rather than by patient would therefore report an artefact of its own method that dwarfs the effect it claims to measure. The estimate is also a floor, because a researcher splitting by slice would additionally select their checkpoint on that slice-level set, which this design does not.

**RQ4 — Can a clinically useful finding be derived from segmentation by a calibrated threshold?** Partially, and not usefully as it stands. Thresholding the peak single-B-scan intraretinal fluid area at 1908 px² — a cut chosen by Youden's J on the calibration half and locked before the held-out half was read — gives sensitivity 0.44 \[0.24, 0.64\], specificity 0.96 \[0.88, 1.00\] and Youden's J 0.40 \[0.20, 0.60\] on fifty held-out volumes. The interval on J excludes zero, so the rule separates better than chance; a rule that misses fourteen of twenty-five affected eyes is not a rule-out any clinician could act on.

The methodological half of the answer is more positive than the clinical half. The calibration step can be specified in advance, frozen with its provenance, and evaluated exactly once — and doing so revealed that the same rule would have appeared nearly twice as discriminative had it been calibrated and reported on the same volumes, with Youden's J falling from 0.68 to 0.40.

### 5-3- Contributions

#### 5-3-1- Empirical

A measured accuracy–resource frontier for intraretinal fluid segmentation on a clinical cohort, with uncertainty on both axes and the batch size at which every memory figure was obtained. The resource axis carries its own measured variability, which required a separate instrument study: peak memory for the largest configuration varies by up to 142.5 MB across repeats of a bit-identical fit, and per-epoch cost is bimodal because the host throttles under sustained load.

A quantification of what the splitting protocol inflates, on the same task, cohort and pipeline as the architectural comparison — which is what makes the two directly comparable, and what gives the comparison in §4-6-2 its force.

The finding that inter-slice context at K=3 costs almost nothing in memory, for a physically explicable reason, and a measurable amount in compute. This is the kind of result an accuracy-only study cannot produce.

#### 5-3-2- Methodological

Three implementation defects, each found before any affected figure was reported, each documented with its evidence, and each an instance of a pattern the reproducibility literature describes: a checkpoint selected on the patient whose score was reported; a pipeline that did not seed what its own specification said it seeded, so that two runs of an identical configuration differed by more than the effect being measured; and a primary endpoint computed in a way that varied with the evaluation batch size, which rendered the study's strongest result inconclusive until it was corrected.

None of the three announced itself. Every run completed, every log looked healthy, and each was found only because something else was being checked. That is the argument for the apparatus rather than for inspection of outputs.

An operational account of what freezing a study design actually requires: an amendment distinguished from a factual correction, both dated, with superseded text preserved; a reference ledger in which bibliographic and content claims are verified separately because they fail separately; a declared list of circumstances that would invalidate a result, applied rather than merely stated; and an instrument study conducted before the quantities it measures are compared.

#### 5-3-3- The system

The research information system is the instrument, not the contribution, and its value is that the governance it implements is enforced rather than described. Training is restricted by a server-side role dependency rather than by a hidden button; the segmentation head is checked against the labels actually present in the data before a run starts; every report states whether the volume shown was in the model's training set, derived from the checkpoint's own recorded split; and the clinical wording is keyed on whether the calibrated threshold is in force, so that an uncalibrated measurement cannot read as a diagnosis.

For a management information systems thesis, that is the point: the system exists so that a claim about the models can be audited by someone who did not run them.

### 5-4- Limitations

The limitations below were declared in Chapter III before the results existed. Which of them materialised is reported in §4-8-4; what follows is what they mean for the claims.

**Ten patients.** This is the binding constraint on everything. Four of five hypotheses return intervals that contain zero or are wide enough to be compatible with substantially different effects. No equivalence claim is available, and none is made.

**Sparse annotation.** Eleven of sixty-one B-scans per patient carry masks. The two-and-a-half-dimensional arm is therefore supervised on a centre slice whose neighbours are unlabelled, and no dense volumetric evaluation is possible on this cohort at all.

**One reference annotator.** Dice is measured against Grader 1's conventions. All three arms score above the measured inter-grader Dice of 0.4939, which the design anticipated as permissible — a model fitted to one grader's conventions may agree with that grader more closely than a second grader does. It is reported as reproducing one annotator's conventions and explicitly not as human-level segmentation.

**One host, no GPU.** Every resource figure is a property of a single CPU-only machine with 6.3 GB of usable memory. The crossover identified under H3 is local by construction, and the three-dimensional arm's infeasibility is a fact about this host and this cohort's annotation density, not a general claim.

**Pixel units for the derived finding.** The validation cohort's physical voxel spacing could not be recovered: the files carry no spacing metadata and the dataset's published protocol does not match the files as distributed. H5's estimates are attenuated by acquisition heterogeneity of unknown size and are labelled exploratory.

**A single-centre validation cohort with an uncontrolled covariate.** The hundred validation volumes come from one centre on one device family, and the two halves differ in measured disease severity — median peak fluid area of 2732 px² in the calibration half against 1858 in the held-out half. The split was stratified by class alone, and severity could not have been measured before the model existed to measure it.

**No cross-vendor evidence.** RETOUCH could not be obtained and both cohorts are Heidelberg Spectralis, so generalisation across devices is untested.

### 5-5- Recommendations

#### 5-5-1- For research practice on this task

These follow directly from the results and are, in the author's view, the most transferable part of the study.

1. **Split by patient, and if you split by slice, measure what it costs you.** The inflation on this task is about 0.11 Dice, nine times the architectural difference under test. A paper comparing architectures under slice-level splitting is reporting its own evaluation design.
2. **Report at least three seeds per configuration, and publish the spread.** A single seed cannot distinguish the effect from the noise when the seed moves a patient's score six times as much as the architecture does.
3. **State how the Dice was aggregated.** Pooled per patient and the mean of per-slice scores are different quantities, and the difference exceeded 0.18 on a single fold in this study. A paper that does not say which it used cannot be compared with one that does.
4. **Report memory with the batch size it was measured at, and measure the instrument first.** An identical fit here varied by 142.5 MB across repeats, and per-epoch cost varied by 25% with the host's thermal state. A single measurement of either is not a property of the configuration.
5. **When measuring resources across configurations, interleave them.** Running one configuration to completion before the next makes arm order part of the result: it produced a spurious 53.7% compute difference here where the matched comparison gives 22.5%.
6. **Save the held-out predictions and their identifiers.** Correcting one endpoint definition cost a full re-run of ninety fits purely because nothing had been saved from which the correct statistic could be recomputed. The storage required was 664 kilobytes.

#### 5-5-2- For a clinic considering deployment

On this evidence, the two-dimensional ResNet-18 configuration is the one to run. It is at least as accurate as the two-and-a-half-dimensional alternative, indistinguishable from it in memory, and 24.4% cheaper per epoch; and it is within 0.014 Dice of the ResNet-50 configuration that costs an additional 730.7 MB. None of those differences is established, which is itself the recommendation: where the accuracy differences cannot be resolved at this sample size, the resource differences can, and they should decide.

The derived finding is not ready for clinical use and should not be presented as though it were. At a sensitivity of 0.44 it is a rule-in rather than a rule-out: when it reports fluid it is almost always right, which may have value in triage, but it misses more than half of affected eyes and cannot be used to exclude disease. The application's two-wording mechanism exists precisely so that this distinction survives contact with a user.

#### 5-5-3- For further work

In the order the author would pursue them.

**Stratify by lesion burden.** The clearest single lead in the results. The two-and-a-half-dimensional arm's largest deficit by far — −0.2104 Dice — falls on the patient with the least fluid in the cohort, and it is level with or ahead of the two-dimensional arm on the patients with substantial fluid. The hypothesis that stacking seven channels dilutes a small, spatially confined signal is testable, and if it holds then inter-slice context is useful for large lesions and harmful for small ones, which no single average can express. It needs more patients than this cohort has.

**Recover physical spacing, or acquire a cohort that has it.** This would move H5 from pixel areas to mm³ and make the threshold transferable between devices, which is the single largest obstacle to the finding being clinically meaningful.

**Re-calibrate the finding with a clinical rationale for its operating point.** Youden's J was the right choice in the absence of a declared clinical asymmetry, but screening is asymmetric in practice: missing disease usually costs more than over-referring. A sensitivity-weighted threshold with a stated prevalence and a confidence bound would be a different and probably more useful rule — and the calibration function now requires that rationale to be supplied rather than defaulting to a target nobody justified.

**Obtain a second annotator for the validation cohort, or a segmentation-annotated validation cohort.** H5 currently validates a decision rule and not the segmentation beneath it, because the validation cohort has no masks. That limit is structural, not incidental.

**Cross-vendor evaluation.** Both cohorts here are from one manufacturer. RETOUCH, or any multi-device cohort, would test whether the frontier measured on this hardware and these images holds elsewhere.

**Repeat the resource measurements on a GPU host.** Every resource finding is CPU-bound and single-host. Whether the dimensionality-is-nearly-free-in-memory result survives on accelerator hardware, where memory pressure behaves differently, is an open and practically important question.

### 5-6- Closing

The study began from the observation that classification on retinal OCT is saturated while the measurement clinicians actually need — how much fluid, where, and whether it is receding — is reported in the literature as a Dice coefficient and rarely taken further. It ends with a modest and specific set of answers: inter-slice context does not pay for itself here, encoder depth is expensive and not demonstrably worth it, a derived clinical finding can be specified and honestly evaluated but is not yet useful, and the way a study splits its data matters more than the architecture it chooses.

The last of those is the finding the author would defend most firmly, and it was not the one the study set out to produce. It emerged because the design was frozen before the experiments ran, because the gates were closed in order, and because three defects that no output would have revealed were caught by apparatus rather than by inspection. On a ten-patient cohort, that discipline is not a supplement to the result. It is most of what makes the result worth reporting at all.
