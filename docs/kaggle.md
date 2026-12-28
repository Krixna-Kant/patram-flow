# Patram 1.5 on Kaggle

This note records the load path that read the 1877 rainfall pages on Kaggle T4 x2. This repository scores those recorded reads. It does not run Patram.

The model is [bharatgenai/Patram1.5-7B](https://huggingface.co/bharatgenai/Patram1.5-7B). Accept the model terms on that page before downloading weights. Keep any access token in the environment that runs inference. Do not commit a token.

## Install

The working Kaggle session used:

```bash
pip install torch==2.10.0 torchvision transformers==4.57.6 accelerate einops pillow huggingface_hub
```

That session reported `torch` 2.10.0, `transformers` 4.57.6, CUDA available, and two GPUs.

## Load

Load `Patram15Processor`, not `AutoProcessor`. On this setup `AutoProcessor.from_pretrained` returned a tokenizer. It did not attach page images.

```python
import torch
from transformers import AutoModelForImageTextToText
from transformers.dynamic_module_utils import get_class_from_dynamic_module

MODEL = "bharatgenai/Patram1.5-7B"

Processor = get_class_from_dynamic_module(
    "processing_patram15.Patram15Processor",
    MODEL,
)
processor = Processor.from_pretrained(MODEL, trust_remote_code=True)
model = AutoModelForImageTextToText.from_pretrained(
    MODEL,
    trust_remote_code=True,
    torch_dtype=torch.bfloat16,
    device_map="auto",
    max_memory={0: "13GiB", 1: "13GiB"},
).eval()
```

Kaggle T4 x2 exposes two 16 GB cards. `device_map="auto"` with `max_memory` split the BF16 weights across both devices. A single T4 does not have room for the BF16 weights plus a vision pass.

Pass Hub credentials through the environment or the notebook secret store used by that runtime. This document does not include a token.

## Read a crop

Whole-page reads of observation page n402 returned an empty Delhi table. The working reads used a crop: the table header plus the station rows.

Call `processor(text, images)`. Build the prompt with `apply_chat_template(..., tokenize=False)`, then pass that text and the crop image to the processor. Tokenizing with `apply_chat_template` alone did not attach `pixel_values`.

```python
text = processor.apply_chat_template(
    [{"role": "user", "content": [
        {"type": "image", "image": crop},
        {"type": "text", "text": question},
    ]}],
    tokenize=False,
    add_generation_prompt=True,
)
inputs = processor(text=[text], images=[crop], return_tensors="pt")
inputs = {k: (v.to(model.device) if hasattr(v, "to") else v) for k, v in inputs.items()}
out = model.generate(**inputs, max_new_tokens=400, do_sample=False)
print(processor.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

Use greedy decoding (`do_sample=False`). Ask the model to copy printed numbers and signs. Do not ask it to calculate.

Recorded Patram tokens sometimes used colons for decimals, for example `1:80`. The evaluation normalizes those colons to points (`1.80`).

## Pages

The held-out and demo reads used these archive pages:

- observation: [n402](https://archive.org/download/reportonmeteorol1877indiuoft/page/n402.jpg)
- average: [n112](https://archive.org/download/reportonmeteorol1877indiuoft/page/n112.jpg)
- departure: [n121](https://archive.org/download/reportonmeteorol1877indiuoft/page/n121.jpg)

The observation and departure crops used the header band plus the station rows. The average page needed a lower crop, because the Delhi row sits further down Table XV.

`pipeline/read.py` stores the same load-path facts in code. The checker in `pipeline/verify.py` does not call Patram.
