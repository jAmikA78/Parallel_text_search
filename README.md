# Parallel Text Search Tool v2.0

A powerful GUI application for searching text within large files using sequential or parallel processing techniques. Built with Python and Tkinter, this tool allows you to efficiently search through text files with customizable chunk sizes, worker counts, and processing modes.

## Features

- **Sequential and Parallel Search**: Choose between sequential processing or parallel processing using threads or processes
- **Customizable Parameters**: Adjust chunk size, maximum workers, and processing mode for optimal performance
- **Real-time Progress**: Monitor search progress with a progress bar and status updates
- **Performance Visualization**: View search performance metrics with built-in charting capabilities
- **Search History**: Maintain and review previous search operations
- **Large File Support**: Efficiently handle large text files by processing them in chunks
- **Sample File Generator**: Generate test files with random content for benchmarking
- **Dark/Light Theme Support**: Switch between themes for comfortable viewing
- **Export Results**: Save search results to files for further analysis

## Screenshots

### Main Interface (Dark Mode)
![Main Interface Dark Mode](Assets/screenShots/Dark_mode.png)

### Search Results
#### Sequential Search
![Sequential Search Results](Assets/screenShots/Sequential-Result.png)

#### Parallel Search
![Parallel Search Results](Assets/screenShots/Parallel-Result.png)

### Performance Comparison
![Performance Comparison Graph](Assets/screenShots/Compare-Graph.png)
![Comparison Results](Assets/screenShots/Compare-Result.png)

### Search History
![Search History](Assets/screenShots/History.png)

## Requirements

- Python 3.6 or higher
- Tkinter (usually included with Python installations)
- Standard library modules: `concurrent.futures`, `multiprocessing`, `threading`, `json`, `os`

## Installation

1. Clone or download the project files to your local machine
2. Ensure Python 3.6+ is installed on your system
3. No additional dependencies required - all modules are part of Python's standard library

## Setup Guide

1. Make sure you have Python 3.6 or higher installed.
2. (Optional but recommended) Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On macOS/Linux
   # or on Windows: venv\Scripts\activate
   ```
3. No additional dependencies are required as all modules are part of Python's standard library.
4. Note: Tkinter comes with Python, but on some Linux systems, you might need to install it via your package manager (e.g., `sudo apt install python3-tk`).

## Usage

### Running the Application

```bash
python main.py
```

### Basic Search Operation

1. Launch the application
2. Click "Browse" to select a text file to search
3. Enter the target text/string to search for
4. Adjust search parameters as needed:
   - **Chunk Size**: Number of lines to process per chunk (default: 500)
   - **Max Workers**: Number of parallel workers (default: CPU count)
   - **Use Processes**: Toggle between threads (faster, shared memory) and processes (safer, isolated memory)
5. Click "Search" to begin the search operation
6. View results in the results panel
7. Use "Export Results" to save findings to a file

### Advanced Features

- **Performance Comparison**: Use the chart view to compare search times between different configurations
- **Search History**: Access previous searches from the history panel
- **Sample Generation**: Run `python generate_sample.py` to create test files for benchmarking

### Configuration Options

- **Theme**: Switch between light and dark themes
- **Max Display Lines**: Limit the number of result lines shown (default: 200)
- **Progress Tracking**: Real-time progress updates during search operations

## File Structure

```
├── main.py                 # Application entry point
├── gui.py                  # Main GUI class and interface
├── gui_mixins.py          # GUI mixins for history, display, and actions
├── search.py              # Core search algorithms (sequential/parallel)
├── file_utils.py          # File reading and chunking utilities
├── chart_canvas.py        # Custom canvas for performance charts
├── generate_sample.py     # Sample file generator for testing
├── Assets/                # Folder for application assets (images, icons, etc.)
└── search_history.json    # Stored search history (auto-generated)
```

## Assets

The `Assets/` folder is reserved for application assets such as images, icons, and other media files. Currently empty, but can be used for future enhancements like custom themes or icons.

## Performance Considerations

- **Threads vs Processes**: Threads are generally faster but may have memory sharing issues. Processes are safer but have higher overhead.
- **Chunk Size**: Smaller chunks increase parallelism but may reduce efficiency due to overhead.
- **Worker Count**: Optimal worker count typically matches CPU core count, but can be adjusted based on file size and system resources.

## Contributing

Feel free to submit issues, feature requests, or pull requests to improve the tool.

## License

This project is open source. Please check individual file headers for specific licensing information.