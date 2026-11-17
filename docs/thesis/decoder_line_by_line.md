# The decoder, line by line

`training/unet2d.py`. Every line of the decoder, what it does mechanically,
and a sentence you can say out loud for it.

Throughout, the worked example is **`dec4` on the ResNet-18 arm**, so the
numbers stay concrete: it receives a 512×8×8 tensor from the encoder's
deepest stage and a 256×16×16 skip, and produces 256×16×16.

> **Read §6 first if you are short of time.** A jury asking "explain the
> decoder" wants forty-five seconds, not twenty-five lines. The line-by-line
> is so that you can survive the follow-up, not so that you recite it.

---

## 1 · The block's definition — lines 17-24

### Line 17
```python
class DecoderBlock(nn.Module):
```
**Mechanically:** declares one reusable building block. `nn.Module` is
PyTorch's base class for anything with learnable weights — it is what makes
the parameters discoverable by the optimiser and savable in a checkpoint.

> *"The decoder is one block, defined once and used four times."*

### Line 18
```python
def __init__(self, in_channels, skip_channels, out_channels):
```
**Mechanically:** three numbers fully describe a block — how wide the tensor
coming up from below is, how wide the skip arriving sideways from the encoder
is, and how wide the output should be. For `dec4`: 512, 256, 256.

> *"Each block is described by three widths: what comes up, what comes in
> from the side, and what goes out."*

### Line 20 — the important one
```python
self.conv1 = nn.Conv2d(in_channels + skip_channels, out_channels, 3, padding=1, bias=False)
```
**Mechanically:** a 3×3 convolution whose input width is the **sum** of the
two sources. For `dec4`, 512 + 256 = 768 inputs, 256 outputs.

That `+` is the entire concatenation design, declared before any data moves.
If the skip were *added* to the upsampled tensor rather than concatenated with
it, this would read `in_channels` alone. `padding=1` with a 3×3 kernel leaves
height and width unchanged — **no convolution in this network ever resizes
anything**; only the interpolation does.

`bias=False` because a BatchNorm follows immediately and has its own learnable
shift; a bias here would be added and then normalised straight back out.

> *"This line is where the two paths meet. The input width is the sum of the
> two, because they are concatenated rather than added — nothing is blended
> until this convolution decides how."*

### Lines 21-23
```python
self.bn1   = nn.BatchNorm2d(out_channels)
self.conv2 = nn.Conv2d(out_channels, out_channels, 3, padding=1, bias=False)
self.bn2   = nn.BatchNorm2d(out_channels)
```
**Mechanically:** a normalisation after the first convolution, then a second
3×3 convolution at constant width (256 → 256), then its normalisation.

The first convolution does the work — it is the only place the two information
sources combine, and it narrows them in the same step. The second refines at
constant width. Two rather than one because a single convolution could only
mix the concatenated channels linearly; two with a nonlinearity between them
can learn a combination that one cannot. This is U-Net's original design.

> *"Two convolutions per block. The first mixes the two paths and narrows
> them; the second refines the result."*

### Line 24
```python
self.act = nn.ReLU(inplace=True)
```
**Mechanically:** the nonlinearity, defined once and reused for both
activations — safe because ReLU holds no parameters and no state.
`inplace=True` writes the result over its input instead of allocating a new
tensor.

> *"One ReLU, reused, written in place — on a machine with under six
> gigabytes, not allocating a second copy of every activation matters."*

---

## 2 · The block's forward pass — lines 26-34

### Line 27 — grow the picture
```python
x = F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False)
```
**Mechanically:** doubles height and width. 512×8×8 becomes 512×16×16.
Channel count untouched.

This step has **no learnable parameters at all** — it is arithmetic on the
pixels. The alternative, a transposed convolution, learns its upsampling and
is well known for leaving checkerboard artefacts in the output. Here the
interpolation does the geometry and the convolutions do all the learning.

> *"First the block doubles the resolution, by plain bilinear interpolation.
> Nothing is learned here — I keep the learning in the convolutions, and
> interpolation cannot produce the checkerboard artefacts a transposed
> convolution can."*

### Line 28
```python
if skip is not None:
```
**Mechanically:** the block will run without a skip if asked. In this network
all four blocks receive one, so the branch is always taken.

> *"The block tolerates having no skip; in this network all four have one."*

### Lines 29-30 — the safety guard
```python
if x.shape[-2:] != skip.shape[-2:]:
    x = F.interpolate(x, size=skip.shape[-2:], ...)
```
**Mechanically:** if doubling did not land exactly on the skip's height and
width, resize so that it does.

Why it is needed: the encoder halves the image five times, and halving an odd
number rounds down. So an input whose height is not a clean multiple of 32
cannot be recovered exactly by doubling back, and the concatenation on the
next line would fail. **At 256×256 this never fires** — it is there so the
network does not crash on a volume of some other size.

> *"A guard. The encoder halves five times and halving rounds down, so for an
> input that isn't a multiple of thirty-two, doubling back doesn't land
> exactly. At my image size it never runs."*

### Line 31 — the concatenation
```python
x = torch.cat([x, skip], dim=1)
```
**Mechanically:** a tensor here is `(batch, channels, height, width)`, so
`dim=1` is the channel axis. 512×16×16 and 256×16×16 become **768**×16×16.

Nothing is combined yet. Both are simply present, side by side, for the
convolution on the next line to weigh.

> *"This is the skip connection, in one line. The two tensors are stacked
> along the channel axis — five hundred and twelve channels and two hundred
> and fifty-six become seven hundred and sixty-eight, at the same
> resolution."*

### Lines 32-33
```python
x = self.act(self.bn1(self.conv1(x)))
x = self.act(self.bn2(self.conv2(x)))
```
**Mechanically:** convolve, normalise, activate — twice. Read inside-out:
`conv1` first, then `bn1`, then the ReLU. After line 32, 768×16×16 has become
256×16×16. Line 33 leaves it at 256×16×16.

> *"Convolution, normalisation, activation — twice. After the first one the
> seven hundred and sixty-eight channels have become two hundred and
> fifty-six, and the two paths are now genuinely combined rather than merely
> stacked."*

### Line 34
```python
return x
```
Hands 256×16×16 to the next block.

---

## 3 · The wiring — lines 53-57

### Line 53
```python
decoder_channels = [256, 128, 64, 32]
```
**Mechanically:** the output width of each of the four blocks.

Note this list is **identical for both encoders**. The decoder narrows to 256,
128, 64, 32 whether a ResNet-18 or a ResNet-50 sits in front of it.

> *"The decoder's own widths are fixed, and the same for both backbones."*

### Lines 54-57
```python
self.dec4 = DecoderBlock(enc_ch[4],           enc_ch[3], 256)
self.dec3 = DecoderBlock(decoder_channels[0], enc_ch[2], 128)
self.dec2 = DecoderBlock(decoder_channels[1], enc_ch[1],  64)
self.dec1 = DecoderBlock(decoder_channels[2], enc_ch[0],  32)
```
**Mechanically:** two patterns to point at.

1. **The chain.** Each block's first argument is the previous block's output
   width — 256 feeds `dec3`, 128 feeds `dec2`, 64 feeds `dec1`.
2. **The skip index counts down**: 3, 2, 1, 0. Each decoder level is paired
   with the encoder stage at the same resolution. `dec4` works at stride 16
   after upsampling, which is exactly where `x3` lives.

> *"Each block takes the previous block's output, plus the encoder stage at
> the matching resolution. That is why the skip index counts down as the
> decoder counts up."*

### Lines 59-60
```python
self.final_upsample = nn.Upsample(scale_factor=2, ...)
self.head = nn.Conv2d(32, num_classes, kernel_size=1)
```
**Mechanically:** one more doubling, then a 1×1 convolution to 4 channels.

`final_upsample` has **no skip**, because the encoder's shallowest stage is at
stride 2 and there is nothing at full resolution to skip from. So the last
doubling is a plain upsample rather than a DecoderBlock.

The head is a **per-pixel linear layer**: a 1×1 kernel sees no neighbours, so
it takes the 32 numbers the decoder produced for a pixel and turns them into 4
class scores for that same pixel. All the spatial reasoning is finished by
this point.

> *"One final doubling with no skip, because the encoder has nothing at full
> resolution to offer. Then a one-by-one convolution, which is a per-pixel
> linear layer: it turns the thirty-two numbers at each pixel into four class
> scores for that pixel."*

---

## 4 · The forward pass — lines 62-75

### Lines 63-64
```python
input_size = x.shape[-2:]
x0, x1, x2, x3, x4 = self.encoder(x)
```
The input size is remembered now, to be guaranteed at the end. The encoder
returns **five** maps.

### Lines 66-70
```python
d = self.dec4(x4, x3)
d = self.dec3(d,  x2)
d = self.dec2(d,  x1)
d = self.dec1(d,  x0)
d = self.final_upsample(d)
```
**The thing to point out:** `x4` is the **input**, not a skip. Five encoder
outputs produce only four skip connections, because the deepest map is what
the decoder starts *from*.

Two quantities move in opposite directions down these five lines:

| After | Resolution | Width |
| --- | --- | --- |
| encoder | 8 × 8 | 512 |
| `dec4` | 16 × 16 | 256 |
| `dec3` | 32 × 32 | 128 |
| `dec2` | 64 × 64 | 64 |
| `dec1` | 128 × 128 | 32 |
| `final_upsample` | **256 × 256** | 32 |

> *"Resolution climbs and width falls, which is the encoder run backwards.
> The deepest map is where the decoder starts; the other four come in as
> skips."*

### Lines 72-75
```python
logits = self.head(d)
if logits.shape[-2:] != input_size:
    logits = F.interpolate(logits, size=input_size, ...)
return logits
```
The head gives 4×256×256. The guard is a **guarantee, not a computation**: the
output is the same height and width as the input, always, so a predicted mask
can be laid over the scan it came from with no alignment step. Like the guard
inside the block, it never fires at 256×256.

---

## 5 · Where ResNet-50 changes this, and where it does not

Not one line of the decoder changes. Only the numbers arriving in `enc_ch`:

| | ResNet-18 | ResNet-50 |
| --- | --- | --- |
| `dec4.conv1` inputs | 512 + 256 = **768** | 2048 + 1024 = **3072** |
| Decoder + head parameters | 3.14 M | **9.01 M** |

**This is the strongest thing you can say about the decoder.** The decoder
nearly triples in size without a line of it being edited, because every skip
arrives four times wider — ResNet-50 is built from Bottleneck blocks, which
expand by four, where ResNet-18 uses BasicBlocks, which expand by one. A
reader assumes ResNet-50's extra cost is all in the backbone. A good part of
it is in my decoder.

---

## 6 · What to actually say — about forty-five seconds

> The decoder's job is to put back the information the encoder threw away. By
> the deepest encoder stage, a 256-pixel scan has become an 8×8 grid — it
> knows a great deal about *what* is in the image and almost nothing about
> *where*, because at that scale a fluid pocket is one or two cells.
>
> So the decoder runs the encoder backwards in four steps. Each step doubles
> the resolution by plain interpolation, then concatenates the encoder's
> feature map from the matching stage — that's the skip connection — and then
> runs two 3×3 convolutions that mix the two and narrow the result.
>
> The reason it concatenates rather than adds is that the two sources know
> different things. The deep path knows it is fluid; the shallow skip, which
> is only two pixels from full resolution, still knows exactly where the edges
> are. Concatenation hands the convolution both and lets it decide the
> weighting — the deep path decides *that* it is fluid, the skip path decides
> *where the boundary falls*. That is the whole reason these networks are
> shaped like a U.
>
> At the end, one more doubling with no skip, because the encoder has nothing
> at full resolution to offer, and a 1×1 convolution that turns the thirty-two
> numbers at each pixel into four class scores for that pixel.

**If they want one sentence instead:**

> *The deep path decides that it is fluid; the skip path decides where its
> boundary falls.*
