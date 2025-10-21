# Video to Flipbook Converter

This project provides a command-line agent to extract frames from a video and convert them into a single PDF, optimized for creating a physical flipbook.

## Requirements

- Python 3
- `pip`

## Installation

1.  **Clone or download the project.**

2.  **Install the required Python libraries:**

    Open your terminal or command prompt, navigate to this project's directory, and run:

    ```bash
    pip install -r requirements.txt
    ```

## How to Use

The script is run from the command line.

### Basic Usage

To convert a video named `my_video.mp4`, navigate to the project directory and run:

```bash
python3 src/converter.py path/to/my_video.mp4
```

This will create a `flipbook.pdf` file in the project's root directory.

### Advanced Usage

#### Specifying Output File

You can specify a different name or path for the output PDF:

```bash
python3 src/converter.py path/to/my_video.mp4 my_awesome_flipbook.pdf
```

#### Adjusting Frame Rate

You can control how many frames are extracted per second of video using the `--frame_rate` flag. The default is 10. A higher number will result in a smoother but longer flipbook.

```bash
# Extract 15 frames per second
python3 src/converter.py path/to/my_video.mp4 --frame_rate 15
```

---

## Making the Physical Flipbook

Once you have your PDF, see our detailed guide for instructions on how to print, cut, and bind it into a real flipbook.

**[Click here for the Flipbook Tutorial](./TUTORIAL.md)**
