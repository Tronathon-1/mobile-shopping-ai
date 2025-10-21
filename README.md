# Mobile Phone Shopping AI

## Tech Stack :

- Typescript/React for frontend (Chat Interface)

- Python for backend (Possibly FastAPI & LangGraph/Chain)

- Tech Stack
Backend:

FastAPI (Python web framework)
LangChain (LLM framework)
LangGraph (State machine for conversations)
SQLAlchemy (ORM)
PostgreSQL (Database)
Redis (Optional - Caching)
Google Gemini Pro 2.5 (LLM)

Frontend:

React 18
Modern CSS with Flexbox/Grid
Responsive design
Fetch API for backend communication

Setup Backend
bashcd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Initialize database
python database.py

# Start server
python main.py
Backend will run at: http://localhost:8000
3. Setup Frontend
bashcd ../frontend

# Install dependencies
npm install

# Start development server
npm start
Frontend will run at: http://localhost:3000
