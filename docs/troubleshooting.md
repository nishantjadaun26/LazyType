# Troubleshooting

## Known Limitations

- **Elevated (Admin) Windows:** Windows UIPI blocks synthetic input from non-elevated processes into elevated windows. Run LazyType elevated only if you need to dictate into admin terminals/apps.
- **Speaker Audio:** Audio from speakers can be picked up by the microphone and transcribed. A headset is recommended.
- **CUDA / cuDNN:** If CUDA initialization fails, LazyType logs the error and falls back to CPU (`small.en` int8). Run `python -m lazytype doctor` to inspect GPU and audio device status.
