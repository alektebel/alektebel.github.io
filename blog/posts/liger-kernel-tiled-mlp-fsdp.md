---
title: Four ways to backpropagate through a tiled MLP
date: 2026-12-24
tags: PyTorch, distributed training, open source
excerpt: Tiling an MLP saves memory until you wrap it in FSDP, and then it crashes on the second tile. What I tried in Liger-Kernel, how I dropped the right idea, and how a collaborator brought it back.
---

[Liger-Kernel](https://github.com/linkedin/Liger-Kernel) is LinkedIn's collection of Triton kernels for training language models. In March I opened [a pull request](https://github.com/linkedin/Liger-Kernel/pull/1128) to make one of its modules, TiledMLP, work with FSDP. It is still open and waiting for review. I found the right idea on the third try, talked myself out of it, and a collaborator brought it back. How that happened is the useful part.

## The bug

An MLP treats every token on its own. So with a very long sequence you can cut it into tiles, run them one at a time, and never hold all the intermediate activations at once. During backward you recompute each tile, take its gradients, and drop it. You pay with time and save memory.

FSDP saves memory somewhere else: it splits the parameters across GPUs. It gathers the full weights just before a layer needs them, and frees them again as soon as that layer has done its backward.

"As soon as it has done its backward" is the problem. TiledMLP called `backward()` once per tile:

```python
for x_shard, grad_shard in tiles:
    with torch.enable_grad():
        output = fn(mlp, x_shard)
    torch.autograd.backward(output, grad_shard)
```

After the first tile, FSDP sees a backward, decides the layer is finished and frees the weights. The second tile then tries to use them:

```
RuntimeError: setStorage: sizes [32, 64], strides [1, 32], storage offset 0,
and itemsize 4 requiring a storage size of 8192 are out of bounds for storage of size 0
```

Storage of size 0: the weights are gone.

## Attempt 1: keep the weights around

FSDP has a context manager called `summon_full_params` that gathers everything. I used it. The maintainer, [Tcc0403](https://github.com/Tcc0403), pointed me at the documentation, which says it cannot be used within a forward or backward pass.

## Attempt 2: tell FSDP to wait

Next was `no_sync`, which postpones gradient synchronisation. The documentation again: it should only be used on the root FSDP instance. An MLP deep inside a model has no idea whether something wrapped it, or what. A layer should not need to know that.

By then I had stopped guessing and rented two RTX 3060s for about nine cents an hour, so I could see it fail for myself. I should have started there.

## Attempt 3: do not trigger the hook

`torch.autograd.grad()` returns gradients as plain tensors. It does not write to `.grad`, so FSDP does not notice it. You can run it once per tile, add up the results, and hand over the total once. The layer still knows nothing about FSDP.

It worked on two GPUs. Then came the review: test the parameter gradients and not only the inputs, compare against a plain PyTorch MLP, handle tiles of different sizes. All fair. The maintainer also suggested looking at how Axolotl does it, with hooks that accumulate gradients.

## Attempt 4: the detour

Work got busy, months went by, and when I came back I rewrote it around a gradient accumulator: recompute all the tiles, then run a single combined backward at the end. One backward, so FSDP is happy. The gradients matched.

[Alireza Akbary](https://github.com/AlirezAkbary) read it and saw what I had missed. If you wait for one combined backward, you keep the graph of every tile alive until then. Keeping everything alive is exactly what tiling exists to avoid. My version gave the right gradients and put the point of the module at risk, and my tests only looked at the gradients.

## What is in the PR now

Alireza went back to attempt 3, one `autograd.grad()` per tile, and implemented it better than I had. The tests that compare it with a plain PyTorch MLP under FSDP are mine, and Alireza added two more. The parameters are now explicit inputs of the autograd function, and their summed gradients are its return values:

```python
local_grads = torch.autograd.grad(
    outputs=output,
    inputs=(x_shard, *compute_params),
    grad_outputs=incoming_grad_shard,
    allow_unused=True,
)
# ... add them up tile by tile ...
return (None, None, x_grad, None, None, *param_grads)
```

PyTorch then delivers each parameter's gradient once, through the normal path, and whatever is wrapped around the layer sees one ordinary backward. It also fixes a case I had noted and worked around in my own tests: when the input does not need gradients, the parameters still get theirs.

Alireza tested it on eight A100s, with DDP and both versions of FSDP. All 122 tests on that validation branch passed, and in every memory comparison the tiled version used 68 to 71% less temporary peak memory than the untiled one.

## What I take from it

- **Test the reason the code exists.** I tested that the gradients were right. The module exists to save memory, and nothing in my tests measured that.
- **Keep the simple version until something beats it.** Attempt 3 was right in March. I replaced it with something more complicated without checking what I was giving up.
- **Read the two lines of documentation first.** Attempts 1 and 2 were both ruled out by one sentence each.
- **Rent the hardware on day one.** Reproducing the crash cost cents.
- **Do not sit on a PR.** Someone else wanted the same fix, and it only moved again once we worked on it together.

The [pull request](https://github.com/linkedin/Liger-Kernel/pull/1128) has the full discussion, including the wrong turns.
