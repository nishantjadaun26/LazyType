# LazyType

An always-on, low-latency, local-first voice-to-text desktop agent for Windows.
Everything runs locally—no audio or transcripts leave your machine.

## Installation

1. **Python 3.11 or 3.12** (64-bit) on Windows 10/11.
2. **CUDA / cuDNN (optional, recommended for GPU):**
   - Install recent NVIDIA GPU drivers.
   - `nvidia-cublas-cu12` and `nvidia-cudnn-cu12` are installed via `requirements.txt`.
   - If CUDA initialization fails, LazyType automatically falls back to `small.en` (`int8`) on CPU.
3. **Create `.venv` and install dependencies:**
   ```powershell
   py -3.11 -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install -e .
   ```

## Usage

```powershell
# Check Python, config, microphone, and GPU/CUDA status
python -m lazytype doctor

# List available input microphones
python -m lazytype devices

# Start LazyType (system tray + global hotkey Ctrl+Shift+Space)
python -m lazytype run
```

## Configuration

Copy `config.default.toml` to `%APPDATA%\LazyType\config.toml` to customize:

| Section | Key | Default | Notes |
| --- | --- | --- | --- |
| `audio` | `endpoint_silence_ms` | `700` | Trailing silence before finalizing utterance (`600`–`1000` ms) |
| `audio` | `pre_roll_ms` | `300` | Audio kept before speech onset |
| `audio` | `min_speech_ms` | `250` | Minimum speech to avoid clicks/coughs |
| `stt` | `model` | `distil-large-v3` | Primary CUDA model (`fp16`) |
| `stt` | `fallback_model` | `small.en` | CPU fallback model (`int8`) |
| `ui` | `hotkey` | `<ctrl>+<shift>+<space>` | Global hard-pause toggle |
| `inject` | `paste_delay_ms` | `120` | Wait before restoring clipboard |

## Latency Tuning

Perceived latency ≈ `endpoint_silence_ms` + STT inference (~0.4 s on GPU). Lowering `endpoint_silence_ms` toward `600` ms speeds up response; raising it toward `1000` ms helps if you pause mid-sentence.

## Known Limitations

- **Elevated (Admin) Windows:** Windows UIPI blocks synthetic `Ctrl+V` into elevated windows unless LazyType is also run elevated.
- **Speaker Audio:** Audio from speakers can be picked up by the microphone; a headset is recommended.
- **Privacy:** No audio or transcripts are written to disk; logs contain metadata only.
