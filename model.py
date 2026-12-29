"""CPU-only FLAN-T5. Decode a study prompt under a strict phrase grammar."""

from functools import lru_cache
import hashlib
from pathlib import Path
import tempfile
import threading
from urllib.request import Request, urlopen

MODEL = "Xenova/flan-t5-small"
REVISION = "311454e83bc784267fd7eef5940ee854144abbec"
# SHA-256 of the actual model files, not the Xet chunk hashes.
FILES = {
    "spiece.model": ("d60acb128cf7b7f2536e8f38a5b18a05535c9e14c7a355904270e15b0945ea86", 1_000_000),
    "onnx/encoder_model_int8.onnx": (
        "e0aadc36f3fbffb122c16d62ac0d4e70e63583f056b5a12d034eca93d4df9131", 37_000_000
    ),
    "onnx/decoder_model_int8.onnx": (
        "5d0fdcbca5a00f8c15b3c4e3b6ad0b817a542830b653895e7805c8923c4b3c1a", 60_000_000
    ),
}
_LOCK = threading.Lock()


def _file(name: str, folder: Path) -> Path:
    expected, limit = FILES[name]
    path = folder / Path(name).name
    if path.is_file() and path.stat().st_size <= limit:
        with path.open("rb") as saved:
            if hashlib.file_digest(saved, "sha256").hexdigest() == expected:
                return path
    # Only immutable public assets are requested. No lesson text or learner data.
    request = Request(f"https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}",
                      headers={"User-Agent": "BilingualLearningDemo/1.0"})
    with tempfile.NamedTemporaryFile(dir=folder, delete=False) as out:
        tmp = Path(out.name)
        try:
            digest = hashlib.sha256()
            with urlopen(request, timeout=20) as response:
                if not response.url.startswith("https://"):
                    raise ValueError("Insecure model redirect")
                while block := response.read(256 * 1024):
                    if out.tell() + len(block) > limit:
                        raise ValueError("Model file exceeds expected size")
                    out.write(block)
                    digest.update(block)
            if digest.hexdigest() != expected:
                raise ValueError(f"Checksum mismatch for {name}")
            out.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    return path


@lru_cache(maxsize=1)
def _load():
    import onnxruntime as ort
    import sentencepiece as spm

    folder = Path.home() / ".cache" / "bilingual-learning" / REVISION
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.enable_cpu_mem_arena = False

    def session(name):
        return ort.InferenceSession(
            str(_file(f"onnx/{name}_model_int8.onnx", folder)), options,
            providers=["CPUExecutionProvider"]
        )

    tokenizer = spm.SentencePieceProcessor(model_file=str(_file("spiece.model", folder)))
    return tokenizer, session("encoder"), session("decoder")


def _decode(paths, predict):
    """Greedy prefix-constrained generation, skipping calls for forced tokens."""
    remaining = list(range(len(paths)))
    if not remaining or len(set(map(tuple, paths))) != len(paths):
        raise ValueError("Missing or ambiguous token paths")
    prefix = []
    while len(remaining) > 1:
        position = len(prefix)
        allowed = sorted({paths[index][position] for index in remaining})
        if len(allowed) == 1:
            token = allowed[0]
        else:
            logits = predict(prefix)
            token = max(allowed, key=lambda item: logits[item])
        prefix.append(token)
        remaining = [i for i in remaining if paths[i][position] == token]
    return remaining[0]


@lru_cache(maxsize=96)
def _generate(context: str, candidates: tuple[str, ...]) -> int:
    import numpy as np

    tokenizer, encoder, decoder = _load()
    # FLAN-T5 uses EOS 1 and decoder start 0. SentencePiece by itself adds neither.
    ids = np.array([tokenizer.encode(context)[:511] + [1]], dtype=np.int64)
    mask = np.ones_like(ids)
    hidden = encoder.run([encoder.get_outputs()[0].name],
                         {"input_ids": ids, "attention_mask": mask})[0]
    paths = [tokenizer.encode(response) + [1] for response in candidates]

    def predict(prefix):
        ids_out = np.array([[0, *prefix]], dtype=np.int64)
        values = {
            "input_ids": ids_out,
            "decoder_input_ids": ids_out,
            "encoder_hidden_states": hidden,
            "encoder_attention_mask": mask,
            "decoder_attention_mask": np.ones_like(ids_out),
        }
        inputs = {slot.name: values[slot.name] for slot in decoder.get_inputs()}
        scores = decoder.run(["logits"], inputs)[0][0, -1]
        if not np.isfinite(scores).all():
            raise ValueError("Invalid decoder scores")
        return scores

    return _decode(paths, predict)


def generate(context: str, candidates: tuple[str, ...]) -> int:
    """Return an index into the local bilingual grammar, never free-form model text."""
    if not 2 <= len(candidates) <= 24 or len(context) > 5000:
        raise ValueError("Unexpected prompt size")
    # Bound memory use and prevent parallel first downloads on shared hosting.
    with _LOCK:
        return _generate(context, candidates)


if __name__ == "__main__":
    from engine import catalog, lesson

    # Use one module instance so the smoke test also exercises the cache.
    from model import _load as load_runtime
    load_runtime()
    key = catalog()[0]["id"]
    for language in ("en", "te"):
        card = lesson(key, 6, language, 1, use_ai=True)
        if card["mode"] != "model":
            raise RuntimeError("The application fell back during the live model test")
        print(language, card["guide"])
