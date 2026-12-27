# Third-party components and licenses

PCB code is MIT-licensed.  The evaluated trackers, their weights, the official
adapters and the source audio are third-party works and are **not**
relicensed by PCB.

| Component | Use in PCB | License / attribution (verify upstream for distribution) |
|---|---|---|
| **pitch-benchmark v2.1** (lars76) | Clean test audio; unchanged classical wrappers; official resampling grid rules | Benchmark code MIT; dataset `lars1234/pitch-benchmark` is CC BY-NC-SA 4.0, research use only. Dataset audio is not redistributed by PCB; only paths/SHA-256 manifest. Source snapshot commit `9d6bab2`. |
| **AstraF0** (KdaiP/AstraF0) | Neural F0 tracker, local snapshot commit `f1b4d62`; weights `astraf0.pt` | MIT (upstream repository); see upstream README. |
| **Nebula / OpenMoresampler Rust AVX build** | Probabilistic GMM/IF-SNR/Viterbi F0 tracker via externally supplied `nebula.dll` (not redistributed) | GPL-3.0-or-later per its distribution README; bundled `licenses/` cover Nebula, ciglet and libgvps. PCB only calls the unmodified DLL through its public C API. SHA-256 in `environment.json`. |
| **FCPE / torchfcpe** | Neural F0 tracker `FCPE (CUDA GPU)`; bundled `fcpe_c_v001.pt` model | torchfcpe / FCPE MIT (see upstream CNChTu/FCPE and torchfcpe); run on CUDA GPU with official pitch-benchmark v2.1 adapter semantics. |
| **SwiftF0 / swift-f0** | Lightweight neural ONNX F0 tracker, CPU | swift-f0 MIT (lars76/swift-f0); bundled `model.onnx`; ONNX Runtime MIT. |
| **TorchCREPE / torchcrepe** | Full-capacity CREPE neural F0 tracker, CUDA GPU float32 | torchcrepe 0.0.24 MIT (maxrmorrison/torchcrepe); bundled `full.pth` weights (SHA-256 in `environment.json`); PyTorch reimplementation, not the TensorFlow `crepe` package. |
| **RMVPE / rmvpe.pt** | Neural F0 tracker `RMVPE (CUDA GPU)` using the official pitch-benchmark v2.1 E2E0 architecture and decoding rules | RMVPE and checkpoint terms apply upstream (verify before redistribution); checkpoint from `lj1995/VoiceConversionWebUI`, SHA-256 in `environment.json`; official wrapper MIT. Weights are not redistributed by PCB. |
| **Praat / Parselmouth** | Classical autocorrelation (`Praat`) and subharmonic summation (`SHS`) wrappers | Praat GPL; Parselmouth GPL-3.0; official wrapper is MIT. |
| **WORLD / pyworld** | `DIO` (DIO + StoneMask) and `Harvest`, CPU | WORLD Apache-2.0 / pyworld MIT; official wrapper MIT. |
| **SPro / pysptk** | `RAPT`, `SWIPE` | SPro / pysptk licenses (see installed packages); official wrapper MIT. |
| **librosa / numba** | optional `pYIN` adapter; librosa utilities in official adapters | ISC / BSD; see installed packages. |
| **NumPy, SciPy, SoundFile, Matplotlib, Markdown** | numerical arrays, resampling, FFT, IO, figures, HTML generation | BSD / MIT family; see installed packages. |


To publish this benchmark or its results, include this notice and verify each
upstream license for your distribution.  The permissive PCB license does not
override GPL/copyleft obligations of evaluated binaries that you choose to
redistribute.
