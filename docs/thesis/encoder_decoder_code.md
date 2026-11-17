# The encoder and the decoder, in the actual code

Defence preparation. Two files: `training/encoders.py` (106 lines) and
`training/unet2d.py` (75 lines). Every shape and parameter count below was
measured by instantiating the models, not estimated.

---

## The shape of the whole thing

A 256×256 B-scan goes in. A 4×256×256 stack of logits comes out — one score
per class, per pixel. Between those two things:

```
input  1×256×256
   │
   ├── encoder ──> x0 x1 x2 x3 x4     (five feature maps, getting smaller and deeper)
   │                │  │  │  │  │
   │   the skips ───┘  │  │  │  │
   │                   │  │  │  │
   └── decoder <───────┴──┴──┴──┘     (four blocks, each one doubling the size back)
          │
       1×1 head
          │
      4×256×256
```

The encoder answers **what**. The decoder answers **where**. The skips are how
the second question gets answered at all, because the encoder has thrown the
answer away by the time it finishes.

---

## Part 1 — The encoder (`training/encoders.py`)

### It is a torchvision ResNet, taken apart

```python
backbone = getattr(tvm, name)(weights=weights)      # line 77
backbone.conv1 = _adapt_first_conv(backbone.conv1, in_channels)   # line 79

self.stem   = nn.Sequential(backbone.conv1, backbone.bn1, backbone.relu)
self.pool   = backbone.maxpool
self.layer1 = backbone.layer1
self.layer2 = backbone.layer2
self.layer3 = backbone.layer3
self.layer4 = backbone.layer4
```

**This is the key move, and it's worth saying plainly if asked.** A
torchvision ResNet is a *classifier*: it ends with a global average pool and a
1000-way linear layer for ImageNet. I never construct that part. I take the
convolutional stages out of the object and keep them; the classifier head is
simply never referenced, so it contributes nothing to the forward pass.

### What `forward` returns is five maps, not one

```python
def forward(self, x):
    x0 = self.stem(x)                 # stride 2
    x1 = self.layer1(self.pool(x0))   # stride 4
    x2 = self.layer2(x1)              # stride 8
    x3 = self.layer3(x2)              # stride 16
    x4 = self.layer4(x3)              # stride 32
    return [x0, x1, x2, x3, x4]
```

A classifier would return only `x4`. A U-Net needs all five, because the four
earlier ones become the skip connections.

### Measured shapes, 256×256 input

| Stage | Stride | **ResNet-18** | **ResNet-50** |
| --- | --- | --- | --- |
| `x0` stem | 2 | 64 × 128 × 128 | 64 × 128 × 128 |
| `x1` layer1 | 4 | 64 × 64 × 64 | **256** × 64 × 64 |
| `x2` layer2 | 8 | 128 × 32 × 32 | **512** × 32 × 32 |
| `x3` layer3 | 16 | 256 × 16 × 16 | **1024** × 16 × 16 |
| `x4` layer4 | 32 | 512 × 8 × 8 | **2048** × 8 × 8 |

Read the pattern: **each stage halves the picture and deepens the
description.** By `x4` a 256×256 scan is an 8×8 grid, each cell holding 512 (or
2048) numbers. It knows a great deal about *what* is there and almost nothing
about *where* — at stride 32, a fluid pocket is one or two cells.

### Why ResNet-50's numbers are exactly four times ResNet-18's

```python
_STAGE_CHANNELS = {
    "resnet18": [64,  64, 128,  256,  512],
    "resnet50": [64, 256, 512, 1024, 2048],
}
```

Not a coincidence, and a jury member who knows ResNets may ask. ResNet-18 is
built from **BasicBlock**, whose expansion factor is 1. ResNet-50 is built from
**Bottleneck**, whose expansion factor is 4: each block ends with a 1×1
convolution that multiplies the channel count by four. Same five stages, same
strides, same spatial sizes — four times the width from layer1 onward. That
table is a hard-coded lookup because the decoder has to know those widths
before any data flows, in order to size its own convolutions.

### The first convolution, and the honest wrinkle

ImageNet weights expect **3** channels (RGB). My input is **1** channel (a
grayscale B-scan) or **7** (a 2.5D stack). So:

```python
averaged = conv.weight.data.mean(dim=1, keepdim=True)   # (out_c, 1, kh, kw)
tiled    = averaged.repeat(1, in_channels, 1, 1)
new_conv.weight.data.copy_(tiled)
```

Average the three RGB kernels into one grayscale kernel — sensible, and the
standard trick. Then tile that kernel across however many channels are needed.

**There is no division by `in_channels`.** For 1 channel that is harmless. For
7 it is not: seven copies of the same kernel, each seeing a similar B-scan,
sum to roughly **seven times** the pre-activation scale the 2D arm starts at.
The function's own docstring on line 47 says it is *"preserving overall filter
magnitude"* — **that comment is wrong, and the code is what runs.**

So the two arms differ in two ways, not one: input dimensionality, which is
the variable under test, and initialisation scale, which is not. Reported as a
limitation in §2.2 of the manuscript. **Volunteer this before you are asked.**

---

## Part 2 — The decoder (`training/unet2d.py`)

### One block, three steps

```python
def forward(self, x, skip):
    x = F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False)
    if skip is not None:
        if x.shape[-2:] != skip.shape[-2:]:
            x = F.interpolate(x, size=skip.shape[-2:], ...)   # safety for odd sizes
        x = torch.cat([x, skip], dim=1)
    x = self.act(self.bn1(self.conv1(x)))
    x = self.act(self.bn2(self.conv2(x)))
    return x
```

1. **Upsample ×2** — bilinear interpolation, not a transposed convolution.
   Interpolation has no parameters to learn and cannot produce the
   checkerboard artefacts transposed convolutions are known for; the two 3×3
   convolutions that follow do the learning.
2. **Concatenate the skip** along the channel dimension (`dim=1`). This is the
   U-Net idea in one line.
3. **Two 3×3 convolutions**, each with batch-norm and ReLU, which mix the
   upsampled information with the skip and narrow the result.

The `if x.shape[-2:] != skip.shape[-2:]` guard handles inputs whose size is
not a clean multiple of 32 — the halving rounds down, so doubling back does
not always land exactly. It never fires at 256×256, and it is there so the
network does not crash on a volume of some other size.

### Why concatenate rather than add

The encoder knows *what* but has thrown away *where*. The skip from `x0` is at
stride 2 — it still knows exactly where every edge is, but very little about
what any of it means. Concatenation hands the convolutions **both** and lets
them decide how to weight them. **The deep path decides it is fluid; the skip
path decides where its boundary falls.** That is the whole reason segmentation
networks are shaped like a U.

### The wiring

```python
decoder_channels = [256, 128, 64, 32]
self.dec4 = DecoderBlock(enc_ch[4], enc_ch[3], 256)
self.dec3 = DecoderBlock(256,        enc_ch[2], 128)
self.dec2 = DecoderBlock(128,        enc_ch[1],  64)
self.dec1 = DecoderBlock(64,         enc_ch[0],  32)
```

Each block takes the previous block's output width, the matching encoder
stage's width as its skip, and narrows to a fixed target. Note that
`decoder_channels` is **the same list for both encoders** — the decoder
narrows to 256, 128, 64, 32 whichever backbone is in front of it.

### Traced through, ResNet-18

| Step | In | Upsampled | After concat | Out |
| --- | --- | --- | --- | --- |
| `dec4(x4, x3)` | 512×8×8 | 512×16×16 | 512+256 = **768**×16×16 | 256×16×16 |
| `dec3(·, x2)` | 256×16×16 | 256×32×32 | 256+128 = **384**×32×32 | 128×32×32 |
| `dec2(·, x1)` | 128×32×32 | 128×64×64 | 128+64 = **192**×64×64 | 64×64×64 |
| `dec1(·, x0)` | 64×64×64 | 64×128×128 | 64+64 = **128**×128×128 | 32×128×128 |
| `final_upsample` | | 32×**256×256** | | |
| `head` (1×1) | | | | **4**×256×256 |

And the same trace with ResNet-50, where only the concat column changes:
768 → **3072**, 384 → **768**, 192 → **384**, 128 → 128.

### The head is one line

```python
self.head = nn.Conv2d(decoder_channels[3], num_classes, kernel_size=1)
```

A 1×1 convolution is a per-pixel linear layer: it looks at the 32 numbers the
decoder produced for a pixel and turns them into 4 class scores for that same
pixel. No spatial mixing, no neighbours — the spatial work is already done.

The last two lines of `forward` are a guarantee rather than a computation:

```python
if logits.shape[-2:] != input_size:
    logits = F.interpolate(logits, size=input_size, ...)
```

The output is the same height and width as the input, always, so a predicted
mask can be laid over the scan it came from without any alignment step.

---

## Part 3 — The numbers that connect this to Chapter IV

Measured by instantiating each model:

| | ResNet-18 U-Net | ResNet-50 U-Net |
| --- | --- | --- |
| Encoder parameters | 11.17 M | 23.50 M |
| Decoder + head | 3.14 M | **9.01 M** |
| **Total** | **14.31 M** | **32.51 M** |
| `dec4.conv1` | 768 → 256 | **3072 → 256** |

**Where ResNet-50's cost actually comes from — two places, and the second is
the one people forget.** The encoder roughly doubles, as you would expect from
a deeper backbone. But the *decoder* nearly triples, from 3.14 M to 9.01 M,
even though its own architecture is unchanged. That is because every skip
arriving from a ResNet-50 is four times wider, so the first convolution of
every decoder block is four times wider on its input side. `dec4.conv1` alone
goes from 768 inputs to 3072.

This is the arithmetic behind the **+730.7 MB and +122% per epoch** that
Chapter IV reports, for an accuracy difference of +0.0140 whose interval
contains zero.

### And the 2.5D arm, measured

| | 2D ResNet-18 | 2.5D ResNet-18 |
| --- | --- | --- |
| Stem `in_channels` | 1 | 7 |
| Total parameters | 14.31 M | **14.33 M** |

**A difference of about 19,000 parameters** — the first convolution is 7×7 with
64 outputs, so widening it from 1 to 7 input channels adds 64 × 6 × 49 =
18,816 weights. That is the entire architectural difference between the two
arms, and it is why the memory cost came out at +6.3 MB, inside the
instrument's own noise. The +24.4% per-epoch cost is not parameters at all —
it is seven times as much data to read, decode and push through that first
layer on every single step.

---

## Four one-line answers

**"Did you write the ResNet yourself?"**
No — the ResNets are torchvision's, with ImageNet weights; I wrote the decoder
and the wiring, and I take the backbone apart rather than using it whole.

**"Why not a transposed convolution in the decoder?"**
Bilinear upsampling has no parameters and no checkerboard artefacts; the two
3×3 convolutions after it do the learning.

**"Why is the decoder bigger for ResNet-50 if you didn't change it?"**
Because the skips are four times wider, so the first convolution of every
decoder block is four times wider on its input side — 3.14 M parameters
becomes 9.01 M without a line of the decoder changing.

**"What is actually different between your 2D and 2.5D networks?"**
About nineteen thousand parameters in the first convolution. Same encoder,
same decoder, same head, same loss.
