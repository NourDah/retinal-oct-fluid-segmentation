"""Gate 1: the reference-verification ledger.

The supervisor's requirement: for every reference in the literature review,
check the authors, title, year, venue, volume, pages and DOI against the
primary publication; record the dataset and device, the task, the
architecture and baseline, the reported metrics and any accuracy, memory,
robustness or generalisation claim; and state whether the paper genuinely
supports what the review says about it. Revise or remove every unsupported
claim.

    python scripts/reference_ledger.py            # write audit/reference_ledger.{json,csv}
    python scripts/reference_ledger.py --summary  # print the verdict counts

HOW THE VERDICTS ARE ASSIGNED
-----------------------------
Two things are verified separately, because they fail separately. A citation
can be bibliographically perfect and still be attached to a claim the paper
does not make -- which is the failure mode that matters for a review.

    bib     the bibliographic record, checked against Crossref, the
            publisher's record, or the DOI itself.
    claim   what the review asserts about the paper's content.

and each gets one of:

    verified    checked against a primary or publisher record and correct
    corrected   checked and found wrong; the correction is recorded here
    unsupported the source does not say this, or does not exist
    unverified  not checkable from the access available -- see below
    pending     bibliographically verified, but not cited anywhere yet, so
                there is no content claim to check. Introduced 15 October 2026
                with the background references added to meet the manual's
                35-40 reference requirement. A claim is only verifiable
                against the sentence that makes it, and those sentences arrive
                with Chapter II; calling these "verified" beforehand would be
                the exact error this ledger exists to catch.

UNVERIFIED IS A RESULT, NOT A GAP
----------------------------------
UPDATE, 12 October 2026: the verification pass is COMPLETE. All seven
claims previously marked unverified were read at source and resolved --
five confirmed as written, two corrected. The publisher interstitials that
had blocked them (Optica's loading page, IEEE Xplore's client-side
rendering) were got past with a browser, so none of the three rows marked
"needs institutional access" actually needed it. The paragraph below is
kept because the distinction it draws still governs how the ledger reads.

Several content claims are quantitative figures from IEEE conference and
journal papers behind a paywall with no author copy and no accessible
abstract. Their bibliographic records verify cleanly; the numbers quoted from
them do not. Recording that honestly is the point of the ledger: an
"unverified" row tells the reader exactly which sentences in the review rest
on an unchecked figure, and what access would settle it. Guessing, or
treating a confirmed DOI as if it confirmed the sentence attached to it,
would defeat the exercise.

Every such row names what is needed, so the list doubles as the request to
put to a university library.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

VERIFIED_UTC = "2026-10-08"

# ---------------------------------------------------------------------------
# The ledger. One entry per reference in "literature review - corrected.docx",
# plus the two cited in-text but absent from the reference list, plus the
# dataset citation the review is missing entirely.
# ---------------------------------------------------------------------------
LEDGER: list[dict] = [
    {
        "key": "Chiu2015",
        "as_cited": ("Chiu, S. J., et al. (2015). Kernel regression based segmentation "
                      "of optical coherence tomography images with diabetic macular "
                      "edema. Biomedical Optics Express, 6(4), 1172-1194."),
        "bib": "verified",
        "doi": "10.1364/BOE.6.001172",
        "authors_verified": ("Chiu, S. J., Allingham, M. J., Mettu, P. S., Cousins, "
                              "S. W., Izatt, J. A., & Farsiu, S."),
        "venue_verified": "Biomedical Optics Express, 6(4), 1172-1194",
        "dataset_device": "Duke DME cohort, 10 subjects, Heidelberg Spectralis",
        "task": "segmentation (8 retinal layers + fluid)",
        "architecture": "kernel regression classification + graph theory / dynamic programming",
        "metrics": "layer boundary error in pixels; fluid Dice against two graders",
        "claim": "verified",
        "review_says": ("kernel regression + graph search on Duke DME; interpretable but "
                         "struggles with low contrast and fluid-induced deformation"),
        "notes": ("The only reference this project verifies independently rather than "
                   "bibliographically: scripts/audit_duke.py and "
                   "scripts/verify_conversion.py read the actual distributed archive. "
                   "10 subjects, 61 B-scans each, 11 annotated per subject, two graders, "
                   "inter-grader Dice 0.4939 -- all confirmed from the data. Crossref "
                   "carries only the first page; the 1172-1194 range is consistent "
                   "across the publisher record and secondary sources."),
        "action": "none",
    },
    {
        "key": "DeFauw2018",
        "as_cited": ("De Fauw, J., et al. (2018). Clinically applicable deep learning "
                      "for diagnosis and referral in retinal disease. Nature Medicine, "
                      "24(9), 1342-1350."),
        "bib": "verified",
        "doi": "10.1038/s41591-018-0107-6",
        "authors_verified": ("De Fauw, J., Ledsam, J. R., Romera-Paredes, B., Nikolov, "
                              "S., Tomasev, N., et al."),
        "venue_verified": "Nature Medicine, 24(9), 1342-1350",
        "dataset_device": "Moorfields OCT cohort; Topcon 3D OCT (and a Spectralis transfer set)",
        "task": "segmentation then classification (two stage)",
        "architecture": "3D U-Net segmentation network + 3D classification network",
        "metrics": "referral decision accuracy vs retina specialists; segmentation agreement",
        "claim": "verified",
        "review_says": ("two-stage architecture on 3D OCT; first network produces a tissue "
                         "map, second produces referral urgency; establishes the role of "
                         "explicit structural segmentation in interpretability"),
        "notes": "Accurate as stated.",
        "action": "none",
    },
    {
        "key": "Kermany2018",
        "as_cited": ("Kermany, D. S., et al. (2018). Identifying Medical Diagnoses and "
                      "Treatable Diseases by Image-Based Deep Learning. Cell, 172(5), "
                      "1122-1131."),
        "bib": "corrected",
        "doi": "10.1016/j.cell.2018.02.010",
        "authors_verified": "Kermany, D. S., Goldbaum, M., Cai, W., et al.",
        "venue_verified": "Cell, 172(5), 1122-1131.e9",
        "dataset_device": "OCT2017 / UCSD, 108,312 B-scans; Heidelberg Spectralis",
        "task": "classification (CNV, DME, drusen, normal)",
        "architecture": "ImageNet-pretrained **Inception-v3**, transfer learning",
        "metrics": "96.6% accuracy, 97.8% sensitivity, 97.4% specificity, AUC 99.9%",
        "claim": "unsupported",
        "review_says": ("transfer learning via fine-tuned **VGG16** models achieving "
                         ">96% accuracy"),
        "notes": ("The architecture is wrong. Kermany et al. used Inception-v3 pretrained "
                   "on ImageNet, not VGG16. In comparative studies on the same task VGG16 "
                   "reaches about 93.9%, so the error also misattributes the headline "
                   "figure to the weaker architecture. The >96% accuracy claim itself is "
                   "correct (96.6%). The same error is repeated in the summary table, "
                   "which lists 'VGG16 / Custom CNN' for this row. Page range should carry "
                   "the .e9 extent."),
        "action": ("Replace 'VGG16' with 'Inception-v3' in section 2.2 AND in the summary "
                    "table row 'Standard CNNs'."),
    },
    {
        "key": "Bogunovic2019",
        "as_cited": ("Bogunović, H., et al. (2019). RETOUCH: The Retinal OCT Fluid "
                      "Detection and Segmentation Benchmark and Challenge. IEEE "
                      "Transactions on Medical Imaging, 38(8), 1858-1874."),
        "bib": "verified",
        "doi": "10.1109/TMI.2019.2901398",
        "authors_verified": ("Bogunović, H., Venhuizen, F., Klimscha, S., Apostolopoulos, "
                              "S., et al. (31 authors)"),
        "venue_verified": "IEEE Transactions on Medical Imaging, 38(8), 1858-1874",
        "dataset_device": ("RETOUCH: 112 volumes, three vendors -- Cirrus (Zeiss), "
                            "Spectralis (Heidelberg), T-1000/T-2000 (Topcon)"),
        "task": "detection and segmentation of IRF, SRF, PED",
        "architecture": "challenge benchmark across 8 participating teams",
        "metrics": "per-fluid Dice, absolute volume difference, detection AUC",
        "claim": "corrected",
        "review_says": ("multi-vendor benchmark; detection approached inter-observer "
                         "agreement; PED segmented more consistently than SRF and IRF; "
                         "a method using no denoising was robust to speckle; the paper "
                         "makes no statement about GPU memory or VRAM"),
        "notes": ("The body text was corrected in a previous revision and is now accurate. "
                   "The error SURVIVES in the summary table, where the 'Segmentation "
                   "Models' row still lists 'high VRAM footprint' as a limitation of this "
                   "group. The paper contains no mention of VRAM, GPU or memory, so that "
                   "cell is unsupported. It also reports robustness to speckle, the "
                   "opposite of what a 'vendor dependency / speckle sensitivity' framing "
                   "implies."),
        "action": ("Delete 'high VRAM footprint' from the summary-table 'Major Limitation' "
                    "cell for the Segmentation Models row, or move it to the gap analysis "
                    "where it is this thesis's own observation and not attributed to any "
                    "cited paper."),
    },
    {
        "key": "Venhuizen2018",
        "as_cited": ("Venhuizen, F., et al. (2018). Robust automated segmentation of "
                      "fluid bodies in retinal OCT using deep learning. Biomedical "
                      "Optics Express, 9(4), 1545-1561."),
        "bib": "corrected",
        "doi": "10.1364/BOE.9.001545",
        "authors_verified": ("Venhuizen, F. G., van Ginneken, B., Liefers, B., van Asten, "
                              "F., Schreur, V., Fauser, S., Hoyng, C., Theelen, T., "
                              "& Sánchez, C. I."),
        "venue_verified": ("Deep learning approach for the detection and quantification "
                            "of intraretinal cystoid fluid in multivendor optical "
                            "coherence tomography. Biomedical Optics Express, 9(4), "
                            "1545-1569"),
        "dataset_device": ("EUGENDA cohort on Heidelberg Spectralis HRA+OCT; plus the "
                            "public OPTIMA set of 30 volumes across FOUR devices -- Heidelberg "
                            "Spectralis, Zeiss Cirrus, Topcon 3D 2000 and Nidek RS3000"),
        "task": "segmentation and quantification of intraretinal cystoid fluid",
        "architecture": "cascade of neural networks incorporating retinal anatomy priors",
        "metrics": ("Dice 0.754 +/- 0.136 for IRC segmentation; intraclass "
                       "correlation 0.936 for quantification"),
        "claim": "corrected",
        "review_says": ("evaluated intraretinal cystoid fluid detection across Heidelberg, "
                         "Topcon and Cirrus; addressed scanner variability and volumetric "
                         "quantification consistency"),
        "notes": ("Verified at source 12 October 2026 (Optica open access). The "
                   "cascade-of-networks architecture with retinal anatomy priors is "
                   "confirmed verbatim in the abstract, as are the page range and the "
                   "metrics. THE VENDOR COUNT WAS WRONG: the review named three "
                   "devices (Heidelberg, Topcon, Cirrus) and the paper evaluates on "
                   "FOUR, omitting Nidek RS3000. The title and page range were "
                   "corrected in an earlier pass; the vendor list is corrected now."),
        "action": ("Done. Body text now names all four devices."),
    },
    {
        "key": "Rabbani2021",
        "as_cited": ("Rabbani, H., et al. (2021). Fully convolutional networks for "
                      "multi-class retinal fluid segmentation in OCT images. Journal of "
                      "Biophotonics, 14(3), e202000211."),
        "bib": "unsupported",
        "doi": "10.1002/jbio.202000211 -- DOES NOT RESOLVE (Crossref 404)",
        "authors_verified": "none -- no such publication located",
        "venue_verified": "none",
        "dataset_device": "n/a",
        "task": "n/a",
        "architecture": "n/a",
        "metrics": "n/a",
        "claim": "unsupported",
        "review_says": ("a cascaded pipeline using ENet and U-Net to isolate a region of "
                         "interest and segment intraretinal and subretinal fluid across "
                         "public datasets"),
        "notes": ("This reference could not be located in any form. The DOI returns 404 "
                   "from Crossref; no paper of that title appears in Crossref or in a "
                   "general search; and Hossein Rabbani has no Journal of Biophotonics "
                   "2021 paper matching it. The content the review describes -- a cascade "
                   "where a first ENet extracts the ILM-to-Bruch's-membrane region of "
                   "interest and a second segments fluid within it -- belongs to a "
                   "DIFFERENT work by DIFFERENT authors: Loizillon, S., Meurée, C., "
                   "Breuil, C., Faucon, T., & Lambert, A. (2021), 'Deep-learning based "
                   "retinal fluid segmentation in optical coherence tomography images "
                   "using a cascade of ENets', bioRxiv 10.1101/2021.09.24.461713 -- a "
                   "preprint, not a peer-reviewed article."),
        "action": ("REMOVE this reference. If the ENet-cascade content is wanted, cite "
                    "Loizillon et al. (2021) and label it a preprint; a narrative review "
                    "may cite a preprint, but it must say so. Otherwise replace with a "
                    "peer-reviewed multi-class fluid segmentation paper -- e.g. Rasti et "
                    "al. (2023), RetiFluidNet, IEEE TMI 42(5), 1413-1423, "
                    "10.1109/TMI.2022.3228285, which is genuinely by this group and "
                    "genuinely on this topic."),
    },
    {
        "key": "Cao2022",
        "as_cited": ("Cao, H., Wang, Y., Chen, J., Jiang, D., Zhang, X., Tian, Q., & "
                      "Wang, M. (2022). Swin-Unet: Unet-like Pure Transformer for Medical "
                      "Image Segmentation. In Computer Vision - ECCV 2022 Workshops "
                      "(pp. 205-218)."),
        "bib": "verified",
        "doi": "10.1007/978-3-031-25066-8_9",
        "authors_verified": ("Cao, H., Wang, Y., Chen, J., Jiang, D., Zhang, X., "
                              "Tian, Q., & Wang, M."),
        "venue_verified": ("Lecture Notes in Computer Science, Computer Vision - ECCV "
                            "2022 Workshops, pp. 205-218 (proceedings volume published 2023)"),
        "dataset_device": "Synapse multi-organ CT; ACDC cardiac MRI -- no OCT",
        "task": "segmentation",
        "architecture": "pure Swin Transformer U-shaped encoder-decoder with skip connections",
        "metrics": "Dice and Hausdorff distance on Synapse and ACDC",
        "claim": "verified",
        "review_says": ("a U-shaped encoder-decoder of Swin Transformer blocks; explicitly "
                         "noted as general medical-image segmentation on CT and MRI, not "
                         "an OCT study, cited as architectural background"),
        "notes": ("The reference list entry is correct, including the author order. The "
                   "BODY TEXT of section 2.3 still introduces it as 'Wang et al. (2022)', "
                   "and the summary table also lists 'Wang et al. (2022)' -- both "
                   "inconsistent with the corrected list entry, and both pointing the "
                   "reader at the wrong surname. The caveat that it is a CT/MRI paper is "
                   "present and correct. The proceedings volume carries a 2023 "
                   "publication date; citing it as 2022 after the workshop is conventional "
                   "and acceptable, but should be consistent."),
        "action": ("Change 'Wang et al. (2022)' to 'Cao et al. (2022)' in section 2.3 and "
                    "in the summary table."),
    },
    {
        "key": "Wang2023",
        "as_cited": ("Wang, H., et al. (2023). OCTFormer: An efficient hierarchical "
                      "transformer network specialized for retinal optical coherence "
                      "tomography image recognition. IEEE Transactions on "
                      "Instrumentation and Measurement, 72."),
        "bib": "corrected",
        "doi": "10.1109/TIM.2023.3329106",
        "authors_verified": ("Wang, H., Guo, X., Song, K., Sun, M., Shao, Y., Xue, S., "
                              "Zhang, H., & Zhang, T."),
        "venue_verified": ("IEEE Transactions on Instrumentation and Measurement, 72, "
                            "1-17 (article 5024617)"),
        "dataset_device": "the authors' own collected retinal OCT dataset, not a public benchmark",
        "task": "classification ('image recognition' per the title)",
        "architecture": "hierarchical transformer with OCT multi-head self-attention blocks",
        "metrics": "98.60% accuracy, stated to surpass the prior state of the art",
        "claim": "corrected",
        "review_says": ("OMHSA blocks embedding convolutional inductive bias into a "
                         "hierarchical transformer; 98.60% accuracy; model compression for "
                         "point-of-care deployment"),
        "notes": ("Verified at source 12 October 2026. The 98.60% figure and the OMHSA "
                   "hybrid CNN-Transformer design are confirmed. Two details sharpen the "
                   "review's description and are now reflected in it.\n\n"
                   "The \"model compression\" is specifically knowledge distillation for "
                   "deployment to mobile terminals, not compression in general. And the "
                   "98.60% is measured on the authors' own collected dataset rather than "
                   "a public benchmark, so it is not directly comparable with figures "
                   "quoted from OCT2017 elsewhere in this review."),
        "action": ("Done. Body text now says knowledge distillation for mobile "
                    "deployment, and names the dataset as the authors' own."),
    },
    {
        "key": "Yang2025",
        "as_cited": ("Yang, J., et al. (2025). HyReti-Net: Hybrid retinal diseases "
                      "classification and diagnosis network using optical coherence "
                      "tomography. Frontiers in Medicine, 12."),
        "bib": "verified",
        "doi": "10.3389/fmed.2025.1660920",
        "authors_verified": ("Yang, J., Hsu, C., Wang, J., Wu, B., Lu, Y., Ding, Y., "
                              "Zhao, Z., Tang, K., Lu, F., & Ma, L."),
        "venue_verified": "Frontiers in Medicine, 12, article 1660920",
        "dataset_device": ("OCT-2017 (48,574 images, 4 classes), OCT-2014 (3,231, 3 "
                            "classes), OCT-C8 (24,000, 8 classes)"),
        "task": "classification",
        "architecture": "dual branch ResNet-50 + Swin Transformer with feature fusion",
        "metrics": ("OCT-2017: 99.06% accuracy, F1 99.05. OCT-2014: 99.44%, F1 99.16. "
                       "OCT-C8: 98.76%, F1 98.33"),
        "claim": "verified",
        "review_says": ("dual-branch ResNet-50 + Swin Transformer linked by a feature-"
                         "fusion module capturing local structure and global context"),
        "notes": ("Verified at source 12 October 2026 (open access). The review's "
                   "description is confirmed exactly: a dual-branch design with a "
                   "ResNet-50 branch for local features and a Swin Transformer branch "
                   "for global context, linked by a Feature Fusion Module comprising a "
                   "Concatenation and Residual Block and an Improved Channel Attention "
                   "Block."),
        "action": "Done. Article number and DOI already added.",
    },
    {
        "key": "Yoo2021",
        "as_cited": ("Yoo, T. K., et al. (2021). Feasibility study to improve deep "
                      "learning in OCT diagnosis of rare retinal diseases with few-shot "
                      "classification. Medical & Biological Engineering & Computing, 59, "
                      "401-415."),
        "bib": "verified",
        "doi": "10.1007/s11517-021-02321-1",
        "authors_verified": "Yoo, T. K., Choi, J. Y., & Kim, H. K.",
        "venue_verified": "Medical & Biological Engineering & Computing, 59, 401-415",
        "dataset_device": "OCT2017 plus a small rare-disease set",
        "task": "classification",
        "architecture": "few-shot learning with GAN-based data augmentation",
        "metrics": "accuracy / AUC improvement over baseline with few exemplars",
        "claim": "verified",
        "review_says": ("few-shot learning with GAN-based synthetic augmentation "
                         "substantially improves accuracy for rare pathologies with "
                         "minimal labelled exemplars"),
        "notes": "Consistent with the published title and abstract.",
        "action": "none",
    },
    {
        "key": "Inferrera2023",
        "as_cited": ("Inferrera, L., et al. (2023). OCT-based deep-learning models for "
                      "the identification of retinal key signs. Scientific Reports, 13."),
        "bib": "verified",
        "doi": "10.1038/s41598-023-41362-4",
        "authors_verified": ("Inferrera, L., Borsatti, L., Miladinović, A., Marangoni, D., "
                              "Giglio, R., Accardo, A., & Tognetto, D."),
        "venue_verified": "Scientific Reports, 13",
        "dataset_device": "10,770 central-fovea OCT B-scans screened from 21,500",
        "task": "classification (binary, one model per sign)",
        "architecture": "nine binary VGG-16 classifiers",
        "metrics": "93-99% accuracy across the signs",
        "claim": "verified",
        "review_says": ("decomposed diagnosis into eight discrete abnormality signs using "
                         "binary VGG-16 classifiers"),
        "notes": ("Accurate. For completeness the paper reports nine models: one "
                   "healthy-versus-abnormal plus eight sign-specific. The review's 'eight "
                   "abnormality signs' is correct as written."),
        "action": ("Add a DOI. The Scientific Reports article number could not be "
                    "retrieved -- the publisher page is behind an authentication "
                    "redirect -- so it is not stated."),
    },
    {
        "key": "AlAmiry2024",
        "as_cited": ("Al-Amiry, S., et al. (2024). OCTm: Custom deep learning model for "
                      "diagnosing retinal diseases. In 2024 4th ICSINTESA."),
        "bib": "corrected",
        "doi": "10.1109/ICSINTESA62455.2024.10747941",
        "authors_verified": "Al-Amiry, S. H., & Al-Juboori, A. M. (two authors)",
        "venue_verified": ("2024 4th International Conference of Science and Information "
                            "Technology in Smart Administration (ICSINTESA), pp. 639-643"),
        "dataset_device": ("UCSD-v2 (CNV, DME, drusen) for the main result; a Duke "
                            "dataset used as a second, cross-dataset check"),
        "task": "classification",
        "architecture": "custom CNN with standard and depthwise-separable convolutions",
        "metrics": ("UCSD-v2: 99.79% accuracy, 100% specificity, 99.79% precision, "
                       "99.69% sensitivity. Duke: 99.69% accuracy, 100% specificity, "
                       "99.69% precision, 99.69% sensitivity"),
        "claim": "verified",
        "review_says": ("99.79% accuracy on UCSD-v2 and strong cross-dataset transfer on "
                         "the Duke benchmark"),
        "notes": ("Verified at source 12 October 2026. Both the 99.79% figure and the "
                   "cross-dataset transfer claim are supported: \"The Duke dataset was "
                   "also used to verify the generalizability of the model and achieved "
                   "an accuracy of 99.69%\". The transfer claim had been removed from "
                   "the review as unverifiable and is restored.\n\n"
                   "IMPORTANT CAVEAT, now stated in the review: the Duke set they use "
                   "is NOT Chiu et al. (2015), the set this thesis trains on. They run "
                   "three-class classification over CNV, DME and drusen; Chiu 2015 is "
                   "ten DME-only subjects with pixel masks and contains neither CNV nor "
                   "drusen. Duke has published several OCT datasets and a reader would "
                   "otherwise connect this figure to the wrong one."),
        "action": ("Done. Duke claim restored with the dataset distinction stated."),
    },
    {
        "key": "Shahzadi2024",
        "as_cited": ("Shahzadi, Z., et al. (2024). Multiclass classification of retinal "
                      "disorders using optical coherence tomography images. In 2024 HITE."),
        "bib": "corrected",
        "doi": "10.1109/HITE63532.2024.10777173",
        "authors_verified": "Shahzadi, Z., & Zubair, M. (two authors)",
        "venue_verified": ("2024 Horizons of Information Technology and Engineering "
                            "(HITE), pp. 1-6"),
        "dataset_device": ("84,495 OCT images in four classes (CNV, DME, drusen, "
                            "normal), sourced from Kaggle"),
        "task": "classification",
        "architecture": "custom 'OCTNet' vs modified VGG-19, InceptionV3, ResNet101",
        "metrics": "OCTNet 99% accuracy; modified VGG-19 97%; precision, recall and F1 matching",
        "claim": "verified",
        "review_says": ("domain-specific preprocessing -- Gaussian median wavelet "
                         "filtering and adaptive histogram equalisation -- substantially "
                         "influences downstream classification capacity"),
        "notes": ("Verified at source 12 October 2026. OCTNet against modified VGG-19, "
                   "Inception V3 and ResNet101 is confirmed, as is the Gaussian median "
                   "wavelet preprocessing with contrast stretching, histogram "
                   "equalisation and adaptive histogram equalisation. The review's "
                   "claim that preprocessing substantially influences classification is "
                   "supported directly: every model performed better on preprocessed "
                   "than on original data. The OctNET naming collision with Sunija et "
                   "al. (2021) stands and is worth disambiguating if the name is kept."),
        "action": ("Bibliographic fields already corrected. Optionally disambiguate "
                    "the OCTNet name from Sunija et al. (2021)."),
    },
    {
        "key": "Memis2025",
        "as_cited": ("Memiş, H., et al. (2025). Development of a new computational system "
                      "supported by artificial intelligence for detection of real-time "
                      "retinal diseases. Balkan Journal of Electrical and Computer "
                      "Engineering."),
        "bib": "corrected",
        "doi": "10.17694/bajece.1715185",
        "authors_verified": "Memiş, H., & Acar, E. (two authors)",
        "venue_verified": ("Balkan Journal of Electrical and Computer Engineering, 13, "
                            "346-354"),
        "dataset_device": "OCT images across CNV, DME and drusen classes",
        "task": "classification",
        "architecture": "DenseNet-201",
        "metrics": "94.42% accuracy, F1 0.9442, AUC 1.00",
        "claim": "verified",
        "review_says": ("decision-support platform around DenseNet-201 with hash-based "
                         "data integrity checks, automatic image validation and a Gradio "
                         "interface"),
        "notes": ("Verified at source 12 October 2026 (open access). Every element of "
                   "the review's description is confirmed: DenseNet-201, a hash-based "
                   "data integrity mechanism, automatic image validation, and a Gradio "
                   "interface for clinical deployment. It outperformed GoogleNet, "
                   "ResNet50 and EfficientNetB0.\n\n"
                   "Noted but not relied on: the paper reports AUC 1.00 alongside 94.42% "
                   "accuracy. A perfect AUC implies a threshold separating the classes "
                   "completely, which is hard to reconcile with that accuracy. This "
                   "review does not quote the AUC."),
        "action": ("Done. Cite the accuracy rather than the AUC."),
    },
    {
        "key": "Muchuchuti2026",
        "as_cited": ("Muchuchuti, S., et al. (2026). Hybrid few-shot learning with "
                      "attention for multi-disease and out-of-distribution detection in "
                      "retinal imaging. IEEE Access."),
        "bib": "corrected",
        "doi": "10.1109/ACCESS.2026.3680450",
        "authors_verified": "Muchuchuti, S., & Viriri, S. (two authors)",
        "venue_verified": "IEEE Access, 14, 58210-58233",
        "dataset_device": "retinal imaging, few-shot and out-of-distribution evaluation",
        "task": "classification and out-of-distribution detection",
        "architecture": "sparse cross-attention + prototype-based metric learning",
        "metrics": ("sparse attention cuts computation by 26.8%, from 4.1 to 3.0 "
                       "GFLOPs, at competitive classification performance"),
        "claim": "verified",
        "review_says": ("hybrid few-shot framework integrating sparse cross-attention with "
                         "prototype-based metric learning for multi-disease and "
                         "out-of-distribution detection under severe label scarcity"),
        "notes": ("Verified at source 12 October 2026 (IEEE Access, CC-BY). The "
                   "architecture is confirmed in full: a ResNet-50 backbone with sparse "
                   "cross-attention, lightweight multi-attention, a prototype-based "
                   "metric head for few-shot classification and a cosine-similarity OOD "
                   "module.\n\n"
                   "Of direct relevance to this thesis: the 26.8% GFLOPs reduction is "
                   "the ONLY quantified accuracy-versus-resource trade-off anywhere in "
                   "this reference list. It is the nearest published work to what Phase "
                   "1 measures, although it is a FLOP count for a classifier rather than "
                   "a memory measurement for a segmentation model."),
        "action": ("Bibliographic fields already corrected. Consider citing the 26.8% "
                    "GFLOPs figure in the gap analysis as the nearest prior work on the "
                    "resource axis -- the author's call, as the gap analysis is theirs."),
    },
    {
        "key": "Isensee2021",
        "as_cited": ("Isensee, F., Jaeger, P. F., Kohl, S. A. A., Petersen, J., & "
                      "Maier-Hein, K. H. (2021). nnU-Net: a self-configuring method for "
                      "deep learning-based biomedical image segmentation. Nature Methods, "
                      "18(2), 203-211."),
        "bib": "verified",
        "doi": "10.1038/s41592-020-01008-z",
        "authors_verified": ("Isensee, F., Jaeger, P. F., Kohl, S. A. A., Petersen, J., "
                              "& Maier-Hein, K. H."),
        "venue_verified": "Nature Methods, 18(2), 203-211",
        "dataset_device": "23 public biomedical segmentation datasets across 11 challenges",
        "task": "segmentation (self-configuring pipeline)",
        "architecture": "2D / 3D full-resolution / 3D cascade U-Net, selected by heuristic",
        "metrics": "challenge-leading Dice across 23 datasets",
        "claim": "verified",
        "review_says": ("takes a GPU memory budget as an explicit input and derives patch "
                         "size, batch size and network topology from it, selecting among "
                         "2D, 3D full-resolution and 3D cascade configurations"),
        "notes": ("Correct, and load-bearing: this is the paper that occupies the gap the "
                   "review originally claimed as novel, which is why the gap was reframed "
                   "as a measurement gap. IT IS CITED IN-TEXT BUT APPEARS IN THE BODY "
                   "RATHER THAN IN SECTION 5, so a reader scanning the reference list will "
                   "not find it."),
        "action": "Move into the reference list in section 5.",
    },
    {
        "key": "Cardoso2022",
        "as_cited": ("Cardoso, M. J., Li, W., Brown, R., Ma, N., Kerfoot, E., Wang, Y., "
                      "et al. (2022). MONAI: An open-source framework for deep learning "
                      "in healthcare. arXiv:2211.02701."),
        "bib": "verified",
        "doi": "arXiv:2211.02701 (submitted 4 November 2022)",
        "authors_verified": "Cardoso, M. J., Li, W., Brown, R., Ma, N., Kerfoot, E., et al.",
        "venue_verified": "arXiv preprint 2211.02701",
        "dataset_device": "n/a -- a software framework",
        "task": "n/a",
        "architecture": "n/a",
        "metrics": "n/a",
        "claim": "verified",
        "review_says": "provides comparable configurable pipelines",
        "notes": ("Correct. It is a preprint and should be labelled as such. SAME PROBLEM "
                   "AS nnU-Net: cited in the body, absent from section 5."),
        "action": "Move into the reference list and mark as a preprint.",
    },
    {
        "key": "Rasti2018",
        "as_cited": "NOT CITED -- missing entirely",
        "bib": "verified",
        "doi": "10.1109/TMI.2017.2780115",
        "authors_verified": ("Rasti, R., Rabbani, H., Mehridehnavi, A., & Hajizadeh, F."),
        "venue_verified": ("Macular OCT Classification Using a Multi-Scale Convolutional "
                            "Neural Network Ensemble. IEEE Transactions on Medical "
                            "Imaging, 37(4), 1024-1034"),
        "dataset_device": ("Noor Eye Hospital, Tehran; Heidelberg SD-OCT; 148 subjects "
                            "(50 normal, 48 dry AMD, 50 DME)"),
        "task": "classification (normal / dry AMD / DME)",
        "architecture": "multi-scale convolutional mixture-of-experts ensemble",
        "metrics": "98.86% precision, AUC 0.9985",
        "claim": "n/a",
        "review_says": "nothing -- the reference is absent",
        "notes": ("This is the source publication for the Noor cohort that H5 is validated "
                   "on, and the distribution explicitly requires it as the citation. A "
                   "thesis cannot use a dataset without citing its source. It is also the "
                   "only published account of the cohort's acquisition protocol, which "
                   "Gate 2 depends on -- see scripts/audit_noor.py, where the published "
                   "protocol is compared against the files actually held."),
        "action": "ADD to the reference list and cite wherever the Noor cohort is described.",
    },
    {
        "key": "Huang1991",
        "as_cited": "Huang, D., Swanson, E. A., Lin, C. P., Schuman, J. S., Stinson, W. G., Chang, W., Hee, M. R., Flotte, T., Gregory, K., Puliafito, C. A., & Fujimoto, J. G. (1991). Optical Coherence Tomography. Science, 254(5035), 1178-1181. https://doi.org/10.1126/science.1957169",
        "bib": "verified",
        "doi": "10.1126/science.1957169",
        "authors_verified": "Huang, D., Swanson, E. A., Lin, C. P., Schuman, J. S., Stinson, W. G., Chang, W., Hee, M. R., Flotte, T., Gregory, K., Puliafito, C. A., Fujimoto, J. G.",
        "venue_verified": "Science, 254(5035), 1178-1181",
        "dataset_device": "n/a -- background reference",
        "task": "segmentation (none -- imaging modality origin)",
        "architecture": "OCT invention",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "The paper that introduced optical coherence tomography. Cited in Chapter II for the modality's origin and its interferometric principle, not for any segmentation claim. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Fercher2003",
        "as_cited": "Fercher, A. F., Drexler, W., Hitzenberger, C. K., & Lasser, T. (2003). Optical coherence tomography - principles and applications. Reports on Progress in Physics, 66(2), 239-303. https://doi.org/10.1088/0034-4885/66/2/204",
        "bib": "verified",
        "doi": "10.1088/0034-4885/66/2/204",
        "authors_verified": "Fercher, A. F., Drexler, W., Hitzenberger, C. K., Lasser, T.",
        "venue_verified": "Reports on Progress in Physics, 66(2), 239-303",
        "dataset_device": "n/a -- background reference",
        "task": "none -- physics review",
        "architecture": "OCT physics review",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Cited for how an A-scan is formed, axial against lateral resolution, and why axial resolution is set by source bandwidth rather than by numerical aperture. Supports the thesis's statement that a B-scan's two axes are not physically equivalent, which is the reason a square resize to 256x256 is recorded as a validity threat. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Wojtkowski2002",
        "as_cited": "Wojtkowski, M., Leitgeb, R., Kowalczyk, A., Bajraszewski, T., & Fercher, A. F. (2002). In vivo human retinal imaging by Fourier domain optical coherence tomography. Journal of Biomedical Optics, 7(03), 457-463. https://doi.org/10.1117/1.1482379",
        "bib": "verified",
        "doi": "10.1117/1.1482379",
        "authors_verified": "Wojtkowski, M., Leitgeb, R., Kowalczyk, A., Bajraszewski, T., Fercher, A. F.",
        "venue_verified": "Journal of Biomedical Optics, 7(03), 457-463",
        "dataset_device": "n/a -- background reference",
        "task": "none -- acquisition method",
        "architecture": "Fourier-domain OCT",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Cited for the Fourier/spectral-domain acquisition that makes clinical volume scanning practical, and so for why the Duke and Noor cohorts exist as dense B-scan stacks at all. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Schmitt1999",
        "as_cited": "Schmitt, J. M., Xiang, S. H., & Yung, K. M. (1999). Speckle in optical coherence tomography. Journal of Biomedical Optics, 4(01), 95-105. https://doi.org/10.1117/1.429925",
        "bib": "verified",
        "doi": "10.1117/1.429925",
        "authors_verified": "Schmitt, J. M., Xiang, S. H., Yung, K. M.",
        "venue_verified": "Journal of Biomedical Optics, 4(01), 95-105",
        "dataset_device": "n/a -- background reference",
        "task": "none -- noise characterisation",
        "architecture": "OCT speckle",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Cited for speckle as a signal-dependent, multiplicative artefact rather than additive noise. Relevant because the no-augmentation policy forbids synthetic noise, and because speckle is part of why fluid boundaries are ambiguous enough to give an inter-grader Dice of 0.4939. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Staurenghi2014",
        "as_cited": "Staurenghi, G., Sadda, S., Chakravarthy, U., & Spaide, R. F. (2014). Proposed Lexicon for Anatomic Landmarks in Normal Posterior Segment Spectral-Domain Optical Coherence Tomography. Ophthalmology, 121(8), 1572-1578. https://doi.org/10.1016/j.ophtha.2014.02.023",
        "bib": "verified",
        "doi": "10.1016/j.ophtha.2014.02.023",
        "authors_verified": "Staurenghi, G., Sadda, S., Chakravarthy, U., Spaide, R. F.",
        "venue_verified": "Ophthalmology, 121(8), 1572-1578",
        "dataset_device": "n/a -- background reference",
        "task": "none -- nomenclature",
        "architecture": "IN-OCT consensus lexicon",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "The international consensus lexicon for posterior-segment OCT landmarks. Cited for the layer and zone names used throughout, and for the distinction between a layer and a zone. The authoritative source for naming IRF, SRF and PED consistently. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Yau2012",
        "as_cited": "Yau, J. W., Rogers, S. L., Kawasaki, R., Lamoureux, E. L., Kowalski, J. W., Bek, T., Chen, S. J., Dekker, J. M., Fletcher, A., Grauslund, J., Haffner, S., Hamman, R. F., Ikram, M. K., Kayama, T., Klein, B. E., Klein, R., Krishnaiah, S., Mayurasakorn, K., O\u2019Hare, J. P., ... Wong, T. Y. (2012). Global Prevalence and Major Risk Factors of Diabetic Retinopathy. Diabetes Care, 35(3), 556-564. https://doi.org/10.2337/dc11-1909",
        "bib": "verified",
        "doi": "10.2337/dc11-1909",
        "authors_verified": "Yau, J. W., Rogers, S. L., Kawasaki, R., Lamoureux, E. L., Kowalski, J. W., Bek, T., Chen, S., Dekker, J. M., Fletcher, A., Grauslund, J., Haffner, S., Hamman, R. F., Ikram, M. K., Kayama, T., Klein, B. E., Klein, R., Krishnaiah, S., Mayurasakorn, K., O\u2019Hare, J. P., Orchard, T. J., Porta, M., Rema, M., Roy, M. S., Sharma, T., Shaw, J., Taylor, H., Tielsch, J. M., Varma, R., Wang, J. J., Wang, N., West, S., Xu, L., Yasuda, M., Zhang, X., Mitchell, P., Wong, T. Y., ?, ",
        "venue_verified": "Diabetes Care, 35(3), 556-564",
        "dataset_device": "n/a -- background reference",
        "task": "none -- epidemiology",
        "architecture": "DME global prevalence",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Pooled analysis of 35 population-based studies, 22,896 individuals with diabetes. Cited for DME prevalence of 6.81% and the extrapolation to roughly 21 million people with DME worldwide -- the burden figure that motivates automated quantification. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Teo2021",
        "as_cited": "Teo, Z. L., Tham, Y. C., Yu, M., Chee, M. L., Rim, T. H., Cheung, N., Bikbov, M. M., Wang, Y. X., Tang, Y., Lu, Y., Wong, I. Y., Ting, D. S. W., Tan, G. S. W., Jonas, J. B., Sabanayagam, C., Wong, T. Y., & Cheng, C. Y. (2021). Global Prevalence of Diabetic Retinopathy and Projection of Burden through 2045. Ophthalmology, 128(11), 1580-1591. https://doi.org/10.1016/j.ophtha.2021.04.027",
        "bib": "verified",
        "doi": "10.1016/j.ophtha.2021.04.027",
        "authors_verified": "Teo, Z. L., Tham, Y., Yu, M., Chee, M. L., Rim, T. H., Cheung, N., Bikbov, M. M., Wang, Y. X., Tang, Y., Lu, Y., Wong, I. Y., Ting, D. S. W., Tan, G. S. W., Jonas, J. B., Sabanayagam, C., Wong, T. Y., Cheng, C.",
        "venue_verified": "Ophthalmology, 128(11), 1580-1591",
        "dataset_device": "n/a -- background reference",
        "task": "none -- epidemiology",
        "architecture": "DR burden projection",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Cited for the projection of diabetic retinopathy burden through 2045, establishing that the workload this thesis addresses grows rather than shrinks. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Das2015",
        "as_cited": "Das, A., McGuire, P. G., & Rangasamy, S. (2015). Diabetic Macular Edema: Pathophysiology and Novel Therapeutic Targets. Ophthalmology, 122(7), 1375-1394. https://doi.org/10.1016/j.ophtha.2015.03.024",
        "bib": "verified",
        "doi": "10.1016/j.ophtha.2015.03.024",
        "authors_verified": "Das, A., McGuire, P. G., Rangasamy, S.",
        "venue_verified": "Ophthalmology, 122(7), 1375-1394",
        "dataset_device": "n/a -- background reference",
        "task": "none -- clinical background",
        "architecture": "DME pathophysiology",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Cited for the pathophysiology of diabetic macular oedema: blood-retinal barrier breakdown, VEGF-mediated permeability, and why fluid accumulates in the intraretinal compartment specifically. Supports the thesis's focus on IRF. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "ETDRS1985",
        "as_cited": "Early Treatment Diabetic Retinopathy Study Research Group. (1985). Photocoagulation for diabetic macular edema: Early Treatment Diabetic Retinopathy Study report number 1. Archives of Ophthalmology, 103(12), 1796-1806. https://doi.org/10.1001/archopht.1985.01050120030015",
        "bib": "verified",
        "doi": "10.1001/archopht.1985.01050120030015",
        "authors_verified": "Early Treatment Diabetic Retinopathy Study Research Group (group authorship). Neither Crossref nor Europe PMC deposits an author list; the group is taken from the article's own series title, 'Early Treatment Diabetic Retinopathy Study report number 1'",
        "venue_verified": "Archives of Ophthalmology, 103(12), 1796-1806",
        "dataset_device": "n/a -- background reference",
        "task": "none -- clinical standard",
        "architecture": "ETDRS clinically significant macular oedema",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Early Treatment Diabetic Retinopathy Study report 1. Cited for the definition of clinically significant macular oedema, the thickness-based standard that OCT quantification succeeded. Group authorship; Crossref deposits no author list, so the group is cited as the author in APA form. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Wells2015",
        "as_cited": "Diabetic Retinopathy Clinical Research Network, Wells, J. A., Glassman, A. R., Ayala, A. R., Jampol, L. M., Aiello, L. P., Antoszyk, A. N., Arnold-Bush, B., Baker, C. W., Bressler, N. M., Browning, D. J., Elman, M. J., Ferris, F. L., Friedman, S. M., Melia, M., Pieramici, D. J., Sun, J. K., & Beck, R. W. (2015). Aflibercept, bevacizumab, or ranibizumab for diabetic macular edema. New England Journal of Medicine, 372(13), 1193-1203. https://doi.org/10.1056/NEJMoa1414264",
        "bib": "verified",
        "doi": "10.1056/nejmoa1414264",
        "authors_verified": "Diabetic Retinopathy Clinical Research Network (collective) with 17 named authors, Wells J. A. through Beck R. W.; taken from Europe PMC because Crossref deposits no author list for this NEJM record",
        "venue_verified": "New England Journal of Medicine, 372(13), 1193-1203",
        "dataset_device": "n/a -- background reference",
        "task": "none -- clinical management",
        "architecture": "anti-VEGF comparative trial",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "DRCR.net Protocol T. Cited for anti-VEGF being the standard of care in centre-involving DME, and for treatment response being judged on OCT-measured fluid alongside visual acuity. Crossref deposits no author list for this record, so the author list is taken from the journal's own page and recorded here as such. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Bressler2016",
        "as_cited": "Bressler, S. B., Ayala, A. R., Bressler, N. M., Melia, M., Qin, H., Ferris, F. L., Flaxel, C. J., Friedman, S. M., Glassman, A. R., Jampol, L. M., & Rauser, M. E. (2016). Persistent Macular Thickening After Ranibizumab Treatment for Diabetic Macular Edema With Vision Impairment. JAMA Ophthalmology, 134(3), 278. https://doi.org/10.1001/jamaophthalmol.2015.5346",
        "bib": "verified",
        "doi": "10.1001/jamaophthalmol.2015.5346",
        "authors_verified": "Bressler, S. B., Ayala, A. R., Bressler, N. M., Melia, M., Qin, H., Ferris, F. L., Flaxel, C. J., Friedman, S. M., Glassman, A. R., Jampol, L. M., Rauser, M. E., ?, ",
        "venue_verified": "JAMA Ophthalmology, 134(3), 278",
        "dataset_device": "n/a -- background reference",
        "task": "none -- clinical management",
        "architecture": "persistent oedema under treatment",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Cited for persistent macular thickening during anti-VEGF therapy, which is the clinical situation in which longitudinal fluid quantification -- the thesis's stated motivation -- changes management. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Ronneberger2015",
        "as_cited": "Ronneberger, O., Fischer, P., & Brox, T. (2015). U-Net: Convolutional Networks for Biomedical Image Segmentation. Lecture Notes in Computer Science, 234-241. https://doi.org/10.1007/978-3-319-24574-4_28",
        "bib": "verified",
        "doi": "10.1007/978-3-319-24574-4_28",
        "authors_verified": "Ronneberger, O., Fischer, P., Brox, T.",
        "venue_verified": "Lecture Notes in Computer Science, 234-241",
        "dataset_device": "n/a -- background reference",
        "task": "segmentation (encoder-decoder with skip connections)",
        "architecture": "U-Net",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "The architecture both arms are built on. Cited for the encoder-decoder design with skip connections and for its claim of working from few annotated images, which is the condition this project is in with 110 annotated B-scans. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "He2016",
        "as_cited": "He, K., Zhang, X., Ren, S., & Sun, J. (2016). Deep Residual Learning for Image Recognition. 2016 IEEE Conference on Computer Vision and Pattern Recognition (CVPR), 770-778. https://doi.org/10.1109/cvpr.2016.90",
        "bib": "verified",
        "doi": "10.1109/cvpr.2016.90",
        "authors_verified": "He, K., Zhang, X., Ren, S., Sun, J.",
        "venue_verified": "2016 IEEE Conference on Computer Vision and Pattern Recognition (CVPR), 770-778",
        "dataset_device": "n/a -- background reference",
        "task": "classification (residual learning)",
        "architecture": "ResNet",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "The encoder family used in all three arms. Cited for residual learning and for the depth difference between ResNet-18 and ResNet-50 that Arm C tests as the alternative memory spend. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Dice1945",
        "as_cited": "Dice, L. R. (1945). Measures of the Amount of Ecologic Association Between Species. Ecology, 26(3), 297-302. https://doi.org/10.2307/1932409",
        "bib": "verified",
        "doi": "10.2307/1932409",
        "authors_verified": "Dice, L. R.",
        "venue_verified": "Ecology, 26(3), 297-302",
        "dataset_device": "n/a -- background reference",
        "task": "none -- metric origin",
        "architecture": "the Dice coefficient",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "The original definition of the coincidence index now used as the Dice coefficient. Cited once, for the metric's provenance, since the thesis's primary endpoint is a Dice. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Taha2015",
        "as_cited": "Taha, A. A., & Hanbury, A. (2015). Metrics for evaluating 3D medical image segmentation: analysis, selection, and tool. BMC Medical Imaging, 15(1). https://doi.org/10.1186/s12880-015-0068-x",
        "bib": "verified",
        "doi": "10.1186/s12880-015-0068-x",
        "authors_verified": "Taha, A. A., Hanbury, A.",
        "venue_verified": "BMC Medical Imaging, 15(1)",
        "dataset_device": "n/a -- background reference",
        "task": "none -- evaluation methodology",
        "architecture": "segmentation metric selection",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Reviews 20 segmentation metrics and the properties that should drive the choice between them. Cited to justify reporting a pooled volumetric Dice rather than a mean of per-slice Dice, and for the general point that metric choice is a methodological decision rather than a default. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Kapoor2023",
        "as_cited": "Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. Patterns, 4(9), 100804. https://doi.org/10.1016/j.patter.2023.100804",
        "bib": "verified",
        "doi": "10.1016/j.patter.2023.100804",
        "authors_verified": "Kapoor, S., Narayanan, A.",
        "venue_verified": "Patterns, 4(9), 100804",
        "dataset_device": "n/a -- background reference",
        "task": "none -- methodology",
        "architecture": "leakage and reproducibility",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Surveys leakage across 17 fields and 294 papers and gives a taxonomy of eight leakage types. The literature H4 belongs to: it places this thesis's slice-leakage experiment, and the checkpoint-selection leak found during Gate 4, inside a documented pattern rather than treating them as local accidents. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Gundersen2018",
        "as_cited": "Gundersen, O. E., & Kjensmo, S. (2018). State of the Art: Reproducibility in Artificial Intelligence. Proceedings of the AAAI Conference on Artificial Intelligence, 32(1). https://doi.org/10.1609/aaai.v32i1.11503",
        "bib": "verified",
        "doi": "10.1609/aaai.v32i1.11503",
        "authors_verified": "Gundersen, O. E., Kjensmo, S.",
        "venue_verified": "Proceedings of the AAAI Conference on Artificial Intelligence, 32(1)",
        "dataset_device": "n/a -- background reference",
        "task": "none -- methodology",
        "architecture": "reproducibility in AI",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 15 October 2026 to supply the clinical, physical and methodological background the review lacked.",
        "notes": "Cited for the state of reproducibility reporting in AI research, supporting the thesis's decision to publish a frozen protocol, an amendment log and an environment lock rather than a method description alone. Bibliographic record verified against Crossref by exact DOI.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Paszke2019",
        "as_cited": "Paszke, A., Gross, S., Massa, F., Lerer, A., Bradbury, J., Chanan, G., Killeen, T., Lin, Z., Gimelshein, N., Antiga, L., Desmaison, A., Kopf, A., Yang, E., DeVito, Z., Raison, M., Tejani, A., Chilamkurthy, S., Steiner, B., Fang, L., Bai, J., & Chintala, S. (2019). PyTorch: An imperative style, high-performance deep learning library. Advances in Neural Information Processing Systems, 32. https://doi.org/10.48550/arXiv.1912.01703",
        "bib": "verified",
        "doi": "10.48550/arXiv.1912.01703",
        "authors_verified": "21 authors, Paszke A. through Chintala S.; full list read from the NeurIPS 2019 proceedings page, and the DOI record confirmed at DataCite because arXiv DOIs are not registered with Crossref",
        "venue_verified": "Advances in Neural Information Processing Systems 32 (NeurIPS 2019)",
        "dataset_device": "n/a -- software reference",
        "task": "n/a -- software",
        "architecture": "the training framework",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 17 October 2026 so the application's stack is cited rather than merely named.",
        "notes": "Version 2.13.0+cpu, as pinned in requirements-freeze.txt and recorded in every results row. Cited in Chapter III for the framework, and relevant to H2 because peak resident memory is measured on its allocator's behaviour -- the instrument repeat found an identical fit reporting 1585.9 and 1729.9 MB.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Harris2020",
        "as_cited": "Harris, C. R., Millman, K. J., van der Walt, S. J., Gommers, R., Virtanen, P., Cournapeau, D., Wieser, E., Taylor, J., Berg, S., Smith, N. J., Kern, R., Picus, M., Hoyer, S., van Kerkwijk, M. H., Brett, M., Haldane, A., del Rio, J. F., Wiebe, M., Peterson, P., ... Oliphant, T. E. (2020). Array programming with NumPy. Nature, 585(7825), 357-362. https://doi.org/10.1038/s41586-020-2649-2",
        "bib": "verified",
        "doi": "10.1038/s41586-020-2649-2",
        "authors_verified": "26 authors, Harris C. R. through Oliphant T. E.",
        "venue_verified": "Nature, 585(7825), 357-362",
        "dataset_device": "n/a -- software reference",
        "task": "n/a -- software",
        "architecture": "array computation",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 17 October 2026 so the application's stack is cited rather than merely named.",
        "notes": "Version 2.5.1. Cited in Chapter III. The pooled Dice endpoint is accumulated with it, and the mask arrays saved per fit are its .npz format.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Virtanen2020",
        "as_cited": "Virtanen, P., Gommers, R., Oliphant, T. E., Haberland, M., Reddy, T., Cournapeau, D., Burovski, E., Peterson, P., Weckesser, W., Bright, J., van der Walt, S. J., Brett, M., Wilson, J., Millman, K. J., Mayorov, N., Nelson, A. R. J., Jones, E., Kern, R., Larson, E., ... Vazquez-Baeza, Y. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. Nature Methods, 17(3), 261-272. https://doi.org/10.1038/s41592-019-0686-2",
        "bib": "verified",
        "doi": "10.1038/s41592-019-0686-2",
        "authors_verified": "112 authors, Virtanen P. through Vazquez-Baeza Y.",
        "venue_verified": "Nature Methods, 17(3), 261-272",
        "dataset_device": "n/a -- software reference",
        "task": "n/a -- software",
        "architecture": "scientific computing",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 17 October 2026 so the application's stack is cited rather than merely named.",
        "notes": "Version 1.18.1. Cited for the BCa interval's normal quantiles in scripts/analysis_arms.py. The percentile interval, which the protocol makes primary, needs nothing from it.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "FastAPI2018",
        "as_cited": "Ramirez, S. (2018). FastAPI (Version 0.141.1) [Computer software]. https://fastapi.tiangolo.com",
        "bib": "verified",
        "doi": "n/a -- software, no DOI assigned",
        "authors_verified": "Sebastian Ramirez, sole author of record for the project",
        "venue_verified": "Computer software; version 0.141.1 from requirements-freeze.txt",
        "dataset_device": "n/a -- software reference",
        "task": "n/a -- software",
        "architecture": "the application's HTTP layer",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 17 October 2026 so the application's stack is cited rather than merely named.",
        "notes": "Cited in Chapter III for the API layer. Its dependency injection is what carries the governance: require_role(ROLE_ADMIN) on POST /train and on POST /api/gpu-info/override is where the admin restriction is actually enforced, rather than in the templates that hide the controls.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Jinja2",
        "as_cited": "Ronacher, A. (2008). Jinja (Version 3.1.6) [Computer software]. Pallets. https://palletsprojects.com/p/jinja/",
        "bib": "verified",
        "doi": "n/a -- software, no DOI assigned",
        "authors_verified": "Armin Ronacher, original author; maintained by the Pallets project",
        "venue_verified": "Computer software; version 3.1.6 from requirements-freeze.txt",
        "dataset_device": "n/a -- software reference",
        "task": "n/a -- software",
        "architecture": "server-side HTML templating",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 17 October 2026 so the application's stack is cited rather than merely named.",
        "notes": "Cited in Chapter III for the server-rendered views. The role-conditional blocks that hide the training cards from a clinician are its conditionals, which is why the thesis has to state that the hiding is presentation and the enforcement is in the route.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Bootstrap5",
        "as_cited": "Bootstrap team. (2011). Bootstrap (Version 5.3.3) [Computer software]. https://getbootstrap.com",
        "bib": "verified",
        "doi": "n/a -- software, no DOI assigned",
        "authors_verified": "Project-level authorship; no individual author is claimed by the project. Version read from the CDN URL in templates/base.html",
        "venue_verified": "Computer software; version 5.3.3, with Bootstrap Icons 1.11.3",
        "dataset_device": "n/a -- software reference",
        "task": "n/a -- software",
        "architecture": "the CSS framework and grid",
        "metrics": "n/a",
        "claim": "pending",
        "review_says": "Not yet cited; added 17 October 2026 so the application's stack is cited rather than merely named.",
        "notes": "Cited in Chapter III for the interface's layout and components. Relevant beyond decoration: the overlay viewer's readability problem was a CSS max-height in the project's own stylesheet overriding the framework's img-fluid, and the print stylesheet added for the clinical report is written against its classes.",
        "action": "verify the content claim when the sentence citing it is written",
    },
    {
        "key": "Rasti2023",
        "as_cited": "Rasti, R., Biglari, A., Rezapourian, M., Yang, Z., & Farsiu, S. (2023). RetiFluidNet: A self-adaptive and multi-attention deep convolutional network for retinal OCT fluid segmentation. IEEE Transactions on Medical Imaging, 42(5), 1413-1423. https://doi.org/10.1109/TMI.2022.3228285",
        "bib": "verified",
        "doi": "10.1109/tmi.2022.3228285",
        "authors_verified": "Rasti, R., Biglari, A., Rezapourian, M., Yang, Z., Farsiu, S.",
        "venue_verified": "IEEE Transactions on Medical Imaging, 42(5), 1413-1423",
        "dataset_device": "public retinal OCT fluid benchmarks including RETOUCH",
        "task": "segmentation of retinal fluid compartments",
        "architecture": "self-adaptive, multi-attention deep convolutional network",
        "metrics": "Dice and related segmentation measures on public benchmarks",
        "claim": "pending",
        "review_says": "cited in section 2-4-3 as an architecture designed specifically for retinal fluid and evaluated against the RETOUCH benchmark",
        "notes": "Added 17 October 2026, after an audit found Chapter II citing it while the ledger held no entry for it -- the same defect the ledger exists to catch, found in this study's own writing. It is NOT the replacement for Rabbani2021 in the sense of covering that entry's ENet-cascade content; it is a separate, real paper cited for a separate claim. Bibliographic record verified against Crossref by exact DOI, which also disambiguates it from Rasti2018, the Noor cohort's own classification paper, with which it shares a first author.",
        "action": "verify the content claim against the sentence in 2-4-3 when the chapter is finalised; the claim that it evaluates on RETOUCH needs the paper's own evaluation section read, not its title",
    },
    # ------------------------------------------------------------------
    # Added 17 October 2026 from the recorded database search, Q2 and Q3 of
    # audit/search_record.json, both of whose result sets were screened in
    # full. These are the papers the search surfaced that the review was not
    # citing. One of them -- Tsuboi2023 -- narrows a gap claim the review was
    # making, and is recorded here for that reason rather than in spite of it.
    # ------------------------------------------------------------------
    {
        "key": "Tsuboi2023",
        "as_cited": "Tsuboi, K., You, Q. S., Guo, Y., Wang, J., Flaxel, C. J., Bailey, S. T., Huang, D., Jia, Y., & Hwang, T. S. (2023). Automated macular fluid volume as a treatment indicator for diabetic macular edema. Journal of VitreoRetinal Diseases, 7(3), 226-231. https://doi.org/10.1177/24741264231164846",
        "bib": "verified",
        "doi": "10.1177/24741264231164846",
        "authors_verified": "Tsuboi, K., You, Q. S., Guo, Y., Wang, J., Flaxel, C. J., Bailey, S. T., Huang, D., Jia, Y., Hwang, T. S.",
        "venue_verified": "Journal of VitreoRetinal Diseases, 7(3), 226-231",
        "dataset_device": "139 eyes with DME, retrospective cross-sectional; OCT angiography system, volumetric scans",
        "task": "segmentation of fluid cysts, then a thresholded volume as a treatment indicator",
        "architecture": "custom deep-learning segmentation algorithm plus a threshold on the derived macular fluid volume",
        "metrics": "AUROC 0.81 (95% CI 0.73-0.90) for macular fluid volume predicting a treatment decision, against 0.67 (0.56-0.78) for central subfield thickness, p = .0048. At the Youden-optimal cut of 0.031 mm3 (95% CI 0.010-0.070): sensitivity 0.77 (0.61-0.92), specificity 0.81 (0.63-0.92), Youden J 0.58 (95% CI 0.21-0.84). Table 2 footnote: threshold, sensitivity and specificity were all computed at the optimal threshold based on the Youden J statistic.",
        "claim": "verified",
        "review_says": "cited in 2-5 as the closest published precedent for deriving a volume-level clinical finding from automated fluid segmentation by a calibrated threshold, and as the comparator that demonstrates the gap H5 addresses: it publishes the curve, the rule and the operating point, but reports its sensitivity and specificity at a cut chosen on the same eyes",
        "notes": "THIS ENTRY NARROWS A GAP CLAIM. The review previously asserted that the reviewed literature does not publish the calibration from a measured fluid quantity to a clinical decision. Tsuboi et al. publish exactly that: an automatically segmented fluid volume, thresholded at 0.031 mm3, with AUROC, sensitivity and specificity against a treatment decision made independently by retina specialists who did not see the measurement. The gap claim as written was not defensible and has been narrowed rather than defended. Three differences survive and are substantive: the endpoint is treatment-required DME among eyes that already have DME, not the presence of disease against controls; the statistic is a volume in mm3 from a system with known voxel spacing, where this study measures a single-B-scan area in pixels because spacing was unrecoverable; and the abstract describes the operating point as the optimal threshold on the same 139-eye cross-sectional cohort, naming no independent confirmation set. FULL TEXT READ 17 October 2026 via PMC10170624, which settles the question the abstract left open. There is no development-and-confirmation split anywhere in the paper. The Methods statistics paragraph names the AUROC, the DeLong comparison of curves, univariate and multivariate logistic regression and the McNemar test, and no resampling, cross-validation or held-back subset. Table 2's own footnote states that threshold, sensitivity and specificity were each computed at the optimal threshold based on the Youden J statistic -- that is, the cut was chosen on all 139 eyes and the performance at it is then reported on those same 139 eyes. The paper's limitations section names four limitations (a non-treatment-naive population, physician practice variation, no prescribed treatment protocol, and the mid-cohort publication of DRCR Protocol V) and calls for multi-centre validation, but does not raise the optimism of a self-selected operating point. The correspondence with this study is close enough to be worth stating precisely: both use Youden's J, and Tsuboi et al.'s J of 0.58 is a calibration-set figure in this study's own taxonomy, comparable to this study's calibration-half J of 0.68 and NOT to its held-out J of 0.40. Bibliographic record agrees between Europe PMC and Crossref.",
        "action": "none -- full text read and the content claim verified against it. The assertion that no development-and-confirmation split is described is a statement about the absence of such a description, which the Methods and Results sections support.",
    },
    {
        "key": "Kim2026",
        "as_cited": "Kim, H., Kim, H., Lee, C., Choi, W., & Hyun, J.-S. (2026). Retinal layer segmentation in OCT images with a 2.5D cross-slice feature fusion module for glaucoma assessment. Biomedical Optics Express, 17(7), 3576-3591. https://doi.org/10.1364/BOE.599609",
        "bib": "verified",
        "doi": "10.1364/boe.599609",
        "authors_verified": "Kim, H., Kim, H., Lee, C., Choi, W., Hyun, J.-S.",
        "venue_verified": "Biomedical Optics Express, 17(7), 3576-3591",
        "dataset_device": "a clinical dataset and the public Duke DME dataset -- the same cohort this study trains on",
        "task": "retinal layer segmentation (boundary delineation, not fluid)",
        "architecture": "2.5D U-Net-like network with a cross-slice feature fusion module that fuses inter-slice features",
        "metrics": "8.56% reduction in mean absolute distance and 13.92% reduction in root mean square error against the same network without the fusion module",
        "claim": "pending",
        "review_says": "to be cited in 2-3 and 2-4-2 as the direct published precedent for this study's H1: it states the same motivation -- 2D lacks inter-slice context, 3D is computationally expensive, 2.5D is the compromise -- and tests it on the Duke DME cohort",
        "notes": "The most consequential omission the search found. It shares this study's exact motivating argument and one of its two cohorts, so H1 is a tested proposition in the literature rather than an arbitrary comparison, and the review can no longer present inter-slice context as an untested idea. It does not pre-empt H1: its endpoint is layer boundary distance error on an ablation of its own fusion module, where H1 is per-patient intraretinal fluid Dice between a plain 2D and a plain 2.5D arm at matched encoder and effective batch size, and its abstract reports no memory or wall-clock cost. Crossref returns the first page only; the 3576-3591 range comes from the Europe PMC record, the same treatment given to Chiu2015.",
        "action": "verify the content claim against the sentences in 2-3 and 2-4-2 once written; obtain the full text to confirm that no resource cost is reported, which the review will assert",
    },
    {
        "key": "He2022",
        "as_cited": "He, X., Fang, L., Tan, M., & Chen, X. (2022). Intra- and inter-slice contrastive learning for point supervised OCT fluid segmentation. IEEE Transactions on Image Processing, 31, 1870-1881. https://doi.org/10.1109/TIP.2022.3148814",
        "bib": "verified",
        "doi": "10.1109/tip.2022.3148814",
        "authors_verified": "He, X., Fang, L., Tan, M., Chen, X.",
        "venue_verified": "IEEE Transactions on Image Processing, 31, 1870-1881",
        "dataset_device": "AI Challenger and RETOUCH public OCT fluid datasets",
        "task": "OCT fluid segmentation under point supervision",
        "architecture": "ISCLNet: intra-slice contrastive learning on fluid-background similarity and retinal layer-background dissimilarity, plus an inter-slice contrastive architecture learning the similarity of adjacent slices within one volume",
        "metrics": "stated to bridge the gap between fully supervised and weakly supervised OCT fluid segmentation and to outperform other point-supervised methods; specific figures not in the abstract",
        "claim": "pending",
        "review_says": "to be cited in 2-4-2 as evidence that adjacent-slice similarity carries exploitable information specifically for fluid, which is the compartment this study segments",
        "notes": "Closes the most obvious hole in an H1 argument: Kim2026 establishes inter-slice context for layer boundaries, this establishes it for fluid. Together they make the 2.5D arm a motivated test rather than a guess. It also evaluates on RETOUCH, the benchmark this study could not obtain, so it is a legitimate anchor for the no-cross-vendor-claim limitation. Its quantitative results are not in the abstract and are not quoted anywhere.",
        "action": "quote no figure from this paper until the full text is read; cite it for the mechanism only",
    },
    {
        "key": "Jiang2022",
        "as_cited": "Jiang, Z., Huang, Z., You, Y., Geng, M., Meng, X., Qiu, B., Zhu, L., Gao, M., Wang, J., Zhou, C., Ren, Q., & Lu, Y. (2022). Rethinking the neighborhood information for deep learning-based optical coherence tomography angiography. Medical Physics, 49(6), 3705-3716. https://doi.org/10.1002/mp.15618",
        "bib": "verified",
        "doi": "10.1002/mp.15618",
        "authors_verified": "Jiang, Z., Huang, Z., You, Y., Geng, M., Meng, X., Qiu, B., Zhu, L., Gao, M., Wang, J., Zhou, C., Ren, Q., Lu, Y.",
        "venue_verified": "Medical Physics, 49(6), 3705-3716",
        "dataset_device": "in vivo animal OCT angiography dataset, cross-validated",
        "task": "OCT angiography reconstruction (not fluid segmentation)",
        "architecture": "NI-P3D-U, a neighbourhood-information-fused Pseudo-3D U-Net",
        "metrics": "outperformed comparators on visual quality and quantitative measures under both fully and weakly supervised training; figures not in the abstract",
        "claim": "pending",
        "review_says": "to be cited in 2-4-2 for the terminology and design of the pseudo-3D family, and for its finding that the neighbourhood-fusion idea transferred to other network architectures",
        "notes": "Establishes that this study's 2.5D arm sits in a named, published family -- pseudo-3D -- rather than being an ad hoc stack of neighbouring B-scans. The task is reconstruction, not segmentation, so it is cited for the architectural idea and never as a segmentation result.",
        "action": "verify the content claim against the sentence in 2-4-2 once written",
    },
    {
        "key": "LopezVarela2023",
        "as_cited": "Lopez-Varela, E., Barreira, N., Pascual, N. O., Castillo, M. R. A., & Penedo, M. G. (2023). Generation of synthetic intermediate slices in 3D OCT cubes for improving pathology detection and monitoring. Computers in Biology and Medicine, 163, 107214. https://doi.org/10.1016/j.compbiomed.2023.107214",
        "bib": "verified",
        "doi": "10.1016/j.compbiomed.2023.107214",
        "authors_verified": "Lopez-Varela, E., Barreira, N., Pascual, N. O., Castillo, M. R. A., Penedo, M. G.",
        "venue_verified": "Computers in Biology and Medicine, 163, 107214",
        "dataset_device": "three types of OCT volume in routine clinical use",
        "task": "unsupervised synthesis of intermediate B-scans to raise cross-sectional resolution",
        "architecture": "fully convolutional network taking two adjacent slices to generate the slice between them, trained by contrastive learning and image reconstruction on slice triplets",
        "metrics": "quality of the synthetic slices assessed by several medical experts and by an expert system",
        "claim": "pending",
        "review_says": "to be cited in 2-2 and 2-5 for the documented clinical reality that routine OCT cubes carry high in-plane resolution and few slices, which is the constraint behind both this study's sparse annotation and its slice-count confound",
        "notes": "Independent published confirmation of a constraint this study had been describing from its own two cohorts: clinical cubes trade slice count against image quality, so routine examinations use few slices. That matters twice -- it is why Duke supplies eleven annotated B-scans per patient out of sixty-one, and it is why the Noor cohort's slice count varies enough to be confounded with diagnosis, which is the documented reason H5's statistic is a peak single-slice area rather than a sum. A limitation sourced to the literature reads as a known property of the modality rather than as a defect of this dataset.",
        "action": "verify the content claim against the sentences in 2-2 and 2-5 once written",
    },
    {
        "key": "Fang2024",
        "as_cited": "Fang, J., Xing, A., Chen, Y., & Zhou, F. (2024). SeqCorr-EUNet: A sequence correction dual-flow network for segmentation and quantification of anterior segment OCT image. Computers in Biology and Medicine, 171, 108143. https://doi.org/10.1016/j.compbiomed.2024.108143",
        "bib": "verified",
        "doi": "10.1016/j.compbiomed.2024.108143",
        "authors_verified": "Fang, J., Xing, A., Chen, Y., Zhou, F.",
        "venue_verified": "Computers in Biology and Medicine, 171, 108143",
        "dataset_device": "public anterior segment OCT dataset",
        "task": "segmentation of anterior segment OCT, then extraction of clinical parameters from the segmentation",
        "architecture": "dual-flow EfficientNet-encoder U-Net with a ConvGRU sequence-correction flow extracting inter-slice features from consecutive adjacent slices, and a channel attention gate on the skip connections",
        "metrics": "competitive with existing methods, with the gain concentrated in low-quality imaging structures; figures not in the abstract",
        "claim": "pending",
        "review_says": "to be cited in 2-4-2 and 2-4-4 as a worked instance of the full pipeline this study builds -- inter-slice segmentation feeding a derived clinical measurement -- in a different anatomical region",
        "notes": "Two things at once: another inter-slice design, and a published precedent for carrying segmentation through to a derived clinical quantity (anterior chamber volume) rather than stopping at Dice. Anterior segment, not retina, so it is a structural parallel and not a competitor on this study's task. Its claim that the inter-slice flow helps most on low-quality images is worth positioning against this study's own noise and heterogeneity limitations.",
        "action": "verify the content claim against the sentences in 2-4-2 and 2-4-4 once written",
    },
    {
        "key": "Mowatt2014",
        "as_cited": "Mowatt, G., Hernandez, R., Castillo, M., Lois, N., Elders, A., Fraser, C., Aremu, O., Amoaku, W., Burr, J., Lotery, A., Ramsay, C., & Azuara-Blanco, A. (2014). Optical coherence tomography for the diagnosis, monitoring and guiding of treatment for neovascular age-related macular degeneration: A systematic review and economic evaluation. Health Technology Assessment, 18(69), 1-254. https://doi.org/10.3310/hta18690",
        "bib": "verified",
        "doi": "10.3310/hta18690",
        "authors_verified": "Mowatt, G., Hernandez, R., Castillo, M., Lois, N., Elders, A., Fraser, C., Aremu, O., Amoaku, W., Burr, J., Lotery, A., Ramsay, C., Azuara-Blanco, A.",
        "venue_verified": "Health Technology Assessment, 18(69), 1-254",
        "dataset_device": "systematic review of diagnostic accuracy studies of TD-OCT and SD-OCT against fundus fluorescein angiography as the reference standard",
        "task": "none -- systematic review and health-economic evaluation",
        "architecture": "n/a; hierarchical summary ROC meta-analysis and a Markov cost-utility model",
        "metrics": "pooled sensitivity and specificity by HSROC; quality-adjusted life-years and costs across nine diagnosis and monitoring strategies",
        "claim": "pending",
        "review_says": "to be cited in 2-4-4 as the established evidentiary standard for an OCT-based decision -- sensitivity and specificity against a reference standard, with the decision strategy costed -- and in 2-1 as the model of a search strategy reported in full",
        "notes": "Earns its place on three counts. It fixes what the field accepts as evidence that an OCT-derived decision rule works, which is the standard H5 is held to and currently meets only in exploratory form. It costs the decision strategy rather than the algorithm, which is the nearest thing in the clinical literature to this thesis's accuracy-resource argument and the natural bridge to its management information systems framing. And its own methods section reports every database with its coverage dates, which is the template section 2-1-1 follows. The condition is nAMD, not DME, so it is cited for method and evidentiary standard and never as a DME result.",
        "action": "verify the content claim against the sentences in 2-4-4 and 2-1 once written",
    },
]

# Applies to the review as a whole rather than to a single reference.
GLOBAL_FINDINGS = [
    ("APA author formatting", "corrected",
     "Four references use 'et al.' for two-author papers: Al-Amiry & Al-Juboori, "
     "Shahzadi & Zubair, Memiş & Acar, Muchuchuti & Viriri. APA 7 requires both "
     "names for a two-author work at every mention."),
    ("Missing locators", "corrected",
     "Seven references omit volume, page range or article number: Al-Amiry, "
     "Shahzadi, Memiş, Muchuchuti, Wang (OCTFormer), Yang, Inferrera."),
    ("Body-list inconsistency", "corrected",
     "Swin-Unet is introduced as 'Wang et al. (2022)' in section 2.3 and in the "
     "summary table while the reference list correctly says Cao et al. A reader "
     "following the in-text citation will not find it."),
    ("Uncited in-text references", "corrected",
     "nnU-Net (Isensee et al.) and MONAI (Cardoso et al.) are cited in the gap "
     "analysis but appear in the body rather than in section 5."),
    ("Missing dataset citation", "unsupported",
     "The Noor Eye Hospital cohort is used for H5 but its source publication "
     "(Rasti et al., 2018) is not cited anywhere."),
    ("Summary table carries a corrected error", "unsupported",
     "The 'high VRAM footprint' limitation deleted from the RETOUCH body text "
     "still stands in the summary table."),
]


def rows() -> list[dict]:
    out = []
    for e in LEDGER:
        out.append({
            "key": e["key"],
            "bib_status": e["bib"],
            "claim_status": e["claim"],
            "doi": e["doi"],
            "authors_verified": e["authors_verified"],
            "venue_verified": e["venue_verified"],
            "dataset_device": e["dataset_device"],
            "task": e["task"],
            "architecture": e["architecture"],
            "metrics": e["metrics"],
            "review_says": e["review_says"],
            "notes": e["notes"],
            "action": e["action"],
        })
    return out


def counts() -> dict:
    out: dict[str, dict[str, int]] = {"bib": {}, "claim": {}}
    for e in LEDGER:
        out["bib"][e["bib"]] = out["bib"].get(e["bib"], 0) + 1
        out["claim"][e["claim"]] = out["claim"].get(e["claim"], 0) + 1
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="audit")
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()

    c = counts()
    if args.summary:
        print(f"{len(LEDGER)} references in ledger")
        print("  bibliographic:", c["bib"])
        print("  content claim:", c["claim"])
        for e in LEDGER:
            if e["bib"] == "unsupported" or e["claim"] == "unsupported":
                print(f"\n  UNSUPPORTED  {e['key']}")
                print(f"    {e['action']}")
        return 0

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    r = rows()
    with open(out / "reference_ledger.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(r[0].keys()))
        w.writeheader()
        w.writerows(r)

    with open(out / "reference_ledger.json", "w", encoding="utf-8") as f:
        json.dump({
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "verified_on": VERIFIED_UTC,
            "n_references": len(LEDGER),
            "counts": c,
            "entries": LEDGER,
            "global_findings": [
                {"finding": a, "status": b, "detail": d} for a, b, d in GLOBAL_FINDINGS
            ],
        }, f, indent=2)

    print(f"{len(LEDGER)} references")
    print("  bibliographic:", c["bib"])
    print("  content claim:", c["claim"])
    print(f"\nWrote {out / 'reference_ledger.csv'}")
    print(f"Wrote {out / 'reference_ledger.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
