# Plagiarism Detection System

A sophisticated plagiarism detection system built with Python (FastAPI) backend and React frontend.

## Features

- 📄 Multi-format document support (TXT, DOCX, PDF)
- 🔍 Advanced similarity algorithms (TF-IDF, Cosine Similarity)
- 🌐 Modern web interface
- 📊 Detailed similarity reports
- 🚀 Fast and scalable architecture
- 🔐 User authentication and document management

## Quick Start

### Using Docker (Recommended)

1. Clone the repository:
```bash
git clone <your-repo-url>
cd plagiarism-detector
```

2. Start all services:
```bash
docker-compose up --build
```

3. Access the application:
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Documentation: http://localhost:8000/docs

### Manual Setup

#### Backend Setup
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

#### Frontend Setup
```bash
cd frontend
npm install
npm start
```

#### Database Setup
```bash
# Install PostgreSQL and create database
createdb plagiarism_db
```

## Project Structure

```
plagiarism-detector/
├── backend/                 # Python FastAPI backend
│   ├── app/
│   │   ├── api/            # API routes
│   │   ├── models/         # Database models
│   │   ├── services/       # Business logic
│   │   └── utils/          # Utility functions
│   ├── config/             # Configuration files
│   └── tests/              # Backend tests
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # React components
│   │   ├── pages/          # Page components
│   │   └── services/       # API services
│   └── public/             # Static assets
├── docs/                   # Documentation
└── docker-compose.yml      # Docker configuration
```

## Development

### Backend Development
- FastAPI with async support
- PostgreSQL database with SQLAlchemy ORM
- JWT authentication
- File upload and processing
- Text similarity algorithms

### Frontend Development
- React with hooks
- Tailwind CSS for styling
- React Query for state management
- File upload with drag-and-drop
- Real-time analysis results

## Testing

### Backend Tests
```bash
cd backend
pytest
```

### Frontend Tests
```bash
cd frontend
npm test
```

## API Documentation

Visit http://localhost:8000/docs for interactive API documentation.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

##License 

 Lincensed under Roshni and Kanishk License