# 🐈 I am LAZY.

### Powered by AI. Inspired by laziness.

*Made for tamad na gaya mo.*

&#x20;  &#x20;

[**Download I am LAZY**](https://github.com/hawru/I-am-LAZY/releases) · [Report a Bug](https://github.com/hawru/I-am-LAZY/issues)

---

## 📖 About the Project

Too lazy to edit videos manually? Same. That's why I built this.

**I am LAZY** is a locally powered AI video editing application designed to transform long-form videos into entertaining short-form content with minimal effort.

It automatically identifies potential funny moments, translates multilingual conversations, generates synchronized captions, and exports short-form videos.

This project was developed using Python, open-source GitHub repositories, machine learning models, and AI-assisted development to automate repetitive video editing tasks without relying on paid AI APIs or subscriptions.

## ✨ Features

### Intelligent Video Processing

- Automatic funny moment and highlight detection
- Multilingual speech recognition
- Automatic English translation
- Synchronized caption generation
- Multiple clip generation
- Support for 9:16, 1:1, and 16:9 aspect ratios

### Caption Customization

- Adjustable font size
- Multiple caption colors
- Draggable caption positioning
- Magnetic center snapping
- Manual caption timing adjustment
- SRT subtitle exports
- Caption re-exporting using saved analysis

### Performance and Hardware

- CPU processing
- NVIDIA GPU acceleration
- Automatic CPU fallback
- Real-time CPU, GPU, and RAM utilization
- Multiple local AI models
- Offline processing using cached models

### Progress and Recovery

- Overall processing progress
- Automatic checkpoint saving
- Pause and resume
- Cancellation
- Recovery from interrupted processing
- Reusable speech analysis

### User Experience

- Modern dark-mode interface
- Animated pixel-art cats
- Sleeping cat logo
- Cat-chasing-fish progress bar
- Clip management gallery
- Video renaming and deletion
- Customizable application settings

Because even AI deserves a little personality.

## 🧠 AI Models

I am LAZY uses Faster-Whisper for local speech recognition and translation.

| Model    | Speed              | Resource Usage | General Accuracy |
| -------- | ------------------ | -------------- | ---------------- |
| Tiny     | Very fast          | Very low       | Basic            |
| Base     | Fast               | Low            | Fair             |
| Small    | Balanced           | Moderate       | Good             |
| Medium   | Slower             | High           | Very good        |
| Large-v3 | Resource intensive | Very high      | Generally best   |

All models run locally on your computer. No paid AI tokens are required.

Models must be downloaded initially before they can be used offline. Actual performance depends on your hardware and the quality of the source audio.

## ⚙️ How It Works

1. Import a long-form video.
2. Analyze audio and spoken dialogue.
3. Detect and rank potential entertaining moments.
4. Transcribe and translate conversations.
5. Generate synchronized captions.
6. Render short-form video clips.
7. Review and export your content.

All AI inference and video rendering are performed locally.

## 📥 Installation

### Windows

1. Visit the [Releases page](https://github.com/hawru/I-am-LAZY/releases).
2. Download the Windows installer under Assets.
3. Extract the ZIP file if applicable.
4. Run the setup executable.
5. Follow the installation instructions.
6. Launch I am LAZY.
7. Download your preferred AI model.

The standalone application is intended to work without requiring a separate Python or VS Code installation.

### System Requirements

- Windows 10 or Windows 11, 64-bit
- Compatible CPU
- NVIDIA GPU for optional GPU acceleration
- Sufficient storage for AI models and generated videos
- Internet connection for initial model downloads

GPU acceleration requires compatible NVIDIA drivers and CUDA/cuDNN libraries. CPU processing remains available without GPU support.

## 🔒 Free, Local, and Private

I am LAZY is designed around three principles:

- No paid AI APIs.
- No mandatory subscriptions.
- No unnecessary cloud video processing.

Your videos are processed directly on your computer.

Internet access may be required for downloading AI models and optional update checks. Once the necessary models are cached, processing can be performed offline.

## 🛠️ Technology Stack

This project is made possible by the open-source community.

| Technology                                                      | Purpose                            |
| --------------------------------------------------------------- | ---------------------------------- |
| [Python](https://www.python.org/)                               | Core application development       |
| [Faster-Whisper](https://github.com/SYSTRAN/faster-whisper)     | Speech recognition and translation |
| [OpenAI Whisper](https://github.com/openai/whisper)             | Multilingual speech models         |
| [CTranslate2](https://github.com/OpenNMT/CTranslate2)           | Optimized local AI inference       |
| [FFmpeg](https://ffmpeg.org/)                                   | Video and audio processing         |
| [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) | Desktop user interface             |
| [Pillow](https://github.com/python-pillow/Pillow)               | Image processing and animations    |
| [psutil](https://github.com/giampaolo/psutil)                   | Hardware utilization monitoring    |
| [PyInstaller](https://github.com/pyinstaller/pyinstaller)       | Application packaging              |
| [Inno Setup](https://jrsoftware.org/isinfo.php)                 | Windows installer creation         |

## 🚧 Development Roadmap

- [ ] Improved visual humor detection
- [ ] Intelligent face tracking
- [ ] Automatic comedic zooms
- [ ] Advanced caption animations
- [ ] Automatic sound effects
- [ ] Improved clip preview experience
- [ ] Additional caption presets
- [ ] Further performance optimization
- [ ] Stable public release

## ⚠️ Beta Disclaimer

I am LAZY is currently under active development.

Users may experience bugs, inaccurate translations, imperfect highlight selection, caption synchronization issues, or hardware compatibility problems.

Automatic recovery resumes from the last saved checkpoint rather than the exact moment an interruption occurred.

Please review generated content before publishing, and only use footage you have permission to process and redistribute.

## 💌 Feedback and Bug Reports

For bugs and improvement opportunities, shoot me a DM **@celopant**.

Instagram: [@celophant](https://www.instagram.com/celophant/)

You can also submit feedback through [GitHub Issues](https://github.com/hawru/I-am-LAZY/issues).

When reporting an issue, please include:

- Windows version
- CPU and GPU specifications
- Selected AI model
- Description of the issue
- Screenshot or error message, if available

Please remove any sensitive information from your logs before sharing them.

## 💛 Acknowledgments

Special thanks to the developers and contributors behind the open-source repositories, machine learning models, and libraries that made this application possible.

Created by [**hawru**](https://github.com/hawru) through AI-assisted development, curiosity, experimentation, and an excessive desire to automate everything.

Third-party libraries and models retain their respective licenses.

---

### Be lazy. Stay creative. 🐾

*Made for tamad na gaya mo.*
