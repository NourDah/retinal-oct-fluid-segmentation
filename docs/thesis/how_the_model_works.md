# How the model works — defence preparation

Written from the code, not from memory. Every claim below names the file it
came from, so you can open it if a jury member pushes.

---

## The one-sentence answer

*It is a U-Net: a convolutional encoder–decoder that classifies every pixel of
a B-scan into one of four labels — background, intraretinal fluid, subretinal
fluid, or pigment-epithelial detachment — using a ResNet encoder pre-trained
on ImageNet, trained on a grader's hand-drawn masks.*

---

## First: it is **not** nnU-Net

Be ready for this, because nnU-Net is on your literature slide.

- **nnU-Net** (Isensee et al., 2021) is a *framework* that inspects a dataset
  and configures a network automatically. You cite it as literature, and your
  deck's point about it is that **it takes a memory budget as an input rather
  than reporting what accuracy that budget buys** — which is the gap your
  thesis addresses.
- **Your model** is a U-Net you wrote, 75 lines, in `training/unet2d.py`. No
  nnU-Net code is in this repository. Grep confirms it: the only occurrences
  of the string are in the deck's literature slide and the reference ledger.

If asked *"did you use nnU-Net?"* — **No. I cited it. I implemented a U-Net
directly, because my question required that only one variable change between
arms, and a self-configuring framework would have changed several.**

That last clause is the real answer, and it is a strong one.

---

## The architecture, concretely

`training/unet2d.py` and `training/encoders.py`.

### The encoder (the "contracting path")

A torchvision **ResNet-18** or **ResNet-50**, loaded with ImageNet weights.
It passes the image through five stages and keeps the output of each:

| Stage | Output stride | ResNet-18 channels |
| --- | --- | --- |
| stem (conv1+bn+relu) | 2 | 64 |
| layer1 | 4 | 64 |
| layer2 | 8 | 128 |
| layer3 | 16 | 256 |
| layer4 | 32 | 512 |

Each stage halves the spatial size and increases the channel count. By
layer4, a 256×256 input is an 8×8 map of 512 numbers per position. The image
has been turned into a description: *what* is here, at the cost of *where*.

### The decoder (the "expanding path")

Four `DecoderBlock`s, each one:

1. upsamples ×2 (bilinear),
2. **concatenates the encoder's feature map from the matching stage** — the
   skip connection,
3. runs two 3×3 convolutions with batch-norm and ReLU.

Then a final ×2 upsample and a **1×1 convolution head** producing 4 channels.

### Why the skip connections matter — say this if asked

The encoder knows *what* but has thrown away *where*: at stride 32 a fluid
pocket is a couple of pixels. The skips hand the decoder the high-resolution
feature maps from early layers, which still know exactly where the edges are.
**The deep path decides it is fluid; the skip path decides where its boundary
falls.** That is the whole idea of U-Net, and it is why segmentation networks
are shaped like a U.

---

## How it "recognises" fluid

It does not recognise anything in the way a person does. Be precise here —
precision is what protects you.

For every pixel the network outputs **four numbers** (logits). A softmax turns
them into four probabilities summing to 1, and `argmax` takes the largest.
That is the predicted label for that pixel. The output is a label map the same
size as the input.

`training/inference.py:105` — `logits.argmax(dim=1)`. That one line is the
whole decision rule. **There is no threshold** on the multiclass head and no
post-hoc rule: the class with the highest probability wins.

What the filters have learned to respond to is the physical signature:
intraretinal fluid is a **dark, low-backscatter space bounded by the brighter
reflective retinal layers**, with a characteristic rounded shape, sitting at
characteristic depths. The early layers detect edges and texture; the deeper
layers combine those into "dark rounded region, in the retinal band, with
bright layers above and below". Nothing in the code names any of that — it is
learned entirely from the grader's masks.

---

## What makes it learn: the loss

`training/losses.py`, class `MulticlassDiceCELoss`.

```
loss = 0.5 × cross-entropy  +  0.5 × macro soft Dice
```

**Why two terms.** Cross-entropy gives a smooth gradient at every pixel but is
dominated by background — fluid is roughly 0.1% to 2% of pixels in this
cohort, so a network that predicts "background everywhere" already scores very
well on CE. Dice measures overlap and is therefore indifferent to how much
background there is, which is what forces the network to find the lesion. Each
fixes the other's weakness.

**Absent classes are excluded from the Dice term**, and the docstring records
why with a measured example: Duke carries only IRF, so two of the three
foreground compartments are always absent, and scoring them would make the
Dice term constant padding — *"the loss would report ~0.63 while IRF sat at
0.06."* A class that is absent from the target but **predicted** is kept, so
hallucinating a compartment is still punished.

If a jury member asks why you did not just use Dice: because Dice alone has no
gradient where the prediction is empty, and training can stall at zero.

---

## 2D versus 2.5D — the single variable

This is the comparison your thesis is built on, so be exact.

**They are the same network.** `training/unet25d.py` is 30 lines and most of
them are the docstring:

```python
class UNet25D(UNet2D):
    def __init__(self, encoder_name="resnet18", k_slices=3, ...):
        in_channels = 2 * k_slices + 1       # = 7
        super().__init__(in_channels=in_channels, ...)
```

That is the entire difference: **the input channel count of the first
convolution**, 1 versus 7. Same encoder, same decoder, same head, same loss.

The 2.5D arm receives seven contiguous B-scans stacked as seven channels and
is **supervised on the centre slice only** (`training/datasets.py`,
`Oct25DDataset`). At a volume edge the neighbour index is clamped rather than
zero-padded, so the network always sees plausible tissue.

If asked *"why is that 2.5D and not 3D?"* — because there is no convolution
across the slice axis. The neighbours enter as channels, which the first
convolution mixes immediately and then forgets about. A true 3D network
convolves over depth at every layer and holds the whole volume in memory. That
is the cost difference your thesis measures.

---

## The honest wrinkle in the 2.5D stem — volunteer this

`training/encoders.py`, `_adapt_first_conv`.

ImageNet weights expect 3 input channels. To accept 1 or 7, the code averages
the pretrained RGB kernel down to one channel and then **tiles** it:

```python
averaged = conv.weight.data.mean(dim=1, keepdim=True)
tiled = averaged.repeat(1, in_channels, 1, 1)      # no division
```

There is no division by `in_channels`. So the seven-channel arm begins
training with roughly **seven times** the pre-activation scale of the
one-channel arm. The function's own docstring claims this is "preserving
overall filter magnitude" — that comment is wrong, and the code is what runs.

**This means the two arms differ in two ways, not one**: input dimensionality,
which is the variable under test, and initialisation scale, which is not. It
is reported as a limitation in §2.2 of the manuscript.

Say it before you are asked. A jury member who finds it themselves has caught
you; a candidate who raises it has read their own code.

---

## Training settings

From `app/config.py` and the recorded result files, not from the deck:

| | |
| --- | --- |
| Image size | 256 × 256 |
| Batch size | 4, with 2 gradient-accumulation steps → **effective batch 8** |
| Optimiser | Adam, learning rate 1e-3 |
| Epochs | maximum 100, minimum 20, early-stopping patience 15 |
| Checkpoint | the epoch with the highest **inner-validation** macro Dice, ties to the earliest |
| Augmentation | **none**, deliberately |
| Seeds | 42 declared; 43 and 44 added post hoc |

**No augmentation is a policy, not an omission** — augmenting one arm and not
another would confound the comparison, and augmenting both identically adds a
variable the study did not budget to measure.

**Training loss is never consulted** for stopping or checkpoint selection.
Only inner-validation Dice.

---

## From a prediction to a number

`training/inference.py` → `training/assessment.py`.

1. Run the model slice by slice over the volume.
2. `argmax` → a label map per slice.
3. Count IRF pixels per slice → **area in px²**.
4. Sum over slices → **volume in px³**.
5. Take the largest single-slice area → **peak B-scan area**, which is the H5
   endpoint you threshold at 1908 px².

The application also records, from the checkpoint's own stored split, whether
the volume being shown was in that model's training set, its validation set,
or unseen — the "exposure line". That is governance, not display: a score on a
volume the model memorised looks far better than the model is.

---

## Likely questions, with answers

**"Is this nnU-Net?"**
No. I cited nnU-Net as literature. I implemented a U-Net directly, because the
comparison required exactly one variable to change between arms.

**"How does it know what fluid is?"**
It does not know anything. It assigns each pixel the label with the highest
probability. What it has learned is the appearance signature — a dark
low-backscatter space inside the bright retinal layers — entirely from the
grader's masks. Nothing about fluid is written into the code.

**"Why U-Net and not a transformer?"**
Ten patients. A transformer has far more parameters and less inductive bias,
and would be the wrong instrument at this sample size. Swin-Unet is cited as
architectural background, and it was evaluated on CT and MRI, not OCT.

**"Why ImageNet weights for medical images?"**
Because the early layers learn edges and texture, which transfer. With 110
annotated B-scans, training an encoder from scratch is not realistic. The
weights come from one source for all arms, so the choice cannot favour one.

**"What is the ceiling on this task?"**
Inter-grader Dice is **0.4939** on this cohort. Two human experts agree with
each other at that level. That is the context for every Dice figure I report.

**"Why only 4 classes when Duke has only IRF?"**
The head was built for RETOUCH's four compartments so the same code serves
both cohorts. On Duke, two foreground classes are always absent, and the loss
excludes absent classes from the Dice term for the measured reason in
`training/losses.py`.

**"Could you show us the code?"**
`training/unet2d.py` is 75 lines. `training/unet25d.py` is 30, and 20 of those
are the docstring explaining that it is the same network with a different
input width.
