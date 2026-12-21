"""Opt-in CPU generation. Network traffic is limited to the two pinned downloads."""

import hashlib
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

BASE = "https://huggingface.co/onnx-community/Qwen2.5-0.5B-Instruct/resolve/22942cb7d7ba4cc81bb4673549ca4d4614469b5e/"
FILES = {
    "tokenizer.json": (
        7031673,
        "a8506e7111b80c6d8635951a02eab0f4e1a8e4e5772da83846579e97b16f61bf",
    ),
    "onnx/model_quantized.onnx": (
        512096557,
        "41834041ab1b29eff9fc592f1a29a1844133aea35832ea9fa91682be13016100",
    ),
}


def available(folder):
    return all(
        (folder / Path(name).name).is_file()
        and (folder / Path(name).name).stat().st_size == size
        for name, (size, _) in FILES.items()
    )


def check(stop):
    if stop.is_set():
        raise InterruptedError("Stopped")


def prepare(folder, stop, status, download=False):
    total = sum(size for size, _ in FILES.values())
    done = 0
    folder.mkdir(parents=True, exist_ok=True)
    for name, (size, expected) in FILES.items():
        path = folder / Path(name).name
        check(stop)
        if path.exists() and path.stat().st_size == size:
            status("Verifying model files…")
            with path.open("rb") as stream:
                hasher = hashlib.sha256()
                while chunk := stream.read(1024**2):
                    check(stop)
                    hasher.update(chunk)
            if hasher.hexdigest() == expected:
                done += size
                continue
        if not download:
            raise ValueError(
                "Model files are missing or damaged. Choose Install model to download them again."
            )
        received = 0
        hasher = hashlib.sha256()
        temp = None
        try:
            with NamedTemporaryFile(dir=folder, delete=False) as file:
                temp = Path(file.name)
                with urlopen(BASE + name, timeout=35) as response:
                    if not response.url.startswith("https://"):
                        raise ValueError("Model downloads require HTTPS.")
                    while chunk := response.read(1024**2):
                        check(stop)
                        received += len(chunk)
                        if received > size:
                            raise ValueError("Unexpected model file size.")
                        file.write(chunk)
                        hasher.update(chunk)
                        status(
                            f"Downloading · {(done + received) // 1000000} of {total // 1000000} MB"
                        )
            if received != size or hasher.hexdigest() != expected:
                raise ValueError(
                    "Model verification failed. Check your connection and try again."
                )
            os.replace(temp, path)
            done += size
        finally:
            if temp:
                temp.unlink(missing_ok=True)


class DeviceTutor:
    def __init__(self, folder, stop, status, download=False):
        import onnxruntime as ort
        from tokenizers import Tokenizer

        prepare(folder, stop, status, download)
        status("Opening Qwen on this computer…")
        options = ort.SessionOptions()
        options.intra_op_num_threads = max(1, min(4, (os.cpu_count() or 2) // 2))
        options.inter_op_num_threads = 1
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_BASIC
        options.enable_cpu_mem_arena = False
        self.tokenizer = Tokenizer.from_file(str(folder / "tokenizer.json"))
        self.engine = ort.InferenceSession(
            str(folder / "model_quantized.onnx"),
            sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        self.keys = [i.name for i in self.engine.get_inputs()[3:]]
        check(stop)

    def reply(self, question, note, history, stop, render, limit=160):
        import numpy as np

        def turn(role, value):
            text = value.replace("<|", "< |")
            return f"<|im_start|>{role}\n{text}<|im_end|>\n"

        system = "You are Halim, a careful tutor. Answer the question directly. Use simple language and one example. Keep it under 90 words. Say when unsure. No markdown."
        if note:
            system += "\nReference note: " + note[:550]
        prompt = turn("system", system)
        previous = "".join(turn(t["role"], t["content"][:450]) for t in history[-4:])
        tail = turn("user", question.strip()) + "<|im_start|>assistant\n"
        ids = self.tokenizer.encode(prompt + previous + tail).ids
        if len(ids) > 1200:
            ids = self.tokenizer.encode(prompt + tail).ids
        if len(ids) > 1200:
            raise ValueError("Ask a shorter question.")
        past = [np.empty((1, 2, 0, 64), dtype=np.float32)] * len(self.keys)
        generated = []
        offset = 0
        # Small prefill blocks bound the memory used for vocabulary logits.
        blocks = [ids[i : i + 48] for i in range(0, len(ids), 48)]
        while len(generated) < limit:
            check(stop)
            tokens = blocks.pop(0) if blocks else [generated[-1]]
            end = offset + len(tokens)
            feeds = {
                "input_ids": np.asarray([tokens], dtype=np.int64),
                "position_ids": np.arange(offset, end, dtype=np.int64)[None, :],
                "attention_mask": np.ones((1, end), dtype=np.int64),
                **dict(zip(self.keys, past)),
            }
            scores, *past = self.engine.run(None, feeds)
            offset = end
            if blocks:
                continue
            logits = scores[0, -1].copy()
            for index in set(generated[-40:]):
                logits[index] *= 1.08 if logits[index] < 0 else 1 / 1.08
            token = int(logits.argmax())
            if token in (151643, 151645, 151644):
                break
            generated.append(token)
            render(self.tokenizer.decode(generated).rstrip("\ufffd"))
        answer = self.tokenizer.decode(generated).strip()
        if not answer:
            raise ValueError("No answer was generated. Try rephrasing the question.")
        return answer
