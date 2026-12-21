// Runs in a dedicated worker. No database, identity, API keys or grade records cross this boundary.
const MODEL = "onnx-community/Qwen2.5-0.5B-Instruct";
const runtime =
  "https://cdn.jsdelivr.net/npm/@huggingface/transformers@3.8.1/dist/transformers.min.js";
let generator,
  tokenizer,
  TextStreamer,
  running = false;

async function loadModel() {
  if (generator) return;
  const lib = await import(runtime);
  lib.env.allowLocalModels = false;
  lib.env.backends.onnx.wasm.numThreads = 1;
  TextStreamer = lib.TextStreamer;
  generator = await lib.pipeline("text-generation", MODEL, {
    dtype: "q8",
    device: "wasm",
    progress_callback(event) {
      if (event.status === "progress" && event.total > 1000000) {
        self.postMessage({
          kind: "progress",
          file: event.file,
          loaded: event.loaded,
          total: event.total,
        });
      }
    },
  });
  tokenizer = generator.tokenizer;
}

self.onmessage = async ({ data }) => {
  if (running) return;
  running = true;
  try {
    await loadModel();
    self.postMessage({ kind: "ready" });
    if (!data.question) return;
    const streamer = new TextStreamer(tokenizer, {
      skip_prompt: true,
      skip_special_tokens: true,
      callback_function: (text) => self.postMessage({ kind: "delta", text }),
    });
    const dialog = [
      {
        role: "system",
        content:
          "You are Halim, a patient school tutor. Explain the question in plain language with one short example. Use at most 100 words. Say when you are unsure. No markdown.",
      },
      ...data.history.slice(-4),
      {
        role: "user",
        content:
          (data.note ? "Class note: " + data.note + "\n" : "") + data.question,
      },
    ];
    const out = await generator(dialog, {
      max_new_tokens: 180,
      do_sample: false,
      repetition_penalty: 1.08,
      streamer,
    });
    const text = out[0].generated_text.at(-1).content.trim();
    if (!text) throw Error("No text generated");
    self.postMessage({ kind: "answer", text });
  } catch (error) {
    // Expose a short diagnostic to the developer console, never a prompt.
    console.warn(
      "Device model",
      error.name,
      String(error.message).split("?")[0].slice(0, 190),
    );
    self.postMessage({ kind: "failed" });
  } finally {
    running = false;
  }
};
