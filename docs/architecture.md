# LazyType Architecture

LazyType uses a 4-stage local-first pipeline with bounded queues between threads.

## Pipeline Stages

1. **Capture + VAD (CPU):** `sounddevice.InputStream` captures 512-sample `int16` frames at 16 kHz (32 ms). The audio callback only enqueues frames. A dedicated segmenter thread runs Silero VAD and a state machine (~300 ms pre-roll, ~250 ms minimum speech, configurable endpoint silence, ~15 s max segment).
2. **STT (GPU):** `faster-whisper` (`distil-large-v3` fp16 on CUDA, falling back to `small.en` int8 on CPU) runs on a dedicated transcriber thread that owns the model exclusively.
3. **Cleanup + Commands (Phase 2):** Filler removal, spacing/casing, and whole-utterance voice commands.
4. **Injection:** Save clipboard, set transcript, send `Ctrl+V`, wait ~120 ms, restore clipboard.

## Queue Overflow Policy

- **Frame Queue (`audio_capture` → `segmenter`):** Sized generously to absorb brief scheduling jitter. On overflow, log the event and **discard the in-progress utterance** so partial/corrupted audio is never transcribed.
- **Utterance Queue (`segmenter` → `transcriber`):** Bounded queue. On overflow, **drop the oldest** queued utterance and log the drop so latency stays bounded and recent speech is prioritized.
