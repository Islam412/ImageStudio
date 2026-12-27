# 🖼️ ImageStudio

<p align="center">
  <img src="docs/images/project-screenshot.png" alt="ImageStudio Project Screenshot" width="100%" />
</p>

<p align="center">
  <strong>A Powerful Local Image Processing Studio</strong>
</p>

<p align="center">
  Convert, enhance, upscale, and remove backgrounds from your images with ease.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-blue?logo=python" alt="Python" />
  <img src="https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Pillow-Image%20Processing-yellow" alt="Pillow" />
  <img src="https://img.shields.io/badge/Platform-Windows-blue?logo=windows" alt="Windows" />
</p>

---

## 📑 Table of Contents

- [Project Screenshots](#-project-screenshots)
- [Key Features](#-key-features)
- [Tech Stack](#-tech-stack)
- [Tools & Utilities](#-tools--utilities)
- [Development Rules & Conventions](#-development-rules--conventions)
- [Development Methodology](#-development-methodology)
- [Use Case Diagrams](#-use-case-diagrams)
- [System Architecture & Data Model](#-system-architecture--data-model)
- [Project Structure](#-project-structure)
- [Installation & Setup](#-installation--setup)
- [Important Routes & API Endpoints](#-important-routes--api-endpoints)
- [Security](#-security)
- [Testing & Quality Checks](#-testing--quality-checks)
- [Credits](#-credits)
- [License](#-license)

---

## 📸 Project Screenshots

Here are some screenshots demonstrating the application interface and its main functionalities.

<!-- Replace these placeholders with your actual screenshots. -->

| Main Interface | Image Processing |
|:---:|:---:|
| ![Main Interface](docs/images/main-interface.png) | ![Image Processing](docs/images/image-processing.png) |

| Background Removal | Processing Results |
|:---:|:---:|
| ![Background Removal](docs/images/background-removal.png) | ![Processing Results](docs/images/results.png) |

---

## ✨ Key Features

ImageStudio provides a collection of practical image-processing tools in one local application.

### 🖼️ Image Conversion

- Convert images into PNG format.
- Preserve the original image when required.
- Support transparent backgrounds.
- Process multiple images in a single operation.

### ✂️ Background Removal

- Remove image backgrounds using the `rembg` library.
- Generate transparent PNG images.
- Replace removed backgrounds with a white background.
- Use the lightweight `u2netp` AI model.
- Reuse the loaded model session to reduce processing time.

### 🚀 Image Enhancement & Upscaling

- Improve image appearance using Pillow.
- Upscale images by 2x or 4x.
- Apply Lanczos resampling for image resizing.
- Enhance sharpness and colors.
- Apply light noise reduction.

> **Note:** The current 2x/4x upscaling feature uses traditional image-processing techniques. It is not an AI Super Resolution model and cannot reconstruct details that do not exist in the original image.

### 📂 Batch Processing

- Upload multiple images at once.
- Select individual images or an entire folder.
- Process images individually.
- Display actual processing progress.
- Handle successful and failed operations separately.

### 📥 Preview & Download

- Preview processed images.
- Download each result individually.
- Download all successful results as a ZIP archive.
- Store generated images locally in the `outputs` directory.

### 📊 Processing Logs

- Display real-time processing activity.
- Track the status of individual images.
- Show successful and failed operations.
- Provide detailed terminal logs for debugging.

### 🌐 Local Application

- Run the application locally.
- Use a browser-based interface.
- Keep image processing and generated files on the local machine.

---

## 🛠️ Tech Stack

The project uses Python-based technologies for backend development and image processing.

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| FastAPI | Backend application and HTTP services |
| Pillow (PIL) | Image processing and enhancement |
| rembg | AI-powered background removal |
| U2NetP | Lightweight background removal model |
| Pytest | Automated testing |
| HTML / CSS / JavaScript | Frontend interface |

---

## 🔧 Tools & Utilities

| Tool | Purpose |
|---|---|
| Git & GitHub | Version control and source code management |
| VS Code | Development environment |
| Python Virtual Environment | Dependency isolation |
| pip | Python package management |
| CMD / Batch Scripts | Application startup and installation |
| ZIP | Downloading multiple processed images |
| Lanczos Resampling | High-quality image resizing |

### Project Scripts

- `start.bat`: Initializes and starts the application.
- `install_background_removal.bat`: Installs optional background removal dependencies.
- `requirements.txt`: Main project dependencies.
- `requirements-ai.txt`: AI-related dependencies.
- `requirements-dev.txt`: Development and testing dependencies.

---

## 📏 Development Rules & Conventions

The project follows simple development practices to maintain code quality and consistency.

### Code Organization

- Keep application logic separated into appropriate modules.
- Use clear and descriptive function and variable names.
- Avoid unnecessary code duplication.
- Keep dependencies organized in requirements files.
- Separate temporary files from generated outputs.

### Error Handling

- Handle invalid image uploads gracefully.
- Prevent one failed image from interrupting the entire batch.
- Provide clear processing status messages.
- Log errors to help identify and resolve issues.

### File Management

- Keep uploaded files inside the designated uploads directory.
- Store generated results inside the outputs directory.
- Avoid committing temporary files, virtual environments, or generated images.

### Code Quality

- Write readable and maintainable Python code.
- Use automated tests for important functionality.
- Validate changes before integrating them into the main project.

---

## 🔄 Development Methodology

The project follows an iterative development approach, combining structured planning with incremental implementation.

### Agile Practices

- Divide development into manageable tasks.
- Implement features incrementally.
- Test functionality after each major change.
- Improve existing features based on testing results.
- Keep the application maintainable and extensible.

### Waterfall Practices

- Define requirements before implementation.
- Establish the overall project structure.
- Implement core functionality.
- Perform integration and testing.
- Prepare the final application for use.

---

## 📌 Use Case Diagrams

The main application use cases include:

- Uploading images.
- Selecting multiple images or folders.
- Converting images to PNG.
- Removing image backgrounds.
- Enhancing and upscaling images.
- Previewing processing results.
- Downloading individual images.
- Downloading all results as a ZIP archive.

<!-- Add your Use Case Diagram here. -->

![Use Case Diagram](docs/diagrams/use-case-diagram.png)

---

## 🏗️ System Architecture & Data Model

ImageStudio follows a local application architecture that connects the browser-based interface with a Python backend.

### System Architecture

```text
              User
                |
                v
       Browser Interface
                |
                v
          FastAPI Backend
                |
        +-------+-------+
        |       |       |
        v       v       v
     Upload  Image   Background
     Handler Processing Removal
        |       |       |
        |       v       v
        |    Pillow   rembg
        |              |
        +-------+------+
                |
                v
         Output Storage
                |
         +------+------+
         |             |
         v             v
     Image Preview  ZIP Download
```

### Main Components

| Component | Responsibility |
|---|---|
| Frontend | User interaction and image selection |
| FastAPI | Backend request handling |
| Upload Handler | Receiving uploaded images |
| Pillow | Image conversion and enhancement |
| rembg | Background removal |
| Output Storage | Saving processed images |
| ZIP Utility | Packaging multiple results |

### Data Flow

1. The user selects one or more images.
2. The frontend sends the selected files to the backend.
3. The backend validates and processes the images.
4. The selected processing operations are applied.
5. Generated images are saved in the output directory.
6. Processing results are returned to the interface.
7. The user previews and downloads the results.

---

## 📁 Project Structure

The repository is organized into the following main directories and files.

```text
ImageStudio/
│
├── app/
│   └── Application modules and backend logic
│
├── models/
│   └── AI models and related resources
│
├── outputs/
│   └── Generated and processed images
│
├── tests/
│   └── Automated test cases
│
├── uploads/
│   └── Uploaded source images
│
├── .gitignore
│
├── requirements.txt
├── requirements-ai.txt
├── requirements-dev.txt
│
├── install_background_removal.bat
├── start.bat
│
├── README.md
└── README_AR.txt
```

---

## 🚀 Installation & Setup

Follow these steps to run ImageStudio locally.

### Prerequisites

Make sure you have the following installed:

- Python 3.11 or later.
- Git (optional, if cloning the repository).
- A modern web browser.
- Internet connection for installing dependencies.

### 1. Clone the Repository

```bash
git clone https://github.com/Islam412/ImageStudio.git
```

Navigate to the project directory:

```bash
cd ImageStudio
```

### 2. Start the Application

On Windows, run:

```bash
start.bat
```

The startup script handles the project environment and starts the application.

### 3. Open the Application

Once the application starts, open your browser and navigate to:

```text
http://127.0.0.1:8002
```

### 4. Enable Background Removal (Optional)

To install the background removal functionality, run:

```bash
install_background_removal.bat
```

**Important:**

- An internet connection is required during the initial installation and model download.
- Run the application and perform background removal once while connected to the internet.
- After the AI model is downloaded and cached locally, background removal can work without an internet connection.

### Python Compatibility

The startup script checks Python versions in the following order when creating the environment:

1. Python 3.13
2. Python 3.12
3. Python 3.11
4. Python 3.14

If background removal installation fails, Python 3.12 or 3.11 is recommended.

---

## 🔗 Important Routes & API Endpoints

The application uses FastAPI to handle backend operations.

The main local application address is:

```text
http://127.0.0.1:8002
```

API endpoint details should be documented here as the backend routes are finalized.

<!-- Add verified API endpoints here. -->

---

## 🔐 Security

ImageStudio is designed to operate locally, providing users with control over their uploaded images and generated results.

### Security Considerations

- Process uploaded images through the local application.
- Validate uploaded files before processing.
- Avoid executing uploaded files.
- Keep dependencies updated.
- Avoid exposing the local application to public networks without appropriate security controls.
- Exclude sensitive files and local configuration from version control.
- Review file-handling logic to prevent unsafe file paths.

---

## 🧪 Testing & Quality Checks

The project uses Pytest for automated testing.

### Install Development Dependencies

Run:

```bash
venv\Scripts\python.exe -m pip install -r requirements-dev.txt
```

### Run Automated Tests

Execute:

```bash
venv\Scripts\python.exe -m pytest -q
```

### Quality Checks

Testing should cover:

- Image format conversion.
- Image resizing and enhancement.
- Background removal.
- Multiple image uploads.
- Successful and failed processing operations.
- Output file generation.
- ZIP archive creation.
- Application stability.

---

## 👨‍💻 Credits

Developed by **Islam Hamdy**.

Special thanks to the developers and maintainers of the open-source technologies used in this project:

- [Python](https://www.python.org/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Pillow](https://python-pillow.org/)
- [rembg](https://github.com/danielgatis/rembg)
- [U²-Net](https://github.com/xuebinqin/U-2-Net)
- [Pytest](https://pytest.org/)

---

## 📄 License

No license has currently been specified for this repository.

Please contact the repository owner for permissions regarding the use, modification, or distribution of this project.

---

<p align="center">
  <strong>Made with ❤️ by Islam Hamdy</strong>
</p>

<p align="center">
  ⭐ If you find this project useful, consider giving it a star!
</p>

<p align="center">
  <a href="https://github.com/Islam412/ImageStudio">GitHub Repository</a>
</p>
