# Marketplace Image Editor

An automated image transformation platform that adapts product images to meet different marketplace requirements. Uses Gemini AI to analyze reference images, extract configuration attributes, and generate marketplace-ready product photos.

## Features

- **AI-Powered Image Analysis** - Gemini 2.5 Pro analyzes reference images to extract target attributes (dimensions, background, cropping, format)
- **AI Image Generation** - Gemini image generation transforms product photos to match marketplace requirements
- **Configuration Management** - Create, edit, and manage marketplace-specific configs
- **Post-Processing Analysis** - Side-by-side comparison of target vs actual output attributes
- **Batch Processing** - Process multiple images at once
- **Rate Limiting** - Protects API key from abuse on public deployments

## Tech Stack

**Backend:**
- FastAPI (Python)
- Gemini 2.5 Pro (image analysis)
- Gemini image generation (image processing)
- SQLAlchemy + SQLite (database)
- slowapi (rate limiting)

**Frontend:**
- React + TypeScript
- Vite
- TailwindCSS
- Axios

## Getting Started

### Prerequisites
- Python 3.10+
- Node.js 18+
- Gemini API key

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/Scripts/activate   # Windows
# source venv/bin/activate     # Linux/Mac
pip install -r requirements.txt
```

Create a `.env` file in `backend/`:
```
GEMINI_API_KEY=your-api-key-here
```

Start the backend:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

The app will be available at http://localhost:5173

### Quick Start (Windows)

```bash
start-backend.bat   # Terminal 1
start-frontend.bat  # Terminal 2
```

## Docker Deployment

Build and run locally:
```bash
docker build -t marketplace-image-editor .
docker run -p 8000:8000 -e GEMINI_API_KEY=your-key marketplace-image-editor
```

### Deploy to Render

1. Push to GitHub
2. Go to [render.com](https://render.com) -> New -> Web Service
3. Connect your repo (auto-detects `render.yaml`)
4. Set `GEMINI_API_KEY` in the Environment tab
5. Deploy

## Usage

### 1. Create a Configuration

1. Go to the **Manage Configs** tab
2. Enter marketplace name, select category and image type
3. Upload a reference image from the target marketplace
4. Click **Analyze** - Gemini extracts target attributes
5. Review and edit the attributes
6. Save the configuration

### 2. Process Images

1. Go to the **Process Images** tab
2. Filter by category and image type, select a config
3. Upload product photos
4. Click **Process** - Gemini generates marketplace-ready images
5. Compare target attributes vs actual output side-by-side

## API Endpoints

### Configuration
- `GET /api/categories` - Predefined product categories
- `GET /api/image-types` - Available image types
- `POST /api/configs/upload-reference` - Upload reference image
- `POST /api/configs/analyze-reference` - Analyze with Gemini
- `POST /api/configs/create` - Save configuration
- `GET /api/configs` - List configs (filterable)
- `DELETE /api/configs/{id}` - Delete config

### Processing
- `POST /api/process/single` - Process one image
- `POST /api/process/batch` - Process multiple images
- `GET /api/jobs/{job_id}` - Job status

### System
- `GET /api/health` - Health check

## License

MIT
