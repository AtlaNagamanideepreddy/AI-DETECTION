.PHONY: run test install lint

# Install Python backend requirements, the dev-dependencies (pytest etc) and frontend dependencies
install:
	pip install -r requirements.txt
	pip install -r requirements-dev.txt
	pip install -r frontend/requirements.txt

# Run the backend FastAPI app locally
run:
	uvicorn main:app --reload

# Start the frontend Streamlit application
frontend:
	streamlit run frontend/app.py

# Run the test suite over the python tests directory
test:
	pytest tests/ -v --disable-warnings

# Helper equivalent 
lint:
	# Add any linter configurations in here
	@echo "No lint configured yet."
