"""Notes on the Kaggle load path that already ran Patram 1.5.

This repository has not run Patram. These notes record the load path that
worked on Kaggle so a later reader can reproduce it. They are not inference
results from this checkout, and they are not a claim that Patram was run
here.

Working Kaggle load path
------------------------

- Processor: ``Patram15Processor``, not ``AutoProcessor``.
  ``AutoProcessor.from_pretrained`` can construct a processor object, but
  that path did not attach page images on Kaggle.
- Call: ``processor(text, images)``. Pass the prompt as ``text`` and the
  page or crop as ``images``. Do not rely on ``apply_chat_template`` alone
  to carry the image.
- Device map: ``device_map="auto"`` across two T4s. Kaggle T4x2 exposes
  two 16 GB cards; the BF16 weights were split across both devices.

The rainfall verifier in ``pipeline/verify.py`` uses hand-checked Delhi
1877 readings. It does not call Patram.
"""

KAGGLE_LOAD_PATH = {
    "processor": "Patram15Processor",
    "not_processor": "AutoProcessor",
    "processor_call": "processor(text, images)",
    "device_map": "auto",
    "devices": "two T4s",
    "ran_in_this_repo": False,
}


def notes() -> str:
    return __doc__ or ""


if __name__ == "__main__":
    print(notes())
