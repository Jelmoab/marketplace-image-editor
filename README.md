# Marketplace Image Editor

An automated image transformation platform that adapts product images to meet different marketplace requirements. It uses AI to analyze example images and generate configurations, then applies those configurations to transform new images.

## Features

✅ **AI-Powered Category Detection** - Automatically detects product categories using CLIP model
✅ **Smart Image Analysis** - Analyzes 3-5 example images to extract marketplace requirements
✅ **Automated Image Processing** - Transforms images with:
- Background removal
- Resizing and cropping
- Shadow generation
- Padding adjustment
- Format conversion

✅ **Configuration Management** - Create and manage marketplace-specific configurations
✅ **Batch Processing** - Process multiple images at once

## Tech Stack

**Backend:**
- FastAPI (Python)
- PyTorch + Transformers (CLIP for category detection)
- rembg (background removal)
- OpenCV + PIL (image processing)
- SQLAlchemy + SQLite (database)

**Frontend:**
- React + TypeScript
- Vite
- TailwindCSS
- Axios

## Getting Started

### Prerequisites
- Python 3.8+
- Node.js 18+

### Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Activate virtual environment:
```bash
# Windows
source venv/Scripts/activate

# Linux/Mac
source venv/bin/activate
```

3. Install dependencies (if not already installed):
```bash
pip install -r requirements.txt
```

4. Initialize database:
```bash
python -m app.database
```

5. Start the backend server:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at http://localhost:8000
API docs at http://localhost:8000/docs

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies (if not already installed):
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The frontend will be available at http://localhost:5173

## Usage

### 1. Create a Configuration

1. Go to the "Manage Configs" tab
2. Click "New Configuration"
3. Fill in marketplace details (ID and name)
4. Select product category and image type
5. Upload 3-5 example images from the target marketplace
6. Click "Analyze & Generate Configuration"
7. Review the auto-generated settings and save

### 2. Process Images

1. Go to the "Process Images" tab
2. Select a configuration from the dropdown
3. Upload one or more product images
4. Click "Process Images"
5. View results and processing times

Processed images are saved in `backend/storage/processed/`

## Project Structure

```
marketplace-image-editor/
├── backend/
│   ├── app/
│   │   ├── api/          # API routes
│   │   ├── core/         # Core services (analyzer, classifier)
│   │   ├── models/       # Pydantic models
│   │   ├── services/     # Image processing service
│   │   ├── config.py     # Configuration
│   │   ├── database.py   # Database models and setup
│   │   └── main.py       # FastAPI application
│   ├── storage/          # File storage
│   │   ├── uploads/      # Uploaded files
│   │   ├── examples/     # Example images for configs
│   │   └── processed/    # Processed output images
│   ├── requirements.txt
│   └── ansel.db         # SQLite database
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── services/     # API service
│   │   ├── App.tsx       # Main app component
│   │   └── main.tsx      # Entry point
│   └── package.json
└── README.md
```

## API Endpoints

### Configuration Management
- `GET /api/categories` - Get all product categories
- `GET /api/image-types` - Get all image types
- `POST /api/configs/upload-examples` - Upload example images
- `POST /api/configs/analyze` - Analyze examples and generate config
- `POST /api/configs/create` - Create a new configuration
- `GET /api/configs` - List all configurations
- `GET /api/configs/{config_id}` - Get specific configuration

### Image Processing
- `POST /api/detect-category` - Detect product category from image
- `POST /api/process/single` - Process a single image
- `POST /api/process/batch` - Process multiple images
- `GET /api/jobs/{job_id}` - Get processing job status

### System
- `GET /api/health` - Health check
- `GET /` - API welcome message

## Configuration Schema

Each marketplace configuration includes:
- **Dimensions**: Width, height, aspect ratio
- **Background**: Color and type (solid/gradient)
- **Cropping**: Style and crop point for model images
- **Shadow**: Opacity, blur radius, offset
- **Padding**: Margin around subject
- **Format**: File type (JPEG/PNG/WEBP) and quality

## Development Notes

- The AI models (CLIP for category detection) will download automatically on first use (~350MB)
- Background removal model (rembg) will also download on first use (~175MB)
- Processing times vary based on image size and hardware (typically 2-10 seconds per image)

## License

MIT

## Version

v1.0.0 - Initial release
